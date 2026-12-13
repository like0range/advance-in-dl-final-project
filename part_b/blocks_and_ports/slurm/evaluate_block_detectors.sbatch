#!/bin/bash
#SBATCH --partition=rtx-batch
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --job-name=circuit-test
#SBATCH --output=circuit-test-%j.out

set -euo pipefail

project="${PROJECT_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"
cd "$project"

module load miniforge3
eval "$(conda shell.bash hook)"
conda activate "$project/.yolov6-cu128"
export OMP_NUM_THREADS=1

data="$project/circuit_detector_data"
run="$project/test_comparison.${SLURM_JOB_ID}"
yolo_weights="${YOLOV6_WEIGHTS:-$project/yolov6_real_only.oxFLen/runs/real_only/weights/best_ckpt.pt}"
frcnn_weights="${FASTER_RCNN_WEIGHTS:-$project/faster_rcnn_real_only.1944013/best.pt}"
cv_settings="$project/configs/opencv_validation_01.json"

test -s "$yolo_weights"
test -s "$frcnn_weights"
test -s "$cv_settings"

mkdir "$run"
mkdir -p "$run/yolo_input/images/test" "$run/yolo_input/labels/test"
cp "$data/images/test/"*.png "$run/yolo_input/images/test/"
cp "$data/labels/test/"*.txt "$run/yolo_input/labels/test/"

cat > "$run/yolo_input/dataset.yaml" <<YAML
test: "$run/yolo_input/images/test"
nc: 1
names: ['block']
YAML

python - "$data" "$run" <<'PY'
import json
from pathlib import Path
import sys

data, run = map(Path, sys.argv[1:])
annotation = json.loads((data / "annotations/instances_test.json").read_text())
expected = {Path(img["file_name"]).stem for img in annotation["images"]}
images = {p.stem for p in (run / "yolo_input/images/test").glob("*.png")}
labels = {p.stem for p in (run / "yolo_input/labels/test").glob("*.txt")}
assert len(expected) == 5 and len(annotation["annotations"]) == 37
assert images == expected == labels, "Test images, labels, and COCO records differ"
ids = {image["id"]: Path(image["file_name"]).stem for image in annotation["images"]}
for image in annotation["images"]:
    image["id"] = ids[image["id"]]
    image["file_name"] = Path(image["file_name"]).name
for item in annotation["annotations"]:
    item["image_id"] = ids[item["image_id"]]
    item["category_id"] = 0
annotation["info"] = annotation.get("info") or {}
annotation["categories"] = [{"id": 0, "name": "block"}]
folder = run / "yolo_input/annotations"
folder.mkdir()
(folder / "instances_test.json").write_text(json.dumps(annotation))
PY

(
    cd "$project/YOLOv6"
    TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 python -u tools/eval.py \
        --data "$run/yolo_input/dataset.yaml" \
        --weights "$yolo_weights" \
        --task test --device 0 --batch-size 5 --img-size 640 \
        --conf-thres 0.001 --save_dir "$run" --name yolov6_raw
)

python -u train_eval_faster_rcnn.py eval \
    --data "$data" --split test --checkpoint "$frcnn_weights" \
    --output "$run/faster_rcnn" --workers 2

python -u detect_blocks_opencv.py \
    --data "$data" --split test --settings "$cv_settings" \
    --output "$run/opencv"

python - "$data" "$run" <<'PY'
import csv
import json
from pathlib import Path
import sys

from train_eval_faster_rcnn import score_predictions

data, run = map(Path, sys.argv[1:])
annotation_file = data / "annotations/instances_test.json"
annotation = json.loads(annotation_file.read_text())
image_ids = {
    Path(image["file_name"]).stem: image["id"]
    for image in annotation["images"]
}

# YOLOv6 identifies custom images by filename stem.
raw_file = run / "yolov6_raw/predictions.json"
raw = json.loads(raw_file.read_text()) if raw_file.exists() else []
yolo_predictions = [
    {**item, "image_id": image_ids[str(item["image_id"])], "category_id": 1}
    for item in raw
]
yolo_dir = run / "yolov6"
yolo_dir.mkdir()
(yolo_dir / "predictions.json").write_text(
    json.dumps(yolo_predictions, indent=2) + "\n"
)

rows = []
for name in ("yolov6", "faster_rcnn", "opencv"):
    predictions = json.loads((run / name / "predictions.json").read_text())
    metrics = score_predictions(annotation_file, predictions)
    rows.append({"method": name, "detections": len(predictions), **metrics})

with (run / "test_comparison.csv").open("w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

print((run / "test_comparison.csv").read_text())
print(f"Saved test results to {run}")
PY
