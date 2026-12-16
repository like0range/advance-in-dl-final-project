#!/bin/bash
#SBATCH --job-name=parta-apply-goldver
#SBATCH --partition=short
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --account=eece7398.202710
#SBATCH --output=logs/%x-%j.out
# Apply the assistant verification to held-out gold v3 (from data/gold_v3_preverify), label it, build the spot-check.
# Usage: sbatch slurm/45_apply_gold_verification_cpu.sbatch [--dry-run]
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh" || true
python -m parta.apply_gold_verification "$@"
