#!/bin/bash
#SBATCH --job-name=parta-recheck-v3e-7b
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
# e4e / e5e = saved responses of e4 7B (evidence v2) / e5 7B (evidence v3b) re-checked with probe v3e
# (v3d + salvaging parser), no model; scored against draft gold_v3 (dev).
set -e
python -m pytest -q tests -p no:cacheprovider
for pair in "v2_dev_e4_7b e4e" "v2_dev_e5_7b e5e"; do
  set -- $pair
  python -m parta.recheck --src results/$1 --exp $2 --n-probe v3e
  python -m parta.evaluate_v2 --run results/v2_dev_$2_7b --manifest data/manifest_v3.json --gold data/gold_v3 \
    --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
done
echo "DONE $(date -Is)"
