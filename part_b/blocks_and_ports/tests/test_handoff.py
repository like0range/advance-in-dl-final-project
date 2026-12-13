"""Exercise both public handoff commands without the research dataset."""

import base64
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class HandoffTest(unittest.TestCase):
    def test_filter_preserves_ids_and_original_predictions(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "source.zip"
            report = source.with_suffix(".csv")
            output = source.with_name("filtered.zip")
            cutoffs = json.loads((ROOT / "configs/port_cutoffs.json").read_text())
            block = {"id": "b1", "bbox_xyxy": [0, 0, 1, 1], "ports": [{"id": "p1", "xy": [0, 0]}]}
            metrics = ["method,tp,fp,fn"]
            with ZipFile(source, "w") as archive:
                archive.writestr(
                    "data/manifest.json",
                    json.dumps({"images": ["a.png"], "methods": list(cutoffs)}),
                )
                archive.write(
                    ROOT / "configs/port_validation_01.json", "data/protocol/port_settings.json"
                )
                archive.writestr("data/images/a.png", PNG)
                archive.writestr("data/manual/a.json", json.dumps({"blocks": [block]}))
                for method, cutoff in cutoffs.items():
                    boxes = [
                        dict(block, detector_score=cutoff),
                        dict(block, id="b2", detector_score=cutoff - 0.01),
                    ]
                    archive.writestr(
                        f"data/predictions/{method}/a.json", json.dumps({"blocks": boxes})
                    )
                    metrics.append(f"{method},1,1,0")
                archive.writestr("data/protocol/test_port_metrics.csv", "\n".join(metrics))

            for script, target in [
                ("compare_port_thresholds.py", report),
                ("build_port_filtered_handoff.py", output),
            ]:
                subprocess.run(
                    [sys.executable, ROOT / script, source, target],
                    cwd=folder,
                    check=True,
                    capture_output=True,
                )

            with ZipFile(output) as result, ZipFile(source) as original:
                self.assertIsNone(result.testzip())
                self.assertEqual(
                    report.read_bytes(),
                    result.read("data/protocol/test_port_confidence_comparison.csv"),
                )
                rows = list(csv.DictReader(report.read_text().splitlines()))
                self.assertEqual(len(rows), 2 * len(cutoffs))
                for method, cutoff in cutoffs.items():
                    name = f"data/predictions/{method}/a.json"
                    self.assertEqual(result.read(name), original.read(name))
                    filtered = json.loads(result.read(f"data/predictions_filtered/{method}/a.json"))
                    self.assertEqual(filtered["blocks"], [dict(block, detector_score=cutoff)])
                    scores = {r["variant"]: r["fp"] for r in rows if r["method"] == method}
                    self.assertEqual(scores, {"original": "1", "filtered": "0"})
