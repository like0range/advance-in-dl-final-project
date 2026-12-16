#!/bin/bash
#SBATCH --job-name=parta-stage-weights
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=04:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
# Copy the Qwen weights from the /projects HF cache to /scratch (VAST) in a CPU job, so GPU jobs do not sit idle
# while loading: held-out 32B job 12458636 loaded at ~255 s/shard from /projects with the GPU at 0 % (idle-usage
# warning). The /projects cache is only read, never changed. The copy keeps the HF cache layout (symlinks preserved).
set -euo pipefail
SRC=/projects/eecs/ack_ml/rocktnet_cache_vikram/hub
DST=/scratch/$USER/rocktnet_hf_cache/hub
mkdir -p "$DST"
for m in models--Qwen--Qwen2.5-VL-7B-Instruct models--Qwen--Qwen2.5-VL-32B-Instruct; do
  echo "copy $m $(date -Is)"
  rsync -a "$SRC/$m" "$DST/"
  echo "done $m $(date -Is)"
done
# verify: same file list and byte sizes as the source
for m in models--Qwen--Qwen2.5-VL-7B-Instruct models--Qwen--Qwen2.5-VL-32B-Instruct; do
  diff <(cd "$SRC/$m" && find -L . -type f -printf '%P %s\n' | sort) \
       <(cd "$DST/$m" && find -L . -type f -printf '%P %s\n' | sort) && echo "VERIFIED $m"
done
du -sh "$DST"/*
echo "DONE $(date -Is)"
