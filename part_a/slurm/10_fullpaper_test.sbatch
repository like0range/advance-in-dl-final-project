#!/bin/bash
#SBATCH --job-name=parta-test-full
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
# HELD-OUT. Submit only after the gold review and part_a.freeze_protocol(...).
[ -f protocol_frozen.json ] || { echo "protocol_frozen.json missing: not running held-out inference"; exit 1; }
python part_a.py infer --split test
echo "DONE $(date -Is)"
