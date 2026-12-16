#!/bin/bash
#SBATCH --job-name=parta-smoke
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
# Preserve the JupyterLab-era environment report before part_a.py environment rewrites it.
ARCH=results/archive/env_jupyter_20261202
if [ ! -e "$ARCH/environment.json" ]; then
  mkdir -p "$ARCH"
  cp -p results/environment.json results/pip_freeze.txt "$ARCH/"
  sha256sum results/environment.json results/pip_freeze.txt "$ARCH"/* 
fi
python part_a.py environment
python - <<'PY'
import time, torch
import part_a as a
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
assert torch.cuda.is_available(), 'CUDA not available'
t = time.perf_counter()
proc = AutoProcessor.from_pretrained(a.MODEL_ID, revision=a.MODEL_REVISION, use_fast=False)
model = Qwen2_5_VLForConditionalGeneration.from_pretrained(a.MODEL_ID, revision=a.MODEL_REVISION,
    torch_dtype=torch.bfloat16, device_map='auto', attn_implementation='sdpa').eval()
print('model loaded offline in', round(time.perf_counter() - t, 1), 's on', torch.cuda.get_device_name(0), flush=True)
msgs = [{'role': 'user', 'content': [{'type': 'text', 'text': 'Reply with the single word OK.'}]}]
inp = proc(text=[proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)], return_tensors='pt').to(model.device)
with torch.inference_mode():
    out = model.generate(**inp, max_new_tokens=8, do_sample=False)
print('generation:', repr(proc.batch_decode(out[:, inp.input_ids.shape[1]:], skip_special_tokens=True)[0]))
print('peak GPU GiB', round(torch.cuda.max_memory_allocated() / 2**30, 2))
PY
echo "SMOKE DONE $(date -Is)"
