"""Package held-out diagrams and block/port predictions for connector tracing."""

import argparse
import json
import math
from pathlib import Path
from shutil import copy2, make_archive
from subprocess import TimeoutExpired
from zipfile import ZipFile

from PIL import Image

from evaluate_block_ocr import ARCHIVE, DATA, METHODS, TESSERACT, TEST_RUN, recognize, xywh_to_xyxy
from experiment_io import read_json, write_unicode_json

PORT_RUN = Path("port_test_01")
OCR_RUN = Path("ocr_comparison_01")
PORT_SETTINGS = Path("port_validation_01/settings.json")


def box_label(image, box, psm):
    x1, y1, x2, y2 = box
    if min(image.width, math.ceil(x2)) <= max(0, math.floor(x1)) or min(
        image.height, math.ceil(y2)
    ) <= max(0, math.floor(y1)):
        return "", "empty_crop"
    try:
        text = recognize(image, box, psm)
    except TimeoutExpired:
        return "", "timeout"
    return text, "recognized" if text else "blank"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output
    archive_path = output.with_suffix(".zip")
    if output.exists() or archive_path.exists():
        parser.error("Choose a new output name.")

    if not TESSERACT.is_file():
        raise FileNotFoundError(TESSERACT)

    ocr_settings = read_json(OCR_RUN / "settings.json")
    port_settings = read_json(PORT_SETTINGS)
    psm = ocr_settings["psm"]
    top_k = port_settings["max_boxes_per_image"]
    test = read_json(DATA / "annotations/instances_test.json")
    entries = {Path(entry["file_name"]).name: entry for entry in test["images"]}
    if len(entries) != 5 or len(test["annotations"]) != 37:
        raise ValueError("Expected the fixed five-diagram, 37-box test split.")

    detector_boxes = {}
    port_exports = {}
    for method in METHODS:
        predictions = read_json(TEST_RUN / method / "predictions.json")
        detector_boxes[method] = {
            name: sorted(
                (pred for pred in predictions if pred["image_id"] == entry["id"]),
                key=lambda pred: pred["score"],
                reverse=True,
            )[:top_k]
            for name, entry in entries.items()
        }

        exported = read_json(PORT_RUN / f"{method}_ports.json")
        port_exports[method] = {item["image"]: item for item in exported}
        if set(port_exports[method]) != set(entries):
            raise ValueError(f"{method}: port export does not match the test split.")

        # Verify that port boxes and detector scores refer to the same detections.
        for name, entry in entries.items():
            exported_image = port_exports[method][name]
            if exported_image["image_id"] != entry["id"]:
                raise ValueError(f"{method}/{name}: image IDs differ.")
            boxes = exported_image["blocks"]
            ranked = detector_boxes[method][name]
            if len(boxes) != len(ranked):
                raise ValueError(f"{method}/{name}: detection counts differ.")
            for block, pred in zip(boxes, ranked, strict=False):
                expected = xywh_to_xyxy(pred["bbox"])
                if not all(
                    math.isclose(a, b, rel_tol=0, abs_tol=1e-6)
                    for a, b in zip(block["bbox_xyxy"], expected, strict=True)
                ):
                    raise ValueError(f"{method}/{name}: detection order or box coordinates differ.")

    for folder in ("images", "manual", "protocol", *(f"predictions/{m}" for m in METHODS)):
        (output / folder).mkdir(parents=True)

    inventory = {
        method: {"blocks": 0, "ports": 0, "ocr_labels": 0, "ocr_timeouts": 0} for method in METHODS
    }
    reference_fields = []

    with ZipFile(ARCHIVE) as original:
        for name, entry in sorted(entries.items()):
            stem = Path(name).stem
            source = f"Circuit_Development_Dataset/{stem}"
            payload = original.read(f"{source}.json")
            manual = json.loads(payload)
            if Path(manual["image"]).name != name:
                raise ValueError(f"Manual annotation names a different image: {name}")

            image_path = output / "images" / name
            image_path.write_bytes(original.read(f"Circuit_Development_Dataset/{name}"))
            (output / "manual" / f"{stem}.json").write_bytes(payload)
            reference_fields.append(
                {
                    "image": name,
                    "manual_has_external_ports_field": "external_ports" in manual,
                    "manual_blocks_with_parent_block_id": sum(
                        block.get("parent_block_id") is not None for block in manual["blocks"]
                    ),
                }
            )

            with Image.open(image_path) as source_image:
                image = source_image.convert("L")
            if image.size != (entry["width"], entry["height"]):
                raise ValueError(f"Image dimensions differ from the test export: {name}")

            for method in METHODS:
                blocks = []
                exported = port_exports[method][name]
                for block, pred in zip(
                    exported["blocks"], detector_boxes[method][name], strict=False
                ):
                    label, status = box_label(image, block["bbox_xyxy"], psm)
                    blocks.append(
                        {
                            **block,
                            "label": label,
                            "detector_score": pred["score"],
                            "ocr_status": status,
                        }
                    )
                    inventory[method]["blocks"] += 1
                    inventory[method]["ports"] += len(block["ports"])
                    inventory[method]["ocr_labels"] += bool(label)
                    inventory[method]["ocr_timeouts"] += status == "timeout"

                write_unicode_json(
                    output / "predictions" / method / f"{stem}.json",
                    {
                        "image": name,
                        "image_id": entry["id"],
                        "method": method,
                        "blocks": blocks,
                    },
                )

    protocol_files = {
        OCR_RUN / "settings.json": "ocr_settings.json",
        PORT_SETTINGS: "port_settings.json",
        TEST_RUN / "test_comparison.csv": "test_block_metrics.csv",
        OCR_RUN / "test_ocr_summary.csv": "test_ocr_metrics.csv",
        PORT_RUN / "test_port_summary.csv": "test_port_metrics.csv",
    }
    for original, name in protocol_files.items():
        copy2(original, output / "protocol" / name)

    write_unicode_json(
        output / "manifest.json",
        {
            "split": "test",
            "images": sorted(entries),
            "manual_blocks": len(test["annotations"]),
            "max_retained_blocks_per_image": top_k,
            "methods": inventory,
            "manual_metadata_inventory": reference_fields,
        },
    )

    (output / "README.md").write_text(
        "# Circuit graph handoff\n\n"
        "`images/` contains the five original held-out diagrams. `manual/` "
        "contains the original block and port annotations. "
        "`predictions/<method>/` contains each method's blocks with OCR labels "
        "and predicted ports. Blank labels have an OCR status field.\n\n"
        "Coordinates are zero-based original-image pixels. The origin is at the "
        "upper left. `bbox_xyxy` is `[xmin, ymin, xmax, ymax]`. Port `xy` is `[x, y]`. "
        "IDs are scoped to the image and method.\n\n"
        "Detections were ranked by detector score and capped at "
        f"{top_k} per image. Detector scores are method-specific. "
        "External ports and parent block IDs are available only where the "
        "original manual annotations provide them. The automatic files contain "
        "no inferred hierarchy or external-port assignments.\n\n"
        "`protocol/` contains the frozen settings and test metrics. "
        "Run connector tracing first with `manual/`, then with each method in "
        "`predictions/` to measure the effect of predicted blocks and ports.\n",
        encoding="utf-8",
    )

    archive = make_archive(
        str(archive_path.with_suffix("")), "zip", root_dir=output.parent, base_dir=output.name
    )
    with ZipFile(archive) as check:
        if check.testzip() is not None:
            raise RuntimeError("Handoff archive integrity check failed.")

    print(f"Saved handoff archive: {archive}")


if __name__ == "__main__":
    main()
