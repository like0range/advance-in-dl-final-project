"""Load the exported COCO boxes as torchvision Faster R-CNN targets."""

import json
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision.transforms.functional import to_tensor


class CircuitDataset(Dataset):
    def __init__(self, root, split="train"):
        root = Path(root)
        self.image_root = root / "images"
        self.split = split
        data = json.loads(
            (root / "annotations" / f"instances_{split}.json").read_text(encoding="utf-8")
        )
        self.images = data["images"]
        self.annotations = {image["id"]: [] for image in self.images}
        for annotation in data["annotations"]:
            self.annotations[annotation["image_id"]].append(annotation)

    def __len__(self):
        return len(self.images)

    def __getitem__(self, index):
        entry = self.images[index]
        annotations = self.annotations[entry["id"]]
        relative = Path(entry["file_name"])
        if len(relative.parts) == 1:
            relative = Path(self.split) / relative
        with Image.open(self.image_root / relative) as image:
            pixels = to_tensor(image.convert("RGB"))

        boxes = []
        for annotation in annotations:
            x, y, width, height = annotation["bbox"]
            boxes.append([x, y, x + width, y + height])

        target = {
            "boxes": torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
            "labels": torch.ones(len(annotations), dtype=torch.int64),
            "image_id": entry["id"],
            "area": torch.tensor([item["area"] for item in annotations], dtype=torch.float32),
            "iscrowd": torch.tensor([item["iscrowd"] for item in annotations], dtype=torch.int64),
        }
        return pixels, target


def collate_detections(batch):
    return tuple(zip(*batch, strict=False))
