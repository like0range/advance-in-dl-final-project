"""Localize circuit ports and measure one-to-one point-matching F1."""

import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np

from evaluate_block_ocr import ARCHIVE, TEST_RUN, iou, load_split, xywh_to_xyxy


LONG_SIDE = 1024
TOLERANCE = 8.0
BOX_IOU = 0.50
MAX_BOXES = 100
PROFILES = [
    {"reach": 10, "support": 0.80, "markers": False},
    {"reach": 16, "support": 0.70, "markers": False},
    {"reach": 10, "support": 0.80, "markers": True},
    {"reach": 16, "support": 0.70, "markers": True},
]
METHODS = ("manual_boxes", "yolov6", "faster_rcnn", "opencv")


def annotated_ports(block):
    ports = block.get("ports", [])
    if isinstance(ports, dict):
        ports = [ports]
    return [port["xy"] for port in ports]


def terminal_markers(mask):
    contours, hierarchy = cv2.findContours(
        mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    if hierarchy is None:
        return []

    centers = []
    for contour, item in zip(contours, hierarchy[0]):
        if item[2] < 0:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        if not (4 <= min(w, h) and max(w, h) <= 18):
            continue
        if min(w, h) / max(w, h) < 0.75:
            continue
        perimeter = cv2.arcLength(contour, True)
        if perimeter and 4 * math.pi * cv2.contourArea(contour) / perimeter**2 >= 0.65:
            centers.append((x + (w - 1) / 2, y + (h - 1) / 2))
    return centers


def prepare_image(image, use_markers):
    scale = LONG_SIDE / max(image.size)
    w, h = (max(1, round(size * scale)) for size in image.size)
    gray = cv2.resize(np.asarray(image), (w, h), interpolation=cv2.INTER_LINEAR)
    _, mask = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU
    )
    horizontal = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, np.ones((1, 7), dtype=np.uint8)
    )
    vertical = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, np.ones((7, 1), dtype=np.uint8)
    )
    return (
        horizontal, vertical,
        terminal_markers(mask) if use_markers else [],
        w / image.width, h / image.height,
    )


def wire_contacts(lines, boundary, direction, tangent_start, tangent_end, profile):
    # Rays run outward from the block boundary, past the outline.
    axis_size = lines.shape[1]
    boundary = round(boundary)
    outward = [
        boundary + direction * d
        for d in range(2, profile["reach"] + 1)
        if 0 <= boundary + direction * d < axis_size
    ]
    if len(outward) < 5:
        return []

    start = max(0, math.ceil(tangent_start))
    end = min(lines.shape[0], math.floor(tangent_end) + 1)
    if end <= start:
        return []

    samples = lines[start:end, :][:, outward] > 0
    near_edge = samples[:, :3].any(axis=1)
    support = samples.mean(axis=1) >= profile["support"]
    indices = np.flatnonzero(near_edge & support)
    if not len(indices):
        return []

    groups = np.split(indices, np.flatnonzero(np.diff(indices) > 2) + 1)
    return [
        float(start + np.median(group))
        for group in groups
        if group[-1] - group[0] <= 12
    ]


def detect_ports(scene, box, profile):
    horizontal, vertical, markers, sx, sy = scene
    x1, y1, x2, y2 = box
    x1, x2, y1, y2 = x1 * sx, x2 * sx, y1 * sy, y2 * sy

    candidates = []
    for x, y in markers:
        near_vertical = y1 <= y <= y2 and min(abs(x - x1), abs(x - x2)) <= 5
        near_horizontal = x1 <= x <= x2 and min(abs(y - y1), abs(y - y2)) <= 5
        if near_vertical or near_horizontal:
            candidates.append((x, y))

    for x, direction in ((x1, -1), (x2, 1)):
        candidates.extend(
            (x, y) for y in wire_contacts(horizontal, x, direction, y1, y2, profile)
        )
    for y, direction in ((y1, -1), (y2, 1)):
        candidates.extend(
            (x, y) for x in wire_contacts(vertical.T, y, direction, x1, x2, profile)
        )

    kept = []
    for point in candidates:
        if all(math.dist(point, prior) > 5 for prior in kept):
            kept.append(point)
    return [(x / sx, y / sy) for x, y in kept]


def count_matches(predicted, reference, scale):
    # Find a maximum one-to-one matching under the fixed tolerance.
    edges = []
    for point in predicted:
        distances = sorted((scale * math.dist(point, ref), j)
                           for j, ref in enumerate(reference))
        edges.append([j for distance, j in distances if distance <= TOLERANCE])

    owner = {}

    def assign(pred_index, seen):
        for ref_index in edges[pred_index]:
            if ref_index in seen:
                continue
            seen.add(ref_index)
            if ref_index not in owner or assign(owner[ref_index], seen):
                owner[ref_index] = pred_index
                return True
        return False

    for i in range(len(predicted)):
        assign(i, set())
    return len(owner)


