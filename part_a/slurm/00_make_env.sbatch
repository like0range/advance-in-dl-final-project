#!/bin/bash
#SBATCH --job-name=parta-env
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
set -euo pipefail
PROJECT=$HOME/Final_Project_DL/RoCktNet_PartA_Starter
ENV_PREFIX=/projects/eecs/ack_ml/envs/rocktnet-parta
export PIP_CACHE_DIR=/projects/eecs/ack_ml/envs/.cache/pip
export CONDA_PKGS_DIRS=/projects/eecs/ack_ml/envs/.cache/conda_pkgs
export PYTHONNOUSERSITE=1
module load miniconda3/25.9.1
eval "$(conda shell.bash hook)"
if [ -e "$ENV_PREFIX" ]; then echo "Refusing: $ENV_PREFIX already exists"; exit 1; fi
mkdir -p "$PIP_CACHE_DIR" "$CONDA_PKGS_DIRS"
# conda-forge only: the Anaconda defaults channels require a ToS acceptance we do not make on the user's behalf.
conda create -y -p "$ENV_PREFIX" --override-channels -c conda-forge python=3.11
conda activate "$ENV_PREFIX"
python -m pip install --upgrade pip
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r "$PROJECT/requirements.txt"
python -m pip check
python -c "import torch, transformers, docling; print('torch', torch.__version__, 'cuda build', torch.version.cuda, 'transformers', transformers.__version__)"
echo "ENV READY $(date -Is)"
