"""Fine-tune YOLO11-S, select on validation, then run the follow-up test."""

import argparse
import csv
import json
import sys
from pathlib import Path
from shutil import copy2

import torch
from ultralytics import YOLO
from ultralytics import __version__ as ultralytics_version

from experiment_io import detector_run, write_json

COUNTS = {"train": (25, 206), "val": (5, 33), "test": (5, 37)}
EPOCHS = range(10, 121, 10)
PREDICT = {"imgsz": 640, "conf": 0.001, "iou": 0.65, "max_det": 100}


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[-1]))
        writer.writeheader()
        writer.writerows(rows)


def read_split(root, split):
    annotation = root / "annotations" / f"instances_{split}.json"
    data = json.loads(annotation.read_text())
    actual = len(data["images"]), len(data["annotations"])
    if actual != COUNTS[split]:
        raise ValueError(f"{split}: expected {COUNTS[split]} images and boxes, found {actual}")
    images = {}
    ids = set()
    for entry in data["images"]:
        name = Path(entry["file_name"]).name
        image = root / "images" / split / name
        if not image.is_file() or name in images or entry["id"] in ids:
            raise ValueError(f"{split}: missing or duplicate image record: {image}")
        images[name] = (image, entry["id"])
        ids.add(entry["id"])
    if {item["image_id"] for item in data["annotations"]} - ids:
        raise ValueError(f"{split}: annotation references an unknown image ID")
    return annotation, images


def stage(root, run, splits):
    dataset = run / "dataset"
    yaml = [f"path: {json.dumps(str(dataset))}"]
    for split, (_, images) in splits.items():
        image_dir = dataset / "images" / split
        label_dir = dataset / "labels" / split
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        for name, (image, _) in images.items():
            label = root / "labels" / split / f"{image.stem}.txt"
            copy2(image, image_dir / name)
            copy2(label, label_dir / label.name)
        yaml.append(f"{split}: images/{split}")
    yaml.extend(("nc: 1", "names: ['block']"))
    config = dataset / "dataset.yaml"
    config.write_text("\n".join(yaml) + "\n", encoding="utf-8")
    return config


def predict(weights, images):
    model = YOLO(str(weights))
    results = model.predict(
        [str(image) for image, _ in images.values()],
        device=0,
        rect=False,
        verbose=False,
        stream=True,
        **PREDICT,
    )
    seen = set()
    predictions = []
    for result in results:
        name = Path(result.path).name
        if name not in images or name in seen:
            raise RuntimeError(f"Unexpected inference image: {name}")
        seen.add(name)
        image_id = images[name][1]
        for x1, y1, x2, y2, confidence, cls in result.boxes.data.cpu().tolist():
            if int(cls) != 0:
                raise RuntimeError(f"Expected the block class, got class {cls}.")
            if x2 > x1 and y2 > y1:
                predictions.append(
                    {
                        "image_id": image_id,
                        "category_id": 1,
                        "bbox": [x1, y1, x2 - x1, y2 - y1],
                        "score": confidence,
                    }
                )
    if seen != set(images):
        raise RuntimeError("Inference omitted images.")
    return predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    project, run = args.project.resolve(), args.run.resolve()
    root = project / "circuit_detector_data"

    # Reuse the corrected COCO scorer used in the original comparison.
    sys.path.insert(0, str(project))
    from train_eval_faster_rcnn import score_predictions

    if not torch.cuda.is_available():
        raise RuntimeError("An allocated CUDA GPU is required.")
    candidates = run / "candidates"
    candidates.mkdir(exist_ok=False)
    splits = {split: read_split(root, split) for split in ("train", "val")}
    train_yaml = stage(root, run, splits)
    val_annotations, val_images = splits["val"]
    write_json(
        run / "experiment.json",
        {
            "model": "yolo11s.pt",
            "ultralytics": ultralytics_version,
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "gpu": torch.cuda.get_device_name(0),
            "epochs": 120,
            "batch": 8,
            "seed": 42,
            "imgsz": 640,
            "candidate_epochs": list(EPOCHS),
            "inference": PREDICT,
            "selection": "Validation COCO AP@0.50, then AP@0.50:0.95, then earliest epoch",
            "test_scope": "Follow-up on the previously evaluated held-out split",
        },
    )
    manifest = root / "circuit_dataset_split.json"
    if manifest.is_file():
        copy2(manifest, run / manifest.name)

    def save_candidate(trainer):
        # on_model_save runs after last.pt is written.
        epoch = trainer.epoch + 1
        if epoch in EPOCHS:
            copy2(trainer.last, candidates / f"epoch_{epoch:03d}.pt")

    model = YOLO("yolo11s.pt")
    model.add_callback("on_model_save", save_candidate)
    model.train(
        data=str(train_yaml),
        epochs=120,
        imgsz=640,
        batch=8,
        seed=42,
        device=0,
        workers=2,
        project=str(run),
        name="training",
        patience=0,
        save=True,
        plots=False,
        close_mosaic=15,
    )
    del model
    torch.cuda.empty_cache()

    validation = []
    best = None
    for epoch in EPOCHS:
        checkpoint = candidates / f"epoch_{epoch:03d}.pt"
        predictions = predict(checkpoint, val_images)
        row = {"epoch": epoch, **score_predictions(val_annotations, predictions)}
        validation.append(row)
        key = (row["ap50"], row["ap50_95"], -epoch)
        if best is None or key > best:
            best = key
            copy2(checkpoint, run / "selected.pt")
            write_json(run / "best_validation_metrics.json", row)
            write_json(run / "validation_predictions.json", predictions)
    write_csv(run / "validation_selection.csv", validation)

    # The test annotations and images are accessed only after selection.
    test_annotations, test_images = read_split(root, "test")
    predictions = predict(run / "selected.pt", test_images)
    row = {
        "method": "yolo11s",
        "detections": len(predictions),
        **score_predictions(test_annotations, predictions),
    }
    write_json(run / "test_predictions.json", predictions)
    write_json(run / "test_metrics.json", row)

    baseline = project / detector_run() / "test_comparison.csv"
    comparison = []
    if baseline.is_file():
        with baseline.open(newline="", encoding="utf-8") as file:
            comparison.extend(csv.DictReader(file))
    comparison.append(row)
    write_csv(run / "test_comparison.csv", comparison)
    print(f"Held-out AP50: {row['ap50']:.2%}. Saved results to {run}")


if __name__ == "__main__":
    main()
