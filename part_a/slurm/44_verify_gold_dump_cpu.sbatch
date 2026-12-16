#!/bin/bash
#SBATCH --job-name=parta-verify-gold-dump
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:40:00
#SBATCH --account=eece7398.202710
#SBATCH --output=logs/%x-%j.out
# Assistant verification pass 2 inputs: page text + page images of held-out PDFs (for checking gold only). Writes data/gold_v3_verification/pages/.
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh" || true
python - <<PY
import json, fitz
from pathlib import Path
m = json.load(open("data/manifest_v3.json"))
out = Path("data/gold_v3_verification/pages")
for p in m["papers"]:
    if p["split"] != "test":
        continue
    d = out / p["paper_id"]; d.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(p["pdf"])
    for i, pg in enumerate(doc):
        (d / f"page_{i+1:02d}.txt").write_text(pg.get_text(), encoding="utf-8")
        pg.get_pixmap(dpi=110).save(str(d / f"page_{i+1:02d}.png"))
    print(p["paper_id"], len(doc))
PY
cd data/gold_v3_verification && tar czf pages_test.tgz pages && ls -la pages_test.tgz
