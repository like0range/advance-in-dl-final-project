#!/bin/bash
#SBATCH --job-name=parta-test-eval
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# HELD-OUT scoring of the full-paper run. Submit with --dependency=afterok:<job of 10_fullpaper_test>.
[ -f protocol_frozen.json ] || { echo "protocol_frozen.json missing"; exit 1; }
for f in results/summary_test.csv results/per_paper_metrics_test.csv results/matching_audit_test.csv; do
  [ -e "$f" ] && { echo "$f already exists; not overwriting"; exit 1; }
done
python part_a.py evaluate --split test
python part_a.py figures --split test
echo "DONE $(date -Is)"
