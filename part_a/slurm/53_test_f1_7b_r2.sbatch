#!/bin/bash
#SBATCH --job-name=parta-test-f1-7b-r2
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
# HELD-OUT run f1 (7b), restart of 12458635 (crashed in the brief formatter, see parta/run_heldout.py).
# Same arguments as 50_test_f1_7b; resumes from the saved raw responses. Frozen protocol checked by run.py.
python -m pytest -q tests
python -m parta.run_heldout --manifest data/manifest_v3.json --split test --exp f1 --model 7b --methods plain structured --d-probe v3 --stage-c v2 --evidence v2 --n-probe v3d
echo "DONE $(date -Is)"
