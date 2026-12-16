#!/bin/bash
#SBATCH --job-name=parta-recheck-eval-v3d
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Re-check the saved responses of e4r 32B and e5 7B/32B with Stage N probe v3d (no model), then score the
# re-checked runs against draft gold_v3 (dev). New folders only; existing runs are read only.
set -e
python -m pytest -q tests -p no:cacheprovider
for pair in "v2_dev_e4r_32b e4rd" "v2_dev_e5_7b e5d" "v2_dev_e5_32b e5d"; do
  set -- $pair; src=results/$1; exp=$2; model=${1##*_}
  if [ ! -d "$src" ]; then echo "missing $src"; continue; fi
  if [ ! -d "results/v2_dev_${exp}_${model}" ]; then python -m parta.recheck --src $src --exp $exp --n-probe v3d; fi
  python -m parta.evaluate_v2 --run results/v2_dev_${exp}_${model} --manifest data/manifest_v3.json --gold data/gold_v3 \
    --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
done
echo "DONE $(date -Is)"