def metrics(tp, fp, fn):
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
    }


def evaluate(method, diagrams, profile):
    by_image = defaultdict(list)
    if method != "manual_boxes":
        source = TEST_RUN / method / "predictions.json"
        for pred in json.loads(source.read_text()):
            if pred["image_id"] not in diagrams:
                raise ValueError(f"Unknown test image ID: {pred['image_id']!r}")
            by_image[pred["image_id"]].append(pred)

    details, exports = [], []
    for image_id, (name, image, blocks) in diagrams.items():
        scene = prepare_image(image, profile["markers"])
        scale = LONG_SIDE / max(image.size)
        reference = [annotated_ports(block) for block in blocks]
        remaining = set(range(len(blocks)))

        if method == "manual_boxes":
            boxes = [block["bbox_xyxy"] for block in blocks]
        else:
            ranked = sorted(
                by_image[image_id], key=lambda pred: pred["score"], reverse=True
            )[:MAX_BOXES]
            boxes = [xywh_to_xyxy(pred["bbox"]) for pred in ranked]

        tp = fp = fn = 0
        output_blocks = []
        for index, box in enumerate(boxes):
            if method == "manual_boxes":
                match = index
            elif remaining:
                overlap, candidate = max(
                    (iou(box, blocks[j]["bbox_xyxy"]), j) for j in remaining
                )
                match = candidate if overlap >= BOX_IOU else None
            else:
                match = None

            points = detect_ports(scene, box, profile)
            block_id = f"b{index + 1:02d}"
            output_blocks.append({
                "id": block_id, "bbox_xyxy": list(box),
                "ports": [
                    {"id": f"{block_id}_p{k:02d}", "xy": list(point)}
                    for k, point in enumerate(points, start=1)
                ],
            })
            if match is None:
                fp += len(points)
                continue

            remaining.remove(match)
            correct = count_matches(points, reference[match], scale)
            tp += correct
            fp += len(points) - correct
            fn += len(reference[match]) - correct

        fn += sum(len(reference[j]) for j in remaining)
        details.append({"method": method, "image": name, **metrics(tp, fp, fn)})
        exports.append({"image": name, "image_id": image_id, "blocks": output_blocks})

    totals = [sum(row[key] for row in details) for key in ("tp", "fp", "fn")]
    return {"method": method, **metrics(*totals)}, details, exports


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--settings", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.split == "test" and args.settings is None:
        parser.error("Test evaluation requires frozen validation settings.")

    cv2.setNumThreads(1)
    args.output.mkdir(exist_ok=False)
    with ZipFile(ARCHIVE) as archive:
        diagrams = load_split(archive, args.split, 33 if args.split == "val" else 37)

    if args.split == "val":
        trials = []
        for profile in PROFILES:
            result, details, _ = evaluate("manual_boxes", diagrams, profile)
            trials.append((profile, result, details))
        profile, best, details = max(
            trials, key=lambda trial: (trial[1]["f1"], trial[1]["precision"])
        )
        write_csv(args.output / "validation_profiles.csv",
                  [{**p, **result} for p, result, _ in trials])
        write_csv(args.output / "validation_per_image.csv", details)
        write_json(args.output / "settings.json", {
            "profile": profile, "tolerance": TOLERANCE, "long_side": LONG_SIDE,
            "box_iou": BOX_IOU, "max_boxes_per_image": MAX_BOXES,
        })
        print(f"Selected validation F1={best['f1']:.4f}. Saved to {args.output}/")
    else:
        settings = json.loads(args.settings.read_text())
        expected = {
            "tolerance": TOLERANCE, "long_side": LONG_SIDE,
            "box_iou": BOX_IOU, "max_boxes_per_image": MAX_BOXES,
        }
        if any(settings.get(key) != value for key, value in expected.items()):
            raise ValueError("Saved settings do not match the evaluation protocol.")
        summary, per_image = [], []
        for method in METHODS:
            result, details, exports = evaluate(method, diagrams, settings["profile"])
            summary.append(result)
            per_image.extend(details)
            write_json(args.output / f"{method}_ports.json", exports)
        write_csv(args.output / "test_port_summary.csv", summary)
        write_csv(args.output / "test_port_per_image.csv", per_image)
        print((args.output / "test_port_summary.csv").read_text(), end="")


if __name__ == "__main__":
    main()
