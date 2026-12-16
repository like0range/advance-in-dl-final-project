#!/bin/bash
#SBATCH --job-name=parta-verify-gold-p1
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --account=eece7398.202710
#SBATCH --output=logs/%x-%j.out
# Assistant verification pass 1: held-out gold v3 vs the PDF text layer. Reads PDFs + gold only; writes data/gold_v3_verification/.
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh" || true
python -m parta.verify_gold_v3 --split test
