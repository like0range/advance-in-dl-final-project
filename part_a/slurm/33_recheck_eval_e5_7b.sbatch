#!/bin/bash
python -m parta.evaluate_v2 --run results/v2_dev_e5_7b --manifest data/manifest_v3.json --gold data/gold_v3 --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
#SBATCH --job-name=parta-recheck-e5d-7b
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
# e5d = the saved model responses of e5 7B (evidence v3b, probe v3c) (dev) re-checked with Stage N probe v3d (typography-tolerant quote
python -m parta.evaluate_v2 --run results/v2_dev_e5_7b --manifest data/manifest_v3.json --gold data/gold_v3 --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
# anchoring). No model is loaded (parta.recheck). Then scored against draft gold_v3 like e4.
set -e
python -m pytest -q tests -p no:cacheprovider
python -m parta.evaluate_v2 --run results/v2_dev_e5_7b --manifest data/manifest_v3.json --gold data/gold_v3 --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
python -m parta.recheck --src results/v2_dev_e5_7b --exp e5d --n-probe v3d
python -m parta.evaluate_v2 --run results/v2_dev_e5d_7b --manifest data/manifest_v3.json --gold data/gold_v3 \
  --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
echo "DONE $(date -Is)"
