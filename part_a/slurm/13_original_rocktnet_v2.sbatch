#!/bin/bash
#SBATCH --job-name=parta-rocktnet-v2
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Original RoCktNet (pinned, unmodified, rule-based, CPU) on all v2 corpus papers -> results/original_rocktnet_v2/.
# Outputs only; held-out papers are not scored before the v2 freeze. Resumable (skips finished papers).
python -m parta.run_original_v2 --manifest data/manifest_v2.json
echo "DONE $(date -Is)"
