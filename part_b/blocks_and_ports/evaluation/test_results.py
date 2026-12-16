"""Consistency checks for the archived tables, independent of private data."""

import csv
import unittest
from pathlib import Path


def table(name):
    with (Path(__file__).parent / "results" / (name + ".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Results(unittest.TestCase):
    def test_ports(self):
        for row in table("ports"):
            images = [r for r in table("port_images") if r["method"] == row["method"]]
            self.assertEqual(len({r["image"] for r in images}), 5)
            tp, fp, fn = [sum(int(r[k]) for r in images) for k in ("tp", "fp", "fn")]
            self.assertEqual((tp, fp, fn), tuple(int(row[k]) for k in ("tp", "fp", "fn")))
            self.assertEqual(tp + fn, 135)
            self.assertAlmostEqual(float(row["f1"]), 2 * tp / (2 * tp + fp + fn))

    def test_ocr(self):
        for r in table("ocr"):
            self.assertEqual(int(r["labeled"]), 34)
            self.assertAlmostEqual(float(r["recovery"]), int(r["exact"]) / 34)
            self.assertAlmostEqual(float(r["accuracy"]), int(r["exact"]) / int(r["matched"]))

    def test_graphs(self):
        coverage = table("coverage")
        self.assertEqual(len(coverage), 8)
        for row in coverage:
            images = [
                r for r in table("graph_images") if all(r[k] == row[k] for k in ("method", "stage"))
            ]
            self.assertEqual(len({r["image"] for r in images}), 5)
            for key in ("ports", "attached", "nets", "port_edges", "block_edges", "linked"):
                self.assertEqual(int(row[key]), sum(int(r[key]) for r in images))
            if row["stage"] == "g2_h_i_experimental":
                for r in images:
                    edges = [
                        e
                        for e in table("edges")
                        if e["method"] == r["method"] and e["image"] == r["image"]
                    ]
                    self.assertEqual(len(edges), int(r["port_edges"]))


if __name__ == "__main__":
    unittest.main()
