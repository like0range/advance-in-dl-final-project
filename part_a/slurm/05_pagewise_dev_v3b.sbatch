#!/bin/bash
#SBATCH --job-name=parta-dev-v3b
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
# Probe v3b (v1 prompt + v3 checks): fresh generation on the two dev papers only.
python run_pagewise_split.py --split dev --exp v3b --probe part_a_grounded_probe_v3b
python score_pagewise_dev.py --run-dir results/pagewise_dev_v3b --label v3b
echo "== raw responses vs pagewise_development_v1"
for d in results/pagewise_dev_v3b/*/*/pages/page_*; do
  rel=${d#results/pagewise_dev_v3b/}
  cmp -s "$d/raw_response.txt" "results/pagewise_development_v1/$rel/raw_response.txt" && echo "same $rel" || echo "DIFF $rel"
done
echo "== candidates vs pagewise_dev_v1raw_v3checks"
for f in results/pagewise_dev_v3b/*/*/numeric_candidates.json; do
  rel=${f#results/pagewise_dev_v3b/}
  cmp -s "$f" "results/pagewise_dev_v1raw_v3checks/$rel" && echo "same $rel" || echo "DIFF $rel"
done
echo "DONE $(date -Is)"
