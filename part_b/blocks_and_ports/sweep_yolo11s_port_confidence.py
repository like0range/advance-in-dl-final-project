"""Run the validation confidence sweep and save the selected cutoff."""

from pathlib import Path
from tempfile import mkdtemp

from experiment_io import read_json, write_csv, write_json, yolo11_run
from port_threshold_selection import sweep


def main():
    method = "yolo11s"
    run = Path(yolo11_run())
    predictions = read_json(run / "validation_predictions.json")
    rows, best = sweep(method, predictions)
    output = Path(mkdtemp(prefix="yolo11s_port_confidence_val.", dir=run))
    write_csv(output / "validation_thresholds.csv", rows)
    write_json(
        output / "selected_threshold.json",
        {
            "split": "val",
            "criterion": "Highest port F1, then highest recall, then lowest cutoff",
            "baseline": rows[0],
            "selected": best,
        },
    )
    print(f"\nSelected cutoff: {best['cutoff']:.3f}")
    print(f"False ports: {rows[0]['fp']} -> {best['fp']}")
    print(f"True ports:  {rows[0]['tp']} -> {best['tp']}")
    print(f"Saved results to {output}")


if __name__ == "__main__":
    main()
