#!/bin/bash
#SBATCH --job-name=parta-test-pagewise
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
# HELD-OUT. Submit only after freeze_protocol(...) AND freeze_pagewise.py --reviewer ... --probe ... --exp ...
[ -f protocol_frozen.json ] && [ -f protocol_pagewise_frozen.json ] || { echo "freeze file missing: not running"; exit 1; }
PROBE=$(python -c "import json;print(json.load(open('protocol_pagewise_frozen.json'))['probe_module'])")
EXP=$(python -c "import json;print(json.load(open('protocol_pagewise_frozen.json'))['experiment'])")
echo "frozen probe=$PROBE exp=$EXP"
python run_pagewise_split.py --split test --exp "$EXP" --probe "$PROBE"
echo "DONE $(date -Is)"
