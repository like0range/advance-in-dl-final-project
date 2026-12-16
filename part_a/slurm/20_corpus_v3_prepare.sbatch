#!/bin/bash
#SBATCH --job-name=parta-corpus-v3-prep
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# v3 corpus: build data/manifest_v3.json (copies 23 IEEE PDFs into data/papers_v3/, never overwrites), then
# Docling evidence v2 for every v3 paper; already-prepared arXiv papers are kept. 16 pages per paper
# (IEEE papers run 9-17 pages; arXiv papers in v3 are all <= 12 pages, so their packs are unaffected).
test -e data/manifest_v3.json || python -m parta.build_manifest_v3
python -m parta.prepare_v2 --manifest data/manifest_v3.json --max-pages 16
echo "DONE $(date -Is)"
