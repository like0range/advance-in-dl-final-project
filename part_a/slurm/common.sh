# Sourced by every job after the #SBATCH header. Sets up the conda env and offline HF cache.
set -euo pipefail
PROJECT=$HOME/Final_Project_DL/RoCktNet_PartA_Starter
ENV_PREFIX=/projects/eecs/ack_ml/envs/rocktnet-parta
module load miniconda3/25.9.1
eval "$(conda shell.bash hook)"
conda activate "$ENV_PREFIX"
export HF_HOME=/projects/eecs/ack_ml/rocktnet_cache_vikram
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_XET=1
export TOKENIZERS_PARALLELISM=false PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONNOUSERSITE=1
cd "$PROJECT"
echo "job=$SLURM_JOB_ID node=$(hostname) start=$(date -Is)"
echo "python=$(which python)"
nvidia-smi || true
