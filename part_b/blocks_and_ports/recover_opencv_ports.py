"""Evaluate wire support for recovering OpenCV ports."""

import csv
import json
import math
import os
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from zipfile import ZipFile

import cv2
import numpy as np

import evaluate_block_ocr as ocr
import evaluate_block_ports as ports
from audit_false_ports import audit_image, box_iou
from experiment_io import read_json, write_json


def wire_support(ink, box, port, scale, reach):
    x, y = port["xy"]
    x1, y1, x2, y2 = box["bbox_xyxy"]
    _, dx, dy = min(
        (abs(x - x1), -1, 0),
        (abs(x - x2), 1, 0),
        (abs(y - y1), 0, -1),
        (abs(y - y2), 0, 1),
    )
    x, y = round(x * scale), round(y * scale)
    height, width = ink.shape
    best = 0.0
    for shift in range(-2, 3):
        points = []
        for distance in range(2, reach + 2):
            col = x + distance * dx - shift * dy
            row = y + distance * dy + shift * dx
            points.append(0 <= row < height and 0 <= col < width and ink[row, col])
        # Require ink near the box boundary and near the far end.
        if sum(points[:4]) >= 2 and sum(points[-4:]) >= 2:
            best = max(best, sum(points) / reach)
    return best


def make_cases(archive, entries, image_path, reference_path, settings, cutoff):
    cases = []
    for entry in entries:
        name = entry["image"]
        reference = json.loads(archive.read(reference_path(name)))["blocks"]
        data = np.frombuffer(archive.read(image_path(name)), dtype=np.uint8)
        gray = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise ValueError(f"Could not decode {name}")
        height, width = gray.shape
        scale = settings["long_side"] / max(height, width)
        gray = cv2.resize(gray, (round(width * scale), round(height * scale)))
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        ink = mask != 0

        base, discarded = [], []
        ranked = sorted(entry["blocks"], key=lambda box: -box["detector_score"])
        for box in ranked[: settings["max_boxes_per_image"]]:
            if box["detector_score"] >= cutoff:
                base.append(box)
            else:
                evidence = [
                    {reach: wire_support(ink, box, port, scale, reach) for reach in (12, 20, 28)}
                    for port in box["ports"]
                ]
                discarded.append((box, evidence))
        cases.append((entry, reference, scale, base, discarded))
    return cases


def score(cases, settings, rule=None):
    totals, exports = Counter(), []
    for entry, reference, scale, base, discarded in cases:
        kept = list(base)
        if rule is not None:
            reach, support, minimum, floor = rule
            for box, evidence in discarded:
                if box["detector_score"] < floor:
                    continue
                supported = [
                    port
                    for port, evidence_by_reach in zip(box["ports"], evidence, strict=False)
                    if evidence_by_reach[reach] >= support
                ]
                if len(supported) < minimum:
                    continue
                if any(box_iou(box["bbox_xyxy"], other["bbox_xyxy"]) >= 0.50 for other in kept):
                    continue
                kept.append({**box, "ports": supported})
                totals["recovered_boxes"] += 1

        totals.update(audit_image(kept, reference, scale, settings))
        exports.append({**entry, "blocks": kept})

    tp = totals["tp"]
    fp = totals["fp_low_iou"] + totals["fp_extra_overlap"] + totals["fp_matched_box"]
    fn = totals["reference_ports"] - tp
    denominator = 2 * tp + fp + fn
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        f1=2 * tp / denominator if denominator else 0,
        recovered_boxes=totals["recovered_boxes"],
    ), exports


