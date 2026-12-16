#!/bin/bash
#SBATCH --job-name=parta-recheck-e4d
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
# e4d = the saved model responses of e4 7B (dev) re-checked with Stage N probe v3d (typography-tolerant quote
# anchoring). No model is loaded (parta.recheck). Then scored against draft gold_v3 like e4.
set -e
python -m pytest -q tests -p no:cacheprovider
python -m parta.recheck --src results/v2_dev_e4_7b --exp e4d --n-probe v3d
python -m parta.evaluate_v2 --run results/v2_dev_e4d_7b --manifest data/manifest_v3.json --gold data/gold_v3 \
  --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
echo "DONE $(date -Is)"
