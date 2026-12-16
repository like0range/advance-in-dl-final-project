#!/bin/bash
#SBATCH --job-name=parta-v3-dev-e6-7b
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
# Part A v3 corpus, 11 dev papers (4 arXiv + 7 IEEE): evidence v3b (table OCR + decimal-comma fix) + Stage N v4 (v1 prompt + completeness + preferred names; v3d checks) + Stage D v3 + Stage C v2, 7b, plain and structured.
# Resumable: resubmit after a timeout. Evaluation runs separately once the dev gold v3 exists.
python -m pytest -q tests
python -m parta.run --manifest data/manifest_v3.json --split dev --exp e6 --model 7b --methods plain structured --d-probe v3 --stage-c v2 --evidence v3b --n-probe v4
echo "DONE $(date -Is)"
