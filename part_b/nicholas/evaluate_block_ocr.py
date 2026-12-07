"""Select OCR settings on validation and score held-out circuit block labels."""

from collections import defaultdict
import csv
import io
import json
import math
import os
from pathlib import Path
import subprocess
import unicodedata
from zipfile import ZipFile

from PIL import Image, ImageOps


DATA = Path("circuit_detector_data")
TEST_RUN = Path(os.environ.get("DETECTOR_TEST_RUN", "test_comparison.1944067"))
ARCHIVE = Path("Circuit_Development_Dataset.zip")
TESSERACT = Path(os.environ.get("TESSERACT_BIN", ".circuit-ocr/bin/tesseract")).resolve()
OUTPUT = Path("ocr_comparison_01")
METHODS = ("yolov6", "faster_rcnn", "opencv")


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def xywh_to_xyxy(box):
    x, y, w, h = box
    return (x, y, x + w, y + h)


def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    intersection = w * h
    union = (
        (a[2] - a[0]) * (a[3] - a[1])
        + (b[2] - b[0]) * (b[3] - b[1])
        - intersection
    )
    return intersection / union if union > 0 else 0.0


def recognize(image, box, psm):
    x1, y1, x2, y2 = box
    crop = ImageOps.autocontrast(image.crop((
        max(0, math.floor(x1)), max(0, math.floor(y1)),
        min(image.width, math.ceil(x2)), min(image.height, math.ceil(y2)),
    )))
    crop = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.LANCZOS)
    crop = ImageOps.expand(crop, border=12, fill=255)

    with io.BytesIO() as buffer:
        crop.save(buffer, format="PNG")
        result = subprocess.run(
            [str(TESSERACT), "stdin", "stdout", "-l", "eng", "--psm", str(psm)],
            input=buffer.getvalue(), capture_output=True, check=False, timeout=30,
        )
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    return " ".join(result.stdout.decode("utf-8", errors="replace").split())


def load_split(archive, split, expected_blocks):
    coco = json.loads((DATA / "annotations" / f"instances_{split}.json").read_text())
    diagrams = {}
    for entry in coco["images"]:
        name = Path(entry["file_name"]).name
        relative = Path(entry["file_name"])
        if len(relative.parts) == 1:
            relative = Path(split) / relative

        annotation_name = f"Circuit_Development_Dataset/{Path(name).stem}.json"
        annotation = json.loads(archive.read(annotation_name))
        if Path(annotation["image"]).name != name:
            raise ValueError(f"Mismatched annotation for {name}")

        with Image.open(DATA / "images" / relative) as image:
            diagrams[entry["id"]] = (name, image.convert("L"), annotation["blocks"])

    assert len(diagrams) == 5
    assert sum(len(blocks) for _, _, blocks in diagrams.values()) == expected_blocks
    return diagrams


def match_boxes(predictions, blocks):
    remaining = set(range(len(blocks)))
    matches = {}
    ranked = sorted(predictions, key=lambda item: item["score"], reverse=True)
    for pred in ranked[:100]:
        if not remaining:
            break
        box = xywh_to_xyxy(pred["bbox"])
        overlap, index = max(
            (iou(box, blocks[i]["bbox_xyxy"]), i) for i in remaining
        )
        if overlap >= 0.50:
            matches[index] = (box, overlap)
            remaining.remove(index)
    return matches


def score_method(method, diagrams, psm, predictions=None):
    by_image = defaultdict(list)
    for pred in predictions or []:
        if pred["image_id"] not in diagrams:
            raise ValueError(f"{method}: unknown test image ID {pred['image_id']!r}")
        by_image[pred["image_id"]].append(pred)

    details = []
    for image_id, (name, image, blocks) in diagrams.items():
        if predictions is None:
            matches = {i: (b["bbox_xyxy"], 1.0) for i, b in enumerate(blocks)}
        else:
            matches = match_boxes(by_image[image_id], blocks)

        for i, block in enumerate(blocks):
            reference = str(block.get("label") or "")
            if not normalize(reference):
                continue
            match = matches.get(i)
            text = recognize(image, match[0], psm) if match else ""
            details.append({
                "method": method,
                "image": name,
                "block_id": block["id"],
                "reference": reference,
                "ocr_text": text,
                "matched": match is not None,
                "iou": match[1] if match else "",
                "exact": match is not None and normalize(text) == normalize(reference),
            })

    matched = sum(row["matched"] for row in details)
    exact = sum(row["exact"] for row in details)
    return {
        "method": method, "labeled_blocks": len(details),
        "matched_labeled_blocks": matched, "exact_labels": exact,
        "exact_accuracy_on_matches": exact / matched if matched else None,
        "correct_label_recovery": exact / len(details) if details else None,
    }, details


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUTPUT.mkdir(exist_ok=False)
    with ZipFile(ARCHIVE) as archive:
        validation = load_split(archive, "val", expected_blocks=33)
        settings = []
        for psm in (6, 7, 11):
            metrics, _ = score_method("ground_truth_crops", validation, psm)
            settings.append({"psm": psm, **metrics})

        selected = max(settings, key=lambda row: row["exact_labels"])
        psm = selected["psm"]
        write_csv(OUTPUT / "validation_settings.csv", settings)
        (OUTPUT / "settings.json").write_text(
            json.dumps({"psm": psm, "language": "eng",
                        "match_iou": 0.50, "max_detections_per_image": 100}, indent=2) + "\n"
        )

        test = load_split(archive, "test", expected_blocks=37)
        summary, details = [], []
        for method in (*METHODS, "ground_truth_crops"):
            predictions = None
            if method in METHODS:
                predictions = json.loads((TEST_RUN / method / "predictions.json").read_text())
            metrics, rows = score_method(method, test, psm, predictions)
            summary.append(metrics)
            details.extend(rows)

        write_csv(OUTPUT / "test_ocr_summary.csv", summary)
        write_csv(OUTPUT / "test_ocr_per_block.csv", details)
        print((OUTPUT / "test_ocr_summary.csv").read_text(), end="")


if __name__ == "__main__":
    main()
