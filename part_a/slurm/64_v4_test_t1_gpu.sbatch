#!/bin/bash
#SBATCH --job-name=parta-v4-test-t1
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --constraint=a100@80g
#SBATCH --exclude=d1028
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# HELD-OUT, run once: Stage T on the frozen v3 held-out outputs (run_v4 checks protocol v4 first).
python -m parta.run_v4 --split test --exp t1 --model 7b --base results/v2_test_f1_7b
SCR=/scratch/$USER/rocktnet_hf_cache
test -d "$SCR/hub/models--Qwen--Qwen2.5-VL-32B-Instruct/snapshots" || { echo "no scratch copy of 32B weights"; exit 1; }
export HF_HOME=$SCR
python -m parta.run_v4 --split test --exp t1 --model 32b --base results/v2_test_f1_32b
echo "DONE $(date -Is)"
