#!/bin/bash
#SBATCH --job-name=parta-v4h-check
#SBATCH --partition=short
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/parta_v4h/slurm/common_v4h.sh"
# Protocol v4-H pre-check (CPU): unit tests + every frozen v4 hash unchanged on the cluster copy (gguf exempt).
python -m pytest -q tests
python -m parta.freeze_v4h check
