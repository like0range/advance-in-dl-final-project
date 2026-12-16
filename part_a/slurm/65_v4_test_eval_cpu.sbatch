#!/bin/bash
#SBATCH --job-name=parta-v4-test-eval
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# HELD-OUT scoring against gold v4 (protocol v4 checked): v3 outputs (plain + structured, "until presentation"),
# v4 outputs (structured + Stage T, "after presentation"), RoCktNet baseline.
python -m parta.freeze_v4 check
for r in v2_test_f1_7b v2_test_f1_32b v4_test_t1_7b v4_test_t1_32b; do
  python -m parta.evaluate_v4 --run results/$r --tag heldout_v4_$SLURM_JOB_ID --rocktnet results/original_rocktnet_v2 || echo "eval failed: $r"
done
echo "DONE $(date -Is)"
