"""Score YOLO11-S OCR and ports using the frozen test protocol."""
import csv
import json
import os
from pathlib import Path
from shutil import copy2
from zipfile import ZipFile

import cv2

import evaluate_block_ocr as ocr
import evaluate_ports as ports


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def append_comparison(source, destination, result):
    with source.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    ocr.write_csv(destination, [*rows, result])


def main():
    method = "yolo11s"
    run = Path(os.environ.get("YOLO11_RUN", "yolo11s_real_only.2011589"))
    output = run / "downstream"
    prediction_file = run / "test_predictions.json"
    predictions = read_json(prediction_file)

    ocr_settings = read_json(Path("ocr_comparison_01/settings.json"))
    port_settings = read_json(Path("port_validation_01/settings.json"))
    expected = {
        "tolerance": ports.TOLERANCE,
        "long_side": ports.LONG_SIDE,
        "box_iou": ports.BOX_IOU,
        "max_boxes_per_image": ports.MAX_BOXES,
    }
    if any(port_settings.get(key) != value for key, value in expected.items()):
        raise ValueError("Saved port settings do not match the original protocol.")
    if ocr_settings["match_iou"] != 0.50 or ocr_settings["max_detections_per_image"] != 100:
        raise ValueError("Saved OCR settings do not match the original protocol.")

    with ZipFile(ocr.ARCHIVE) as archive:
        diagrams = ocr.load_split(archive, "test", expected_blocks=37)
    if {item["image_id"] for item in predictions} - set(diagrams):
        raise ValueError("Some prediction IDs do not belong to the test split.")

    output.mkdir(exist_ok=False)

    ocr_result, ocr_details = ocr.score_method(
        method, diagrams, ocr_settings["psm"], predictions
    )
    ocr.write_csv(output / "yolo11s_ocr_per_block.csv", ocr_details)
    append_comparison(
        Path("ocr_comparison_01/test_ocr_summary.csv"),
        output / "test_ocr_comparison.csv",
        ocr_result,
    )

    # Point the existing port evaluator at a copy of this run's predictions.
    prediction_dir = output / method
    prediction_dir.mkdir()
    copy2(prediction_file, prediction_dir / "predictions.json")
    ports.TEST_RUN = output
    cv2.setNumThreads(1)
    port_result, port_details, port_export = ports.evaluate(
        method, diagrams, port_settings["profile"]
    )
    ports.write_csv(output / "yolo11s_port_per_image.csv", port_details)
    ports.write_json(output / "yolo11s_ports.json", port_export)
    append_comparison(
        Path("port_test_01/test_port_summary.csv"),
        output / "test_port_comparison.csv",
        port_result,
    )

    print(f"\nSaved downstream results to {output}/")


if __name__ == "__main__":
    main()
