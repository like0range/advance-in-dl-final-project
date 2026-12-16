#!/bin/bash
#SBATCH --job-name=parta-freeze-guard
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --account=eece7398.202710
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Expected: both commands refuse (protocol not frozen; gold not reviewed). Nothing is written.
python -m parta.freeze_v3 check || echo "check refused as expected"
python - <<PY
from parta import freeze_v3 as f
s, unrev, miss = f.snapshot(); print("unreviewed gold", len(unrev), "missing gold", len(miss))
print("final_config", f.FINAL_CONFIG)
if s: print("missing packs", [k for k,v in s["evidence_sha256"].items() if v=="MISSING"][:5], "n packs", len(s["evidence_sha256"]))
PY
