#!/bin/bash
set -eo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
base="$project/.yolov6-cu128/bin/python"
venv="$project/.yolo11-cu128"

if [ ! -x "$venv/bin/python" ]; then
    "$base" -m venv --system-site-packages "$venv"
fi

"$venv/bin/python" -m pip install --quiet \
    'ultralytics==8.3.203' 'torch==2.7.1+cu128' 'torchvision==0.22.1+cu128'
YOLO_CONFIG_DIR="$project/.yolo11-cu128/ultralytics_config" \
    "$venv/bin/python" -c 'import pycocotools.coco, torch, torchvision, ultralytics'
