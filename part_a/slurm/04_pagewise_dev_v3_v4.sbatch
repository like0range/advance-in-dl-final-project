#!/bin/bash
#SBATCH --job-name=parta-dev-v3v4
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
# CPU-only work (no generation): v3 post-checks and v4 merge on saved dev responses.
# Attribution: v3 checks on v1 raw responses (prompt unchanged) vs on v2 raw responses (new prompt).
python run_pagewise_split.py --split dev --exp v1raw_v3checks --probe part_a_grounded_probe_v3 --reprocess-from results/pagewise_development_v1
python score_pagewise_dev.py --run-dir results/pagewise_dev_v1raw_v3checks --label v1raw_v3checks
python run_pagewise_split.py --split dev --exp v3 --probe part_a_grounded_probe_v3 --reprocess-from results/pagewise_dev_v2
python score_pagewise_dev.py --run-dir results/pagewise_dev_v3 --label v3
python merge_pagewise_candidates.py --src results/pagewise_dev_v3 --dst results/pagewise_dev_v4
python score_pagewise_dev.py --run-dir results/pagewise_dev_v4 --label v4
echo "DONE $(date -Is)"
