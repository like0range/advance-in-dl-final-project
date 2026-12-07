import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from zipfile import ZipFile

import cv2
import evaluate_block_ocr as ocr
import evaluate_ports as ports


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    method = "yolo11s"
    run = Path(os.environ.get("YOLO11_RUN", "yolo11s_real_only.2011589"))
    predictions = read_json(run / "validation_predictions.json")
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
    if len(diagrams) != 5 or not predictions:
        raise ValueError("Expected five validation diagrams and saved predictions.")
    if {row["image_id"] for row in predictions} - set(diagrams):
        raise ValueError("A prediction has an image ID outside the validation split.")

    cv2.setNumThreads(1)
    thresholds = [0.0, 0.01, 0.025, 0.05, 0.075]
    thresholds += [i / 100 for i in range(10, 100, 5)]
    rows = []

    with TemporaryDirectory(prefix="yolo11s_val_ports_") as tmp:
        ports.TEST_RUN = Path(tmp)
        prediction_dir = ports.TEST_RUN / method
        prediction_dir.mkdir()
        prediction_file = prediction_dir / "predictions.json"

        for cutoff in thresholds:
            kept = [row for row in predictions if row["score"] >= cutoff]
            ports.write_json(prediction_file, kept)
            result, _, _ = ports.evaluate(method, diagrams, settings["profile"])
            baseline_tp = rows[0]["tp"] if rows else result["tp"]
            row = {
                "cutoff": cutoff,
                "boxes": len(kept),
                **{key: result[key] for key in ("tp", "fp", "fn", "precision", "recall", "f1")},
                "tp_retained": result["tp"] / baseline_tp if baseline_tp else None,
            }
            rows.append(row)

    best = max(rows, key=lambda row: (row["f1"], row["recall"], -row["cutoff"]))
    output = Path(mkdtemp(prefix="yolo11s_port_confidence_val.", dir=run))
    ports.write_csv(output / "validation_thresholds.csv", rows)
    ports.write_json(output / "selected_threshold.json", {
        "split": "val",
        "criterion": "Highest port F1, then highest recall, then lowest cutoff",
        "baseline": rows[0],
        "selected": best,
    })
    print(f"\nSelected cutoff: {best['cutoff']:.3f}")
    print(f"False ports: {rows[0]['fp']} -> {best['fp']}")
    print(f"True ports:  {rows[0]['tp']} -> {best['tp']}")
    print(f"Saved results to {output}")


if __name__ == "__main__":
    main()
