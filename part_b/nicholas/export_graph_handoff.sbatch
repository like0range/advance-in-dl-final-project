#!/bin/bash
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:45:00
#SBATCH --job-name=graph-handoff
#SBATCH --output=graph-handoff-%j.out

set -euo pipefail

cd "${PROJECT_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1

.yolov6-cu128/bin/python -u export_graph_handoff.py \
    --output "graph_handoff_${SLURM_JOB_ID}"