def validation_cases(settings, cutoff):
    predictions = read_json("opencv_validation_01/predictions.json")
    grouped = defaultdict(list)
    for prediction in predictions:
        grouped[prediction["image_id"]].append(prediction)

    with ZipFile(ocr.ARCHIVE) as archive:
        diagrams = ocr.load_split(archive, "val", expected_blocks=33)
        if len(diagrams) != 5 or set(grouped) - set(diagrams):
            raise ValueError("Expected the five OpenCV validation diagrams.")

        with TemporaryDirectory(prefix="opencv_wire_val_") as tmp:
            ports.TEST_RUN = Path(tmp)
            folder = ports.TEST_RUN / "opencv"
            folder.mkdir()
            write_json(folder / "predictions.json", predictions)
            _, _, entries = ports.evaluate("opencv", diagrams, settings["profile"])

        if len(entries) != 5 or {entry["image_id"] for entry in entries} != set(diagrams):
            raise ValueError("The evaluator did not export every validation diagram.")

        for entry in entries:
            ranked = sorted(grouped[entry["image_id"]], key=lambda row: -row["score"])
            ranked = ranked[: settings["max_boxes_per_image"]]
            if len(ranked) != len(entry["blocks"]):
                raise ValueError(f"Box count mismatch for {entry['image']}")
            for prediction, block in zip(ranked, entry["blocks"], strict=False):
                x, y, width, height = prediction["bbox"]
                expected = (x, y, x + width, y + height)
                if any(
                    not math.isclose(a, b, abs_tol=1e-6)
                    for a, b in zip(expected, block["bbox_xyxy"], strict=False)
                ):
                    raise ValueError(f"Box order mismatch for {entry['image']}")
                block["detector_score"] = prediction["score"]

        members = {Path(name).name: name for name in archive.namelist()}
        return make_cases(
            archive,
            entries,
            lambda name: members[name],
            lambda name: members[Path(name).with_suffix(".json").name],
            settings,
            cutoff,
        )


def held_out_cases(settings, cutoff):
    with ZipFile("graph_handoff_with_yolo11s.zip") as archive:
        (manifest_path,) = [name for name in archive.namelist() if name.endswith("/manifest.json")]
        root = manifest_path.removesuffix("manifest.json")
        manifest = json.loads(archive.read(manifest_path))
        entries = [
            json.loads(archive.read(root + f"predictions/opencv/{Path(name).stem}.json"))
            for name in manifest["images"]
        ]
        return make_cases(
            archive,
            entries,
            lambda name: root + f"images/{name}",
            lambda name: root + f"manual/{Path(name).stem}.json",
            settings,
            cutoff,
        )


def main():
    cv2.setNumThreads(1)
    settings = read_json("port_validation_01/settings.json")
    choice = read_json(
        os.environ.get(
            "OPENCV_THRESHOLD_SELECTION",
            "opencv_port_confidence_val.buk1j57l/selected_threshold.json",
        )
    )
    if choice["method"] != "opencv" or choice["split"] != "val":
        raise ValueError("Expected the frozen OpenCV validation selection.")
    cutoff = choice["selected"]["cutoff"]
    cases = validation_cases(settings, cutoff)
    baseline, _ = score(cases, settings)
    keys = ("tp", "fp", "fn")
    if any(baseline[key] != choice["selected"][key] for key in keys):
        raise ValueError(f"Validation baseline mismatch: {baseline}")

    fields = ("reach", "support", "minimum_ports", "score_floor")
    rows = []
    for rule in product((12, 20, 28), (0.70, 0.85, 0.95), (1, 2), (0.60, 0.75)):
        metrics, _ = score(cases, settings, rule)
        rows.append({**dict(zip(fields, rule, strict=False)), **metrics})
    best = max(rows, key=lambda row: (row["f1"], row["tp"], -row["recovered_boxes"]))
    improved = best["f1"] > baseline["f1"]

    output = Path(mkdtemp(prefix="opencv_wire_recovery.", dir="."))
    with (output / "validation_sweep.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(
        output / "validation_selection.json",
        {
            "cutoff": cutoff,
            "baseline": baseline,
            "best_recovery_candidate": best,
            "selected_recovery": best if improved else None,
        },
    )
    print(f"Validation port F1: {baseline['f1']:.2%} -> {best['f1']:.2%}")
    print(f"Saved to {output}")

    if not improved:
        print("Recovery did not improve validation F1. Held-out scoring skipped.")
        return

    test_cases = held_out_cases(settings, cutoff)
    test_baseline, _ = score(test_cases, settings)
    if tuple(test_baseline[key] for key in keys) != (57, 93, 78):
        raise ValueError(f"Held-out baseline mismatch: {test_baseline}")
    locked_rule = tuple(best[field] for field in fields)
    recovered, exports = score(test_cases, settings, locked_rule)
    write_json(
        output / "test_metrics.json",
        {
            "cutoff": cutoff,
            "rule": dict(zip(fields, locked_rule, strict=False)),
            "baseline": test_baseline,
            "recovered": recovered,
        },
    )
    write_json(output / "test_recovered_ports.json", exports)
    print(f"Held-out port F1: {test_baseline['f1']:.2%} -> {recovered['f1']:.2%}")


if __name__ == "__main__":
    main()
