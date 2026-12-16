#!/bin/bash
#SBATCH --job-name=parta-test-f1-7b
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
# HELD-OUT run f1 (7b) with the final pipeline chosen on dev (freeze_v3.FINAL_CONFIG): evidence v2, Stage N v3d,
# Stage D v3, Stage C v2. DO NOT SUBMIT before the user has reviewed data/gold_v3 and run "python -m parta.freeze_v3 freeze";
# run.py refuses the test split without that freeze. Resumable after a timeout.
python -m pytest -q tests
python -m parta.run --manifest data/manifest_v3.json --split test --exp f1 --model 7b --methods plain structured --d-probe v3 --stage-c v2 --evidence v2 --n-probe v3d
echo "DONE $(date -Is)"
