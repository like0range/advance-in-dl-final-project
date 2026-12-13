"""Train or evaluate Faster R-CNN on the fixed circuit-diagram split."""

import argparse
import csv
import io
import json
import math
import random
import shutil
from contextlib import redirect_stdout
from pathlib import Path

import torch
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
from torch.utils.data import DataLoader
from torchvision.models.detection import (
    FasterRCNN_ResNet50_FPN_V2_Weights,
    fasterrcnn_resnet50_fpn_v2,
)
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from experiment_io import write_json
from faster_rcnn_dataset import CircuitDataset, collate_detections


def build_model(pretrained):
    weights = FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT if pretrained else None
    model = fasterrcnn_resnet50_fpn_v2(
        weights=weights,
        weights_backbone=None,
        min_size=640,
        max_size=640,
        box_score_thresh=0.001,
        box_detections_per_img=100,
    )
    features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(features, num_classes=2)
    return model


def make_loader(root, split, batch_size, workers, seed):
    return DataLoader(
        CircuitDataset(root, split),
        batch_size=batch_size,
        shuffle=(split == "train"),
        num_workers=workers,
        collate_fn=collate_detections,
        pin_memory=True,
        generator=torch.Generator().manual_seed(seed),
    )


@torch.inference_mode()
def evaluate(model, loader, annotation_file, device):
    model.eval()
    predictions = []

    for images, targets in loader:
        outputs = model([image.to(device, non_blocking=True) for image in images])
        for output, target in zip(outputs, targets, strict=False):
            image_id = target["image_id"]
            for box, score, label in zip(
                output["boxes"].cpu().tolist(),
                output["scores"].cpu().tolist(),
                output["labels"].cpu().tolist(),
                strict=False,
            ):
                x1, y1, x2, y2 = box
                predictions.append(
                    {
                        "image_id": image_id,
                        "category_id": label,
                        "bbox": [x1, y1, x2 - x1, y2 - y1],
                        "score": score,
                    }
                )

    return score_predictions(annotation_file, predictions), predictions


def score_predictions(annotation_file, predictions):
    with redirect_stdout(io.StringIO()):
        ground_truth = COCO(str(annotation_file))
        data = ground_truth.dataset
        data["info"] = data.get("info") or {}
        data["categories"] = [{"id": 1, "name": "block"}]

        image_ids = {image["id"]: index for index, image in enumerate(data["images"], start=1)}
        for image in data["images"]:
            image["id"] = image_ids[image["id"]]

        for index, annotation in enumerate(data["annotations"], start=1):
            annotation["id"] = index
            annotation["image_id"] = image_ids[annotation["image_id"]]
            annotation["category_id"] = 1
            annotation["iscrowd"] = int(annotation.get("iscrowd", 0))
            width, height = annotation["bbox"][2:4]
            if not (width > 0 and height > 0):
                raise ValueError(f"Invalid ground-truth box in {annotation_file}")
            annotation["area"] = width * height

        if not any(ann["iscrowd"] == 0 for ann in data["annotations"]):
            raise ValueError(f"No eligible ground-truth boxes in {annotation_file}")

        if not predictions:
            return {"ap50": 0.0, "ap50_95": 0.0, "ap75": 0.0}

        ground_truth.createIndex()
        detections = ground_truth.loadRes(
            [
                {**prediction, "image_id": image_ids[prediction["image_id"]], "category_id": 1}
                for prediction in predictions
            ]
        )
        scorer = COCOeval(ground_truth, detections, "bbox")
        scorer.params.catIds = [1]
        scorer.evaluate()
        scorer.accumulate()
        scorer.summarize()

    ap50_95, ap50, ap75 = map(float, scorer.stats[:3])
    if ap50 < 0 or ap50_95 < 0:
        raise RuntimeError(f"COCO returned invalid AP for {annotation_file}")
    return {"ap50": ap50, "ap50_95": ap50_95, "ap75": ap75}


