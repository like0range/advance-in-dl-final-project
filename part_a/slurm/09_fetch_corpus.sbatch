#!/bin/bash
#SBATCH --job-name=parta-fetch-corpus
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
set -euo pipefail
cd "$HOME/Final_Project_DL/RoCktNet_PartA_Starter"
export PYTHONNOUSERSITE=1
# Network download only (arXiv), no GPU. Writes data/papers_v2/ and data/manifest_v2.json.
/projects/eecs/ack_ml/envs/rocktnet-parta/bin/python -m parta.fetch_corpus
echo "DONE $(date -Is)"
