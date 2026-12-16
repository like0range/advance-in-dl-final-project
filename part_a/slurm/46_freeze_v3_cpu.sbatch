#!/bin/bash
#SBATCH --job-name=parta-freeze-v3
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --account=eece7398.202710
#SBATCH --output=logs/%x-%j.out
# Gold structure check, tests, then freeze the v3 protocol (held-out gold verified by the AI assistant; human spot-check pending).
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
python check_gold_v3.py
python -m pytest -q tests -p no:cacheprovider
python -m parta.freeze_v3 freeze --reviewer "assistant_verification (Claude, AI assistant; not a human review). Human spot-check pending: data/gold_v3_spotcheck/"
python -m parta.freeze_v3 check && echo "FREEZE CHECK OK"
