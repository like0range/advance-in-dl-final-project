#!/bin/bash
#SBATCH --job-name=parta-v4-dev-eval
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --partition=short
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# v4 step 3 (DEV): sanity runs without Stage T (must reproduce the base runs), then score all against gold v4.
python -m parta.run_v4 --split dev --exp t0 --model 7b --base results/v2_dev_e4d_7b --no-stage-t
python -m parta.run_v4 --split dev --exp t0 --model 32b --base results/v2_dev_e4d_32b --no-stage-t
for r in v2_dev_e4d_7b_c2 v4_dev_t0_7b v4_dev_t1_7b v2_dev_e4d_32b v4_dev_t0_32b v4_dev_t1_32b; do
  python -m parta.evaluate_v4 --run results/$r --tag devgold_v4_$SLURM_JOB_ID --rocktnet results/original_rocktnet_v2 || echo "eval failed: $r"
done
echo "DONE $(date -Is)"
