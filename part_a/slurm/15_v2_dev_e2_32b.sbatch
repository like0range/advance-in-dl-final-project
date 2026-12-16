#!/bin/bash
#SBATCH --job-name=parta-v2-dev-e2-32b
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --constraint=a100@80g
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Part A v2 on the 4 dev papers of manifest_v2 (Stage N v3b + Stage D v2 + assembly), 32b, plain and structured.
# Resumable: resubmit the same script after a timeout. 32B bf16 (~65 GB) needs an 80 GB A100, hence the constraint.
python -m parta.run --manifest data/manifest_v2.json --split dev --exp e2 --model 32b --methods plain structured --d-probe v2
RK=results/original_rocktnet_v2; [ -d $RK ] || RK=results/original_rocktnet
python -m parta.evaluate_v2 --run results/v2_dev_e2_32b --rocktnet $RK --tag draftgold_$SLURM_JOB_ID
echo "DONE $(date -Is)"
