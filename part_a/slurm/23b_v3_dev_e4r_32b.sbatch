#!/bin/bash
#SBATCH --job-name=parta-v3-dev-e4r-32b
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --constraint=a100@80g
#SBATCH --exclude=d1028
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Part A v3 corpus, 11 dev papers (4 arXiv + 7 IEEE): Stage N v3b + Stage D v3 + Stage C v2, 32b, plain and structured.
# e4r = e4 rerun: e4 32B (12389604) was OOM-killed on d1028 after run.py gained the v3b evidence option, so its folder refuses resume (code hash). Same settings.
# Resumable: resubmit after a timeout. Evaluation runs separately once the dev gold v3 exists.
python -m pytest -q tests
python -m parta.run --manifest data/manifest_v3.json --split dev --exp e4r --model 32b --methods plain structured --d-probe v3 --stage-c v2
echo "DONE $(date -Is)"
