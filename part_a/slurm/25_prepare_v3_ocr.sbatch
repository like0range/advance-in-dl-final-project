#!/bin/bash
#SBATCH --job-name=parta-prep-v3-ocr
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Evidence v3 = evidence v2 + EasyOCR rows of table images (CPU), for every v3 corpus paper -> data/prepared_v3/.
python -m parta.prepare_v3 --manifest data/manifest_v3.json
echo "DONE $(date -Is)"
