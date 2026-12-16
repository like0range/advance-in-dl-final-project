#!/bin/bash
#SBATCH --job-name=parta-eval-v3-dev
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
# Score the v3-corpus dev runs (e4: v2 evidence + probe v3b; e5: v3 evidence with table OCR + probe v3c)
# against the DRAFT gold_v3 (dev papers only). New output folders only (tag draftgold_v3_<jobid>).
set -e
python -m pytest -q tests
for run in results/v2_dev_e4_7b results/v2_dev_e4r_32b results/v2_dev_e5_7b results/v2_dev_e5_32b; do
  if [ -d "$run" ]; then
    python -m parta.evaluate_v2 --run $run --manifest data/manifest_v3.json --gold data/gold_v3 \
      --rocktnet results/original_rocktnet_v2 --tag draftgold_v3_$SLURM_JOB_ID
  else echo "missing $run"; fi
done
echo "DONE $(date -Is)"
