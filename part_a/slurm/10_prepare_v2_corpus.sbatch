#!/bin/bash
#SBATCH --job-name=parta-prep-v2-corpus
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Docling evidence v2 for every paper in data/manifest_v2.json (already-prepared papers are kept).
python -m parta.prepare_v2 --manifest data/manifest_v2.json
echo "DONE $(date -Is)"
