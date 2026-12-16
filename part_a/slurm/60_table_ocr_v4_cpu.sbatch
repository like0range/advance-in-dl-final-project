#!/bin/bash
#SBATCH --job-name=parta-table-ocr-v4
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --partition=short
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# v4 step 1 (no model): tests, then EasyOCR of table-like crops + This-work column detection for all 38 papers.
# Writes data/table_ocr_v4/<paper>.json only (never overwrites).
python -m pytest -q tests
python -m parta.table_ocr_v4 --manifest data/manifest_v3.json
echo "DONE $(date -Is)"
