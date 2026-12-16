"""Recompute graph extensions from the original AICR traces in a fresh folder."""

import csv
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parent


def main():
    for line in (root / "inputs.sha256").read_text().splitlines():
        expected, name = line.split("  ")
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(name)
    (root / "runs").mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="graphs-", dir=root / "runs"))
    archive = root / "data/EXP08_results.zip"
    source = root / "data/RoCktNet_PartB_Graph_Handoff_Final.zip"
    with ZipFile(archive) as z, ZipFile(source) as h:
        for name in z.namelist():
            if name.endswith(("08_connectivity.json", "09_directed_graph.json", "test_scope.json")):
                z.extract(name, out)
        for name in h.namelist():
            if "/images/" in name and name.endswith(".png"):
                for method in ["combined", "yolo11s"]:
                    target = (
                        out / method / "inputs/graph_handoff_1945861 2/images" / Path(name).name
                    )
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(h.read(name))
    subprocess.run([sys.executable, "experiments/exp08/graphs.py", str(out)], cwd=root, check=True)
    subprocess.run(
        [sys.executable, root / "experiments/review_edges.py", archive, source], cwd=out, check=True
    )
    for file in ["coverage.csv", "graph_images.csv", "EXP09/edges.csv"]:

        def rows(path):
            with path.open() as f:
                return list(csv.DictReader(f))

        if rows(out / file) != rows(root / "results" / Path(file).name):
            raise ValueError(file)
    print("Verified graph tables and audit", out)


if __name__ == "__main__":
    main()
