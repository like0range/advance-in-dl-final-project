#!/bin/bash
#SBATCH --job-name=parta-tests
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# CPU unit tests only (no model, no data written).
python -m pytest -q tests -p no:cacheprovider
