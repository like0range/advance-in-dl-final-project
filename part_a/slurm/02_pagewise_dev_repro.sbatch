#!/bin/bash
#SBATCH --job-name=parta-dev-repro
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
# v1 probe, new conda env + new runner, fresh folder: checks reproducibility of pagewise_development_v1.
python run_pagewise_split.py --split dev --exp condaenv_check --probe part_a_grounded_probe
python score_pagewise_dev.py --run-dir results/pagewise_dev_condaenv_check --label condaenv_check
echo "DONE $(date -Is)"
