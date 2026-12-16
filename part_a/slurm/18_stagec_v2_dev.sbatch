#!/bin/bash
#SBATCH --job-name=parta-stagec-v2-dev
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
# Stage C v2 (deterministic normalisation, no model) re-applied to saved dev outputs of e2/e3 -> <run>_c2/,
# then scored with the same evaluator. Source runs are read only; destinations must not exist.
set -e
python -m pytest -q tests
for src in results/v2_dev_e3_7b results/v2_dev_e3_32b results/v2_dev_e2_32b; do
  python -m parta.reassemble --src $src --stage-c v2
  python -m parta.evaluate_v2 --run ${src}_c2 --rocktnet results/original_rocktnet_v2 --tag draftgold_$SLURM_JOB_ID
done
echo "DONE $(date -Is)"
