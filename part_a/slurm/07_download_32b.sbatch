#!/bin/bash
#SBATCH --job-name=parta-dl-32b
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
cd "$HOME/Final_Project_DL/RoCktNet_PartA_Starter"
export HF_HOME=/projects/eecs/ack_ml/rocktnet_cache_vikram HF_HUB_DISABLE_XET=1 PYTHONNOUSERSITE=1
P=/projects/eecs/ack_ml/envs/rocktnet-parta/bin/python
# Network download only (no GPU). Resumable: rerunning continues partial files.
$P - <<'PY'
import json, os
from pathlib import Path
from huggingface_hub import snapshot_download, HfApi
repo = 'Qwen/Qwen2.5-VL-32B-Instruct'
rev = HfApi().model_info(repo).sha
path = snapshot_download(repo, revision=rev, allow_patterns=['*.json', '*.safetensors', '*.txt', '*.model', '*.py', 'merges.txt', 'vocab.json'])
size = sum(f.stat().st_size for f in Path(path).rglob('*') if f.is_file())
print('downloaded', repo, rev, round(size / 2**30, 1), 'GiB at', path)
pinned = Path('parta/models_pinned.json')
data = json.loads(pinned.read_text()) if pinned.exists() else {}
if data.get('32b') not in (None, rev):
    raise SystemExit(f'models_pinned.json already pins a different 32b revision: {data["32b"]}')
data['32b'] = rev
pinned.write_text(json.dumps(data, indent=2))
PY
echo "DONE $(date -Is)"
