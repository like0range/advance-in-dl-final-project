"""Compare the original and confidence-filtered predictions on a handoff ZIP."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from audit_false_ports import audit_image

FIELDS = ("method", "variant", "cutoff", "boxes", "tp", "fp", "fn", "precision", "recall", "f1")


def read_json(archive, path):
    return json.loads(archive.read(path))


def compare(archive, thresholds):
    manifest_path, = [name for name in archive.namelist() if name.endswith("/manifest.json")]
    root = manifest_path.removesuffix("manifest.json")
    manifest = read_json(archive, root + "manifest.json")
    if set(thresholds) != set(manifest["methods"]):
        raise ValueError("Cutoffs must cover every method in the handoff.")
    settings = read_json(archive, root + "protocol/port_settings.json")
    with archive.open(root + "protocol/test_port_metrics.csv") as file:
        saved = {r["method"]: r for r in csv.DictReader(io.TextIOWrapper(file, encoding="utf-8-sig"))}

    rows, exports = [], {}
    for method, cutoff in thresholds.items():
        if not 0 <= cutoff <= 1:
            raise ValueError(f"Invalid confidence cutoff for {method}: {cutoff}")
        original, filtered = Counter(), Counter()
        for image_name in manifest["images"]:
            filename = Path(image_name).with_suffix(".json").name
            reference = read_json(archive, root + f"manual/{filename}")["blocks"]
            entry = read_json(archive, root + f"predictions/{method}/{filename}")
            with archive.open(root + "images/" + image_name) as image:
                header = image.read(24)
            if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
                raise ValueError(f"Expected a PNG image: {image_name}")
            width, height = struct.unpack(">II", header[16:24])
            scale = settings["long_side"] / max(width, height)
            boxes = entry["blocks"]
            retained = [box for box in boxes if box["detector_score"] >= cutoff]
            original.update(audit_image(boxes, reference, scale, settings))
            filtered.update(audit_image(retained, reference, scale, settings))
            exports[f"predictions_filtered/{method}/{filename}"] = {**entry, "blocks": retained}

        baseline = metrics(method, "original", 0.0, original)
        if any(baseline[key] != int(saved[method][key]) for key in ("tp", "fp", "fn")):
            raise ValueError(f"Original counts differ from saved baseline for {method}.")
        rows.extend((baseline, metrics(method, "filtered", cutoff, filtered)))
    return root, manifest, rows, exports


def metrics(method, variant, cutoff, counts):
    tp, fn = counts["tp"], counts["fn"]
    fp = counts["fp_low_iou"] + counts["fp_extra_overlap"] + counts["fp_matched_box"]
    return dict(
        method=method, variant=variant, cutoff=cutoff, boxes=counts["predicted_boxes"],
        tp=tp, fp=fp, fn=fn, precision=tp / (tp + fp) if tp + fp else 0.0,
        recall=tp / (tp + fn) if tp + fn else 0.0,
        f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
    )


def comparison_csv(rows):
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue()


def add_arguments(parser):
    parser.add_argument("handoff", type=Path, help="Original unfiltered handoff ZIP")
    parser.add_argument("output", type=Path, help="New output path")
    parser.add_argument("--cutoffs", type=Path, default=Path(__file__).parent / "configs/port_cutoffs.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    args = parser.parse_args()
    cutoffs = json.loads(args.cutoffs.read_text(encoding="utf-8"))
    with ZipFile(args.handoff) as archive:
        _, _, rows, _ = compare(archive, cutoffs)
    with args.output.open("x", encoding="utf-8", newline="") as file:
        file.write(comparison_csv(rows))
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
