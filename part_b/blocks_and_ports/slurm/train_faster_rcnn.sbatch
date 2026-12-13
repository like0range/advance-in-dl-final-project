#!/bin/bash
#SBATCH --partition=rtx-batch
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --job-name=frcnn-real
#SBATCH --output=frcnn-%j.out

set -e

project="${PROJECT_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"
cd "$project"

module load miniforge3
eval "$(conda shell.bash hook)"
conda activate "$project/.yolov6-cu128"
export TORCH_HOME="$project/.torch-cache"

python -u train_eval_faster_rcnn.py train \
    --data "$project/circuit_detector_data" \
    --output "$project/faster_rcnn_real_only.${SLURM_JOB_ID}" \
    --epochs 40 --batch-size 2 --workers 2 --lr 0.0001 --seed 42
