#!/bin/bash
#SBATCH --job-name=parta-v4h-t1H
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --constraint=a100@80g
#SBATCH --exclude=d1028
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/parta_v4h/slurm/common_v4h.sh"
# Protocol v4-H: Stage T repeated with bf16 weights (transformers) on the frozen v4 inputs; dev first, then held-out once.
python -m parta.freeze_v4h check
python -m parta.run_v4h --split dev --exp t1H --model 7b --base results/v2_dev_e4d_7b --ocr-dir data/table_ocr_v4b
python -m parta.run_v4h --split test --exp t1H --model 7b --base results/v2_test_f1_7b --ocr-dir data/table_ocr_v4b
SCR=/scratch/$USER/rocktnet_hf_cache
test -d "$SCR/hub/models--Qwen--Qwen2.5-VL-32B-Instruct/snapshots" || { echo "no scratch copy of 32B weights"; exit 1; }
export HF_HOME=$SCR
python -m parta.run_v4h --split dev --exp t1H --model 32b --base results/v2_dev_e4d_32b --ocr-dir data/table_ocr_v4b
python -m parta.run_v4h --split test --exp t1H --model 32b --base results/v2_test_f1_32b --ocr-dir data/table_ocr_v4b
echo "DONE $(date -Is)"
