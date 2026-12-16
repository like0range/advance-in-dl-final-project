#!/bin/bash
#SBATCH --job-name=parta-rescore-dev-kwb
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Rescore all v2 dev runs with the boundary-aware keyword rule (evaluator change, IMPROVEMENT_LOG 2026-12-03).
# New output folders only (tag kwb_<jobid>); earlier evaluations are kept.
set -e
python -m pytest -q tests
for run in results/v2_dev_e1_7b results/v2_dev_e2_7b results/v2_dev_e2_32b results/v2_dev_e3_7b results/v2_dev_e3_32b \
           results/v2_dev_e3_7b_c2 results/v2_dev_e3_32b_c2; do
  python -m parta.evaluate_v2 --run $run --rocktnet results/original_rocktnet_v2 --tag draftgold_kwb_$SLURM_JOB_ID
done
echo "DONE $(date -Is)"
