#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
source setup_env.sh
mkdir -p runs/logs
base="$PIPELINE"
if [[ ! -f "$base/Circuit_Development_Dataset.zip" ]]; then
  unzip -n data/RoCktNet_Validation_Results.zip Circuit_Development_Dataset.zip -d "$base"
fi
if [[ ! -d "$base/circuit_detector_data" ]]; then
  (cd "$base" && "$DL_PYTHON" export_circuit_yolo_coco.py Circuit_Development_Dataset.zip configs/circuit_dataset_split.json circuit_detector_data)
fi
"$DL_PYTHON" -m unittest discover -s "$base/tests" -v
"$DL_PYTHON" experiments/exp08/test_graphs.py
out=$(mktemp -d "$PWD/runs/replay-XXXXXXXX")
echo "$out"
"$DL_PYTHON" experiments/exp08/evaluate.py "$out"
