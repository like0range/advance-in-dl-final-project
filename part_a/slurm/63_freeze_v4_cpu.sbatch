#!/bin/bash
#SBATCH --job-name=parta-freeze-v4
#SBATCH --partition=short
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Freeze protocol v4 (gold v4 human-verified; pipeline = frozen v3 outputs + Stage T, chosen on dev). Submit only
# after the dev decision is logged in IMPROVEMENT_LOG.md.
python -m pytest -q tests
python -m parta.freeze_v4 freeze --reviewer "Vikram Verma (manual verification of gold v4, 2026-12-12); v4 pipeline chosen on the 11 dev papers"
python -m parta.freeze_v4 check
echo "DONE $(date -Is)"
