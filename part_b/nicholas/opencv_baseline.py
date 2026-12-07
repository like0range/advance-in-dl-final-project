"""Detect circuit blocks using contours and score them on a fixed split."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from faster_rcnn_experiment import score_predictions


PROFILES = [
    {"threshold": method, "close": kernel, "min_area": min_area}
    for method, kernel in (("otsu", 1), ("otsu", 3), ("adaptive", 3))
    for min_area in (0.0007, 0.0015)
]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    overlap_w = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    overlap_h = max(0, min(ay + ah, by + bh) - max(ay, by))
    overlap = overlap_w * overlap_h
    return overlap / (aw * ah + bw * bh - overlap)


def detect(gray, profile):
    original_h, original_w = gray.shape
    scale = min(1.0, 1024 / max(original_h, original_w))
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale,
                          interpolation=cv2.INTER_AREA)
    h, w = gray.shape

    if profile["threshold"] == "otsu":
        _, mask = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU
        )
    else:
        mask = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 41, 9
        )

    k = profile["close"]
    if k > 1:
        kernel = np.ones((k, k), dtype=np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(
        mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
    )
    candidates = []
    for contour in contours:
        x, y, bw, bh = cv2.boundingRect(contour)
        if min(bw, bh) < 10 or max(bw / bh, bh / bw) > 14:
            continue
        area_fraction = bw * bh / (w * h)
        if not profile["min_area"] <= area_fraction <= 0.85:
            continue
        fill = cv2.contourArea(contour) / (bw * bh)
        if fill < 0.35:
            continue
        perimeter = cv2.arcLength(contour, True)
        vertices = len(cv2.approxPolyDP(contour, 0.025 * perimeter, True))
        if not 3 <= vertices <= 10:
            continue

        # Geometry gives COCO AP a ranking across candidate boxes.
        shape_score = 1.0 if vertices == 4 else 0.8
        size_score = min(1.0, area_fraction / 0.015)
        score = 0.65 * fill + 0.25 * shape_score + 0.10 * size_score
        sx, sy = original_w / w, original_h / h
        candidates.append((score, [x * sx, y * sy, bw * sx, bh * sy]))

    kept = []
    for score, box in sorted(candidates, key=lambda item: item[0], reverse=True):
        if all(iou(box, prior) < 0.85 for _, prior in kept):
            kept.append((score, box))
            if len(kept) == 100:
                break
    return kept


def load_images(root, split, entries):
    images = []
    for entry in entries:
        name = Path(entry["file_name"])
        if len(name.parts) == 1:
            name = Path(split) / name
        path = root / "images" / name
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise FileNotFoundError(f"Could not read {path}")
        images.append((entry["id"], path.name, gray))
    return images


def predict(images, profile):
    return [
        {"image_id": image_id, "category_id": 1, "bbox": box, "score": score}
        for image_id, _, gray in images
        for score, box in detect(gray, profile)
    ]


def save_previews(images, predictions, output):
    output.mkdir()
    for image_id, name, gray in images:
        canvas = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        boxes = [p for p in predictions if p["image_id"] == image_id]
        for prediction in boxes[:20]:
            x, y, w, h = prediction["bbox"]
            cv2.rectangle(canvas, (round(x), round(y)),
                          (round(x + w), round(y + h)), (0, 0, 220), 2)
        cv2.imwrite(str(output / name), canvas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("circuit_detector_data"))
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--settings", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.split == "test" and args.settings is None:
        parser.error("Test evaluation requires settings selected on validation.")
    if args.output.exists():
        parser.error(f"Choose a new output directory: {args.output}")

    cv2.setNumThreads(1)
    annotation = args.data / "annotations" / f"instances_{args.split}.json"
    entries = json.loads(annotation.read_text(encoding="utf-8"))["images"]
    images = load_images(args.data, args.split, entries)
    profiles = PROFILES if args.settings is None else [
        json.loads(args.settings.read_text(encoding="utf-8"))["profile"]
    ]

    results = []
    best = None
    best_predictions = []
    for profile in profiles:
        predictions = predict(images, profile)
        metrics = score_predictions(annotation, predictions)
        result = {"profile": profile, "detections": len(predictions), **metrics}
        results.append(result)
        if best is None or (result["ap50"], result["ap50_95"]) > (
            best["ap50"], best["ap50_95"]
        ):
            best, best_predictions = result, predictions

    args.output.mkdir(parents=True)
    write_json(args.output / "profile_results.json", results)
    write_json(args.output / "metrics.json",
               {"split": args.split, "images": len(images), **best})
    write_json(args.output / "predictions.json", best_predictions)
    write_json(args.output / "settings.json", {"profile": best["profile"]})
    save_previews(images, best_predictions, args.output / "previews")
    print(f"\nSelected AP@0.50={best['ap50']:.4f}. Saved to {args.output}/")


if __name__ == "__main__":
    main()
