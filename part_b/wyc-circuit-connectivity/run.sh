#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
base="$PWD"
py="${PYTHON:-/home/wyc/miniforge3/envs/yolo11/bin/python}"
rt="${ROCKTNET_RUNTIME:-$base/runtime}"
export PYTHONPATH="$rt/deps" PATH="$rt/deps/bin:$PATH" EASYOCR_MODULE_PATH="$rt/ocr" OMP_NUM_THREADS=4
export TORCH_EXTENSIONS_DIR="${TMPDIR:-/tmp}/rocktnet-final-torch" MPLCONFIGDIR="${TMPDIR:-/tmp}/rocktnet-final-mpl"
mode=${1:-all}
case "$mode" in all|predict|evaluate) ;; *) exit 2;; esac
if [ "$mode" != evaluate ]; then
 "$py" run_connectivity.py --project "$base/inputs" --repo "$rt/repo" --hawp "$rt/hawp" --checkpoint "$rt/hawp.pth"
 "$py" auto_direction.py --project "$base/inputs"
fi
if [ "$mode" != predict ]; then "$py" evaluate.py --project "${REFERENCE_PROJECT:-$(dirname "$base")}"; fi
