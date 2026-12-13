"""Select a detector cutoff on the fixed validation split."""

from pathlib import Path
from zipfile import ZipFile

import cv2

import evaluate_block_ocr as ocr
import evaluate_block_ports as ports
from experiment_io import read_json


def sweep(method, predictions):
    """Rank cutoffs by port F1, then recall, then lower cutoff."""
    required = {"image_id", "bbox", "score"}
    if (
        not isinstance(predictions, list)
        or not predictions
        or any(not isinstance(row, dict) or not required <= row.keys() for row in predictions)
    ):
        raise ValueError("Expected a nonempty COCO prediction list with image_id, bbox, and score.")

    settings = read_json(Path("port_validation_01/settings.json"))
    expected = {
        "tolerance": ports.TOLERANCE,
        "long_side": ports.LONG_SIDE,
        "box_iou": ports.BOX_IOU,
        "max_boxes_per_image": ports.MAX_BOXES,
    }
    if any(settings.get(key) != value for key, value in expected.items()):
        raise ValueError("Saved settings differ from the port evaluator.")

    with ZipFile(ocr.ARCHIVE) as archive:
        diagrams = ocr.load_split(archive, "val", expected_blocks=33)
    if len(diagrams) != 5 or {row["image_id"] for row in predictions} - set(diagrams):
        raise ValueError("Prediction IDs do not match the five-diagram validation split.")

    thresholds = [0.0, 0.01, 0.025, 0.05, 0.075]
    thresholds += [i / 100 for i in range(10, 100, 5)]
    rows = []
    cv2.setNumThreads(1)

    for cutoff in thresholds:
        kept = [row for row in predictions if row["score"] >= cutoff]
        result, _, _ = ports.evaluate(method, diagrams, settings["profile"], predictions=kept)
        row = {
            "cutoff": cutoff,
            "boxes": len(kept),
            **{key: result[key] for key in ("tp", "fp", "fn", "precision", "recall", "f1")},
        }
        if method == "yolo11s":
            baseline_tp = rows[0]["tp"] if rows else result["tp"]
            row["tp_retained"] = result["tp"] / baseline_tp if baseline_tp else None
        rows.append(row)
    best = max(rows, key=lambda row: (row["f1"], row["recall"], -row["cutoff"]))
    return rows, best
