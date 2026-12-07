#!/usr/bin/env python3
"""Reproduce and break down block-port errors from a RoCktNet handoff ZIP."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import struct
from zipfile import ZipFile


def box_iou(first, second):
    intersection = math.prod(
        max(0, min(first[axis + 2], second[axis + 2]) - max(first[axis], second[axis]))
        for axis in (0, 1)
    )
    area = sum((box[2] - box[0]) * (box[3] - box[1]) for box in (first, second))
    union = area - intersection
    return intersection / union if union > 0 else 0.0


def count_port_matches(predicted, reference, scale, tolerance):
    neighbors = [
        [
            j for j, ref in enumerate(reference)
            if math.dist(port["xy"], ref["xy"]) * scale <= tolerance
        ]
        for port in predicted
    ]
    owners = {}

    def assign(prediction, visited):
        for ref_index in neighbors[prediction]:
            if ref_index in visited:
                continue
            visited.add(ref_index)
            if ref_index not in owners or assign(owners[ref_index], visited):
                owners[ref_index] = prediction
                return True
        return False

    # Allow reassignment so a nearby prediction cannot block a second valid pair.
    for index in range(len(predicted)):
        assign(index, set())
    return len(owners)


def audit_image(predicted, reference, scale, settings):
    unclaimed = set(range(len(reference)))
    threshold = settings["box_iou"]
    counts = Counter(reference_boxes=len(reference))
    ranked = sorted(predicted, key=lambda box: -box["detector_score"])
    for box in ranked[:settings["max_boxes_per_image"]]:
        counts["predicted_boxes"] += 1
        ports = box["ports"]
        overlaps = [box_iou(box["bbox_xyxy"], ref["bbox_xyxy"]) for ref in reference]
        best = max(sorted(unclaimed), key=overlaps.__getitem__, default=None)
        if best is not None and overlaps[best] >= threshold:
            unclaimed.remove(best)
            counts["matched_boxes"] += 1
            matches = count_port_matches(
                ports, reference[best]["ports"], scale, settings["tolerance"]
            )
            counts["tp"] += matches
            counts["fp_matched_box"] += len(ports) - matches
            if box["detector_score"] < 0.10:
                counts["tp_score_below_0_10"] += matches
            continue

        reason = "fp_extra_overlap" if max(overlaps, default=0.0) >= threshold else "fp_low_iou"
        counts[reason] += len(ports)
        if box["detector_score"] < 0.10:
            counts["fp_unmatched_score_below_0_10"] += len(ports)

    counts["fn"] = sum(len(box["ports"]) for box in reference) - counts["tp"]
    return counts


def audit_archive(archive):
    manifests = [name for name in archive.namelist() if Path(name).name == "manifest.json"]
    if len(manifests) != 1:
        raise ValueError("Expected exactly one manifest.json in the handoff ZIP.")
    root = manifests[0].removesuffix("manifest.json")

    def read_json(name):
        return json.loads(archive.read(root + name))

    manifest = read_json("manifest.json")
    settings = read_json("protocol/port_settings.json")
    metrics_file = archive.read(root + "protocol/test_port_metrics.csv").decode("utf-8-sig")
    expected = {row["method"]: row for row in csv.DictReader(metrics_file.splitlines())}
    totals = {method: Counter() for method in manifest["methods"]}
    for name in manifest["images"]:
        annotation = Path(name).with_suffix(".json").name
        reference = read_json(f"manual/{annotation}")["blocks"]
        with archive.open(root + f"images/{name}") as image:
            header = image.read(24)
        if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
            raise ValueError(f"Expected a PNG image for {name}.")
        width, height = struct.unpack(">II", header[16:24])
        scale = settings["long_side"] / max(width, height)
        for method, counts in totals.items():
            predicted = read_json(f"predictions/{method}/{annotation}")["blocks"]
            counts.update(audit_image(predicted, reference, scale, settings))

    rows = []
    for method, counts in totals.items():
        unmatched = counts["fp_low_iou"] + counts["fp_extra_overlap"]
        false_positives = unmatched + counts["fp_matched_box"]
        actual = (counts["tp"], false_positives, counts["fn"])
        recorded = tuple(int(expected[method][key]) for key in ("tp", "fp", "fn"))
        if actual != recorded:
            raise ValueError(f"{method}: reproduced TP/FP/FN {actual}, CSV records {recorded}.")
        rows.append(dict(
            method=method,
            predicted_boxes=counts["predicted_boxes"],
            reference_boxes=counts["reference_boxes"],
            matched_boxes=counts["matched_boxes"],
            tp=actual[0],
            fp=actual[1],
            fn=actual[2],
            fp_low_iou=counts["fp_low_iou"],
            fp_extra_overlap=counts["fp_extra_overlap"],
            fp_unmatched_box=unmatched,
            fp_matched_box=counts["fp_matched_box"],
            pct_fp_unmatched_box=round(100 * unmatched / false_positives, 2) if false_positives else 0,
            fp_unmatched_score_below_0_10=counts["fp_unmatched_score_below_0_10"],
            tp_score_below_0_10=counts["tp_score_below_0_10"],
        ))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff_zip", type=Path, help="Path to the YOLO11-S graph handoff ZIP")
    parser.add_argument("--csv", type=Path, help="Optional path for the breakdown CSV")
    args = parser.parse_args()

    try:
        with ZipFile(args.handoff_zip) as archive:
            rows = audit_archive(archive)
        if args.csv:
            with args.csv.open("w", encoding="utf-8", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"Audit failed: {error}\n")

    if args.csv:
        print(f"Saved port audit to {args.csv}")
        return

    print(f"{'Method':<12} {'TP':>4} {'FP':>5} {'FN':>4} {'Low IoU':>8} {'Extra overlap':>14} {'Matched box':>12} {'Unmatched %':>12}")
    for row in rows:
        print(
            f"{row['method']:<12} {row['tp']:>4} {row['fp']:>5} {row['fn']:>4} "
            f"{row['fp_low_iou']:>8} {row['fp_extra_overlap']:>14} {row['fp_matched_box']:>12} "
            f"{row['pct_fp_unmatched_box']:>11.2f}%"
        )


if __name__ == "__main__":
    main()
