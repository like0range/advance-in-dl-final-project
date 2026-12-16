#!/bin/bash
#SBATCH --job-name=parta-dev-v2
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
# Probe v2 (prompt/format changes) on the two dev papers only.
python run_pagewise_split.py --split dev --exp v2 --probe part_a_grounded_probe_v2
python score_pagewise_dev.py --run-dir results/pagewise_dev_v2 --label v2
echo "DONE $(date -Is)"
