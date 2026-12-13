"""Add the YOLO11-S follow-up to the verified circuit graph handoff."""

import argparse
import csv
import io
import json
import math
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from experiment_io import read_json, yolo11_run
from graph_archive_io import handoff_root

METHOD = "yolo11s"
RUN = yolo11_run()
METRICS = {
    "test_block_metrics.csv": "test_comparison.csv",
    "test_ocr_metrics.csv": "downstream/test_ocr_comparison.csv",
    "test_port_metrics.csv": "downstream/test_port_comparison.csv",
}


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def build(project, base_path, output, label_box):
    if output.exists():
        raise FileExistsError(output)
    run = project / RUN
    predictions = read_json(run / "test_predictions.json")
    exports = read_json(run / "downstream/yolo11s_ports.json")
    by_name = {row["image"]: row for row in exports}
    by_id = defaultdict(list)
    for row in predictions:
        by_id[row["image_id"]].append(row)

    with ZipFile(base_path) as base:
        if base.testzip() is not None:
            raise ValueError("The original handoff ZIP is corrupt.")
        root = handoff_root(base)
        manifest_key = root + "manifest.json"
        readme_key = root + "README.md"
        manifest = json.loads(base.read(manifest_key))
        names = manifest["images"]
        if (
            len(names) != 5
            or manifest["manual_blocks"] != 37
            or manifest["manual_external_ports"] != 31
            or manifest["manual_parent_links"] != 5
            or METHOD in manifest["methods"]
            or len(by_name) != len(exports)
            or set(by_name) != set(names)
            or not set(by_id) <= {row["image_id"] for row in exports}
        ):
            raise ValueError(
                "The original handoff and YOLO11-S outputs must match the fixed test split."
            )

        replacements = {}
        new_rows = {}
        for dest, relative_source in METRICS.items():
            key = root + "protocol/" + dest
            new_data = (run / relative_source).read_bytes()
            rows = csv_rows(new_data)
            old_rows = csv_rows(base.read(key))
            if (
                len(rows) != len(old_rows) + 1
                or rows[:-1] != old_rows
                or rows[-1]["method"] != METHOD
            ):
                raise ValueError(f"Comparison metrics do not extend the original table: {dest}")
            replacements[key] = new_data
            new_rows[dest] = rows[-1]

        ocr_settings = json.loads(base.read(root + "protocol/ocr_settings.json"))
        port_settings = json.loads(base.read(root + "protocol/port_settings.json"))
        cap = port_settings["max_boxes_per_image"]
        psm = ocr_settings["psm"]
        inventory = {"blocks": 0, "ports": 0, "ocr_labels": 0, "ocr_timeouts": 0}
        for name in names:
            exported = by_name[name]
            image_id = exported["image_id"]
            blocks = exported["blocks"]
            ranked = sorted(by_id[image_id], key=lambda pred: pred["score"], reverse=True)[:cap]
            if len(ranked) != len(blocks):
                raise ValueError(f"{name}: YOLO11-S detector and port box counts differ.")

            with Image.open(io.BytesIO(base.read(root + "images/" + name))) as original:
                gray = original.convert("L")
            labeled = []
            for pred, block in zip(ranked, blocks, strict=True):
                x, y, width, height = pred["bbox"]
                expected_box = (x, y, x + width, y + height)
                if not all(
                    math.isclose(a, b, rel_tol=0, abs_tol=1e-6)
                    for a, b in zip(expected_box, block["bbox_xyxy"], strict=True)
                ):
                    raise ValueError(f"{name}: YOLO11-S detector and port boxes are out of order.")
                label, status = label_box(gray, block["bbox_xyxy"], psm)
                labeled.append(
                    {
                        **block,
                        "label": label,
                        "detector_score": pred["score"],
                        "ocr_status": status,
                    }
                )
                inventory["blocks"] += 1
                inventory["ports"] += len(block["ports"])
                inventory["ocr_labels"] += bool(label)
                inventory["ocr_timeouts"] += status == "timeout"
            destination = root + f"predictions/{METHOD}/{Path(name).stem}.json"
            replacements[destination] = encode(
                {
                    "image": name,
                    "image_id": image_id,
                    "method": METHOD,
                    "blocks": labeled,
                }
            )

        test = new_rows["test_block_metrics.csv"]
        port = new_rows["test_port_metrics.csv"]
        if not (
            inventory["blocks"] == len(predictions) == int(test["detections"]) == 438
            and inventory["ports"] == int(port["tp"]) + int(port["fp"]) == 2487
        ):
            raise ValueError(f"YOLO11-S export counts do not match the evaluation: {inventory}")
        manifest["methods"][METHOD] = inventory
        manifest["yolo11s_followup"] = {
            "run": RUN,
            "selected_epoch": 60,
            "scope": "Follow-up on the previously evaluated test split.",
        }
        replacements[manifest_key] = encode(manifest)
        readme = base.read(readme_key).decode()
        readme = readme.replace(
            "YOLOv6, Faster R-CNN and OpenCV boxes",
            "YOLOv6, Faster R-CNN, OpenCV and YOLO11-S boxes",
        )
        readme = readme.replace("the three prediction sets", "the four prediction sets")
        readme += (
            "\nYOLO11-S is a follow-up on the same five held-out diagrams. "
            "Its checkpoint was selected at epoch 60 using validation AP at IoU 0.50.\n"
        )
        replacements[readme_key] = readme.encode()

        with TemporaryDirectory(dir=output.parent) as temporary:
            candidate = Path(temporary) / output.name
            with ZipFile(candidate, "w", ZIP_DEFLATED) as archive:
                unchanged = [name for name in base.namelist() if name not in replacements]
                for name in unchanged:
                    archive.writestr(name, base.read(name))
                for name, payload in replacements.items():
                    archive.writestr(name, payload)
            with ZipFile(candidate) as archive:
                if archive.testzip() is not None:
                    raise RuntimeError("Handoff archive integrity check failed.")
                if any(archive.read(name) != base.read(name) for name in unchanged):
                    raise RuntimeError("An original handoff file changed.")
                predicted_files = [
                    entry
                    for entry in archive.namelist()
                    if entry.startswith(root + "predictions/") and entry.endswith(".json")
                ]
                if len(predicted_files) != 20:
                    raise RuntimeError("Expected 20 prediction JSONs for four methods.")
            candidate.rename(output)
    print(f"Saved verified handoff: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base", type=Path, default=Path(__file__).with_name("graph_handoff_complete.zip")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # PYTHONPATH is set to the project root by the batch launcher.
    from export_graph_handoff import box_label

    build(Path.cwd(), args.base, args.output.resolve(), box_label)


if __name__ == "__main__":
    main()
