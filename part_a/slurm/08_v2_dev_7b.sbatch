#!/bin/bash
#SBATCH --job-name=parta-v2-dev-7b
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
# Part A v2 end-to-end on the dev papers (Stage N + D + C), 7B, plain and structured. Resumable.
python -m parta.run --split dev --exp e1 --model 7b --methods plain structured
python -m pytest -q -p no:cacheprovider tests/test_parta_v2.py
echo "DONE $(date -Is)"
