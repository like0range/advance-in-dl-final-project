#!/bin/bash
#SBATCH --job-name=parta-reassemble-aliases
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
# Stage C re-run (parta.reassemble, no model) of e4d / e5d 7B with the extended name aliases (parta/names.py),
# so briefs and missing-information lists use them; scored against draft gold_v3 (dev). New folders *_c2 only.
set -e
python -m pytest -q tests -p no:cacheprovider
for run in v2_dev_e4d_7b v2_dev_e5d_7b; do
  python -m parta.reassemble --src results/$run --stage-c v2
  python -m parta.evaluate_v2 --run results/${run}_c2 --manifest data/manifest_v3.json --gold data/gold_v3 \
    --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
done
echo "DONE $(date -Is)"