def train(args, device):
    args.output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(args.data / "circuit_dataset_split.json", args.output)
    write_json(
        args.output / "config.json",
        {
            "data": str(args.data.resolve()),
            "seed": args.seed,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "lr": args.lr,
            "optimizer": "AdamW",
            "weight_decay": 0.0001,
            "scheduler": "CosineAnnealingLR",
            "model": "fasterrcnn_resnet50_fpn_v2",
            "pretrained_weights": "COCO_V1",
            "max_image_side": 640,
            "checkpoint_selection": "max validation AP@0.50, tie-break by AP@0.50:0.95",
        },
    )

    train_loader = make_loader(args.data, "train", args.batch_size, args.workers, args.seed)
    val_loader = make_loader(args.data, "val", args.batch_size, args.workers, args.seed)
    val_annotations = args.data / "annotations" / "instances_val.json"

    model = build_model(pretrained=True).to(device)
    optimizer = torch.optim.AdamW(
        (param for param in model.parameters() if param.requires_grad),
        lr=args.lr,
        weight_decay=0.0001,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    fields = ["epoch", "train_loss", "lr", "ap50", "ap50_95", "ap75"]
    best = (-1.0, -1.0)

    with (args.output / "validation_history.csv").open("w", newline="", encoding="utf-8") as file:
        history = csv.DictWriter(file, fieldnames=fields)
        history.writeheader()

        for epoch in range(1, args.epochs + 1):
            model.train()
            lr = optimizer.param_groups[0]["lr"]
            total_loss = 0.0

            for images, targets in train_loader:
                images = [image.to(device, non_blocking=True) for image in images]
                targets = [
                    {key: target[key].to(device, non_blocking=True) for key in ("boxes", "labels")}
                    for target in targets
                ]
                optimizer.zero_grad(set_to_none=True)
                loss = sum(model(images, targets).values())
                loss_value = loss.detach().item()
                if not math.isfinite(loss_value):
                    raise RuntimeError(f"Non-finite loss in epoch {epoch}: {loss_value}")
                loss.backward()
                optimizer.step()
                total_loss += loss_value

            scheduler.step()
            metrics, predictions = evaluate(model, val_loader, val_annotations, device)
            row = {
                "epoch": epoch,
                "train_loss": total_loss / len(train_loader),
                "lr": lr,
                **metrics,
            }
            history.writerow(row)
            file.flush()

            score = (metrics["ap50"], metrics["ap50_95"])
            if score > best:
                best = score
                torch.save(model.state_dict(), args.output / "best.pt")
                write_json(args.output / "best_validation_metrics.json", row)
                write_json(args.output / "best_validation_predictions.json", predictions)

    torch.save(model.state_dict(), args.output / "last.pt")
    print(f"Best validation AP@0.50: {best[0]:.4f}")
    print(f"Saved outputs to {args.output.resolve()}")


def evaluate_checkpoint(args, device):
    args.output.mkdir(parents=True, exist_ok=False)
    loader = make_loader(args.data, args.split, args.batch_size, args.workers, args.seed)
    annotation_file = args.data / "annotations" / f"instances_{args.split}.json"

    model = build_model(pretrained=False)
    model.load_state_dict(torch.load(args.checkpoint, map_location="cpu", weights_only=True))
    model.to(device)
    metrics, predictions = evaluate(model, loader, annotation_file, device)

    result = {
        "split": args.split,
        "images": len(loader.dataset),
        "checkpoint": str(args.checkpoint.resolve()),
        **metrics,
    }
    write_json(args.output / "metrics.json", result)
    write_json(args.output / "predictions.json", predictions)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("train", "eval"))
    parser.add_argument("--data", type=Path, default=Path("circuit_detector_data"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.mode == "eval" and args.checkpoint is None:
        parser.error("--checkpoint is required in eval mode")
    if not torch.cuda.is_available():
        raise RuntimeError("Launch this script on an allocated GPU node.")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda:0")

    if args.mode == "train":
        train(args, device)
    else:
        evaluate_checkpoint(args, device)


if __name__ == "__main__":
    main()
