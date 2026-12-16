#!/bin/bash
#SBATCH --job-name=parta-fetch-check
#SBATCH --partition=short
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:15:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Verify every corpus PDF against the SHA-256 in data/manifest_v3.json (no download).
python -m parta.fetch_pdfs_v3 --check
echo "DONE $(date -Is)"
