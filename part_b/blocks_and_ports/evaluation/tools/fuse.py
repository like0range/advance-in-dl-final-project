"""Combine thresholded detections using fixed priority and duplicate suppression."""

from evaluate_block_ocr import iou, xywh_to_xyxy


def overlap(a, b):
    if a["image_id"] != b["image_id"]:
        return 0
    return iou(xywh_to_xyxy(a["bbox"]), xywh_to_xyxy(b["bbox"]))


def combine(selected, primary, secondary):
    """Prefer corroborated primary boxes, then fill gaps with secondary boxes."""
    chosen = []
    for method in (primary, secondary):
        for box in sorted(selected[method], key=lambda r: -r["score"]):
            if method == primary and not any(
                overlap(box, other) >= 0.5
                for m, rows in selected.items()
                if m != method
                for other in rows
            ):
                continue
            if any(overlap(box, other) >= 0.5 for other in chosen):
                continue
            chosen.append(dict(box, source=method, original_confidence=box["score"]))
    # The evaluator sorts by score. Use ordinal ranks to retain detector priority.
    for i, box in enumerate(chosen):
        box["score"] = (len(chosen) - i) / len(chosen)
    return chosen
