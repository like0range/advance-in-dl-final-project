#!/bin/bash
#SBATCH --job-name=parta-report-heldout
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Held-out report material (tables, miss reasons, failure examples, per-paper chart) from the frozen-protocol eval.
python -m parta.freeze_v3 check
python -m parta.report_heldout --tag heldout_v3_12467684
echo "DONE $(date -Is)"
