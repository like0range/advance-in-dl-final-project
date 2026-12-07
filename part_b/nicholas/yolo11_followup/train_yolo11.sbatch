#!/bin/bash
#SBATCH --partition=rtx-batch
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --job-name=yolo11s-blocks
#SBATCH --output=yolo11s-%j.out

set -euo pipefail
project="${PROJECT_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"
run="$project/yolo11s_real_only.$SLURM_JOB_ID"
mkdir "$run"
cd "$run"

export YOLO_CONFIG_DIR="$run/ultralytics_config" WANDB_MODE=disabled
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1

"$project/.yolo11-cu128/bin/python" -u \
    "$project/yolo11_followup/run_yolo11.py" \
    --project "$project" --run "$run"
