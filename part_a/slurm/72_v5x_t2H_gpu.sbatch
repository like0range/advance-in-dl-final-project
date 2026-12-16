#!/bin/bash
#SBATCH --job-name=parta-v5x-t2H
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --constraint=a100@80g
#SBATCH --exclude=d1028
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/parta_v4h/slurm/common_v4h.sh"
# POST-HOC (after the frozen held-out run): bf16 Stage T with table OCR v5 (split-header + crop-width fixes).
# Dev is not re-run: table_ocr_v5 changes no dev table. Reported separately from the frozen result.
python -m parta.run_v5x --split test --exp t2H --model 7b --base results/v2_test_f1_7b --ocr-dir data/table_ocr_v5
SCR=/scratch/$USER/rocktnet_hf_cache
test -d "$SCR/hub/models--Qwen--Qwen2.5-VL-32B-Instruct/snapshots" || { echo "no scratch copy of 32B weights"; exit 1; }
export HF_HOME=$SCR
python -m parta.run_v5x --split test --exp t2H --model 32b --base results/v2_test_f1_32b --ocr-dir data/table_ocr_v5
echo "DONE $(date -Is)"
