#!/bin/bash
#SBATCH --job-name=parta-eval-final-dev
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
# Final dev comparison with one code version and one tag: 7B and 32B, evidence v2 vs v3b (table OCR), probe v3d,
# Stage D v3, Stage C v2 (current names), against draft gold_v3. 7B runs reassembled earlier (_c2).
python -m pytest -q tests -p no:cacheprovider
for run in v2_dev_e4d_7b_c2 v2_dev_e5d_7b_c2 v2_dev_e4d_32b v2_dev_e5d_32b; do
  if [ -d results/$run ]; then
    python -m parta.evaluate_v2 --run results/$run --manifest data/manifest_v3.json --gold data/gold_v3 \
      --rocktnet results/original_rocktnet_v2 --tag final_draftgold_v3_$SLURM_JOB_ID || echo "eval failed: $run"
  else echo "missing $run"; fi
done
echo "DONE $(date -Is)"
