#!/bin/bash
#SBATCH --job-name=parta-easyocr-dl
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# One-time download of the EasyOCR English detection/recognition weights (network I/O only) into the project cache,
# used by parta.prepare_v3 for table-image OCR. Offline flags are lifted for this job only.
unset HF_HUB_OFFLINE TRANSFORMERS_OFFLINE
python - <<"PY"
import easyocr, os
d = "/projects/eecs/ack_ml/rocktnet_cache_vikram/easyocr"
os.makedirs(d, exist_ok=True)
easyocr.Reader(["en"], gpu=False, model_storage_directory=d, download_enabled=True)
print(sorted(os.listdir(d)))
PY
echo "DONE $(date -Is)"
