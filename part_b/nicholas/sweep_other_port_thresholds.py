import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from zipfile import ZipFile

import cv2
import evaluate_block_ocr as ocr
import evaluate_ports as ports


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("method", choices=["opencv", "faster_rcnn", "yolov6"])
    parser.add_argument("validation_predictions", type=Path)
    args = parser.parse_args()

    predictions = read_json(args.validation_predictions)
    required = {"image_id", "bbox", "score"}
    if not isinstance(predictions, list) or not predictions or any(
        not isinstance(row, dict) or not required <= row.keys()
        for row in predictions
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

    with TemporaryDirectory(prefix="port_thresholds_") as tmp:
        ports.TEST_RUN = Path(tmp)
        method_dir = ports.TEST_RUN / args.method
        method_dir.mkdir()
        prediction_file = method_dir / "predictions.json"

        for cutoff in thresholds:
            kept = [row for row in predictions if row["score"] >= cutoff]
            ports.write_json(prediction_file, kept)
            result, _, _ = ports.evaluate(args.method, diagrams, settings["profile"])
            row = {
                "cutoff": cutoff,
                "boxes": len(kept),
                **{k: result[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")},
            }
            rows.append(row)

    best = max(rows, key=lambda row: (row["f1"], row["recall"], -row["cutoff"]))
    output = Path(mkdtemp(prefix=f"{args.method}_port_confidence_val.", dir="."))
    ports.write_csv(output / "validation_thresholds.csv", rows)
    ports.write_json(output / "selected_threshold.json", {
        "method": args.method,
        "split": "val",
        "source_predictions": str(args.validation_predictions.resolve()),
        "baseline": rows[0],
        "selected": best,
    })
    print(f"\nSelected {args.method} cutoff: {best['cutoff']:.3f}")
    print(f"Validation port F1: {rows[0]['f1']:.2%} -> {best['f1']:.2%}")
    print(f"Saved to {output}")


if __name__ == "__main__":
    main()
