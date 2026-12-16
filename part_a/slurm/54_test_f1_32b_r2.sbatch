#!/bin/bash
#SBATCH --job-name=parta-test-f1-32b-r2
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
# HELD-OUT run f1 (32b), restart of 12458636 (cancelled: GPU idle while loading weights from /projects at ~255 s/shard).
# Loads the weights from the /scratch copy made by 52_stage_weights_scratch_cpu (submit with afterok on it); fails fast
# instead of falling back to the slow /projects cache. Same arguments as 51_test_f1_32b.
SCR=/scratch/$USER/rocktnet_hf_cache
test -d "$SCR/hub/models--Qwen--Qwen2.5-VL-32B-Instruct/snapshots" || { echo "no scratch copy of 32B weights"; exit 1; }
export HF_HOME=$SCR
python -m pytest -q tests
python -m parta.run_heldout --manifest data/manifest_v3.json --split test --exp f1 --model 32b --methods plain structured --d-probe v3 --stage-c v2 --evidence v2 --n-probe v3d
echo "DONE $(date -Is)"
