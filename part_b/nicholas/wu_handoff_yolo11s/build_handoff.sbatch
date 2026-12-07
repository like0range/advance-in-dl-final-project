#!/bin/bash
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --job-name=wu-handoff
#SBATCH --output=wu-handoff-%j.out

set -euo pipefail
cd "${PROJECT_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"
export PYTHONPATH="$PWD" OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1
.yolov6-cu128/bin/python -u wu_handoff_yolo11s/build_handoff.py \
    --output graph_handoff_with_yolo11s.zip
