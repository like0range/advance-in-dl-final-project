#!/bin/bash
#SBATCH --job-name=parta-eval-test-f1
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# HELD-OUT scoring of run f1 (frozen protocol v3; gold = assistant-verified, human spot-check pending).
python -m parta.freeze_v3 check
for run in v2_test_f1_7b v2_test_f1_32b; do
  if [ -d results/$run ]; then
    python -m parta.evaluate_v2 --run results/$run --manifest data/manifest_v3.json --gold data/gold_v3 \
      --rocktnet results/original_rocktnet_v2 --tag heldout_v3_$SLURM_JOB_ID || echo "eval failed: $run"
  else echo "missing $run"; fi
done
echo "DONE $(date -Is)"
