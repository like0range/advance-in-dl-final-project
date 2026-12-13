"""Run the validation confidence sweep and save the selected cutoff."""

import argparse
from pathlib import Path
from tempfile import mkdtemp

from experiment_io import read_json, write_csv, write_json
from port_threshold_selection import sweep


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("method", choices=["opencv", "faster_rcnn", "yolov6"])
    parser.add_argument("validation_predictions", type=Path)
    args = parser.parse_args()

    predictions = read_json(args.validation_predictions)
    rows, best = sweep(args.method, predictions)
    output = Path(mkdtemp(prefix=f"{args.method}_port_confidence_val.", dir="."))
    write_csv(output / "validation_thresholds.csv", rows)
    write_json(
        output / "selected_threshold.json",
        {
            "method": args.method,
            "split": "val",
            "source_predictions": str(args.validation_predictions.resolve()),
            "baseline": rows[0],
            "selected": best,
        },
    )
    print(f"\nSelected {args.method} cutoff: {best['cutoff']:.3f}")
    print(f"Validation port F1: {rows[0]['f1']:.2%} -> {best['f1']:.2%}")
    print(f"Saved to {output}")


if __name__ == "__main__":
    main()
