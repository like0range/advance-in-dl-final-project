"""File formats and run locations shared by the experiment scripts."""

import csv
import json
import os
from pathlib import Path


# Preserve the original run names for reproducing the published split.
def detector_run() -> Path:
    return Path(os.getenv("DETECTOR_TEST_RUN", "test_comparison.1944067"))


def yolo11_run() -> str:
    return os.getenv("YOLO11_RUN", "yolo11s_real_only.2011589")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value, *, ensure_ascii=True):
    text = json.dumps(value, indent=2, ensure_ascii=ensure_ascii)
    path.write_text(text + "\n", encoding="utf-8")


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"Cannot infer CSV columns from empty results for {path}")
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_unicode_json(path, value):
    """Keep diagram labels legible in dataset and graph exports."""
    write_json(path, value, ensure_ascii=False)
