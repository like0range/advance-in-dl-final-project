#!/bin/bash
#SBATCH --partition=rtx-batch
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH --job-name=y6-port-val
#SBATCH --output=y6-port-val-%j.out

set -euo pipefail
cd "${PROJECT_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"

project="$PWD"
python="$project/.yolov6-cu128/bin/python"
weights="${YOLOV6_WEIGHTS:-$project/yolov6_real_only.oxFLen/runs/real_only/weights/best_ckpt.pt}"
sweep_run="$(mktemp -d "$project/yolov6_port_validation.${SLURM_JOB_ID}.XXXXXX")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1

"$python" - "$sweep_run" <<'PY'
import json
from pathlib import Path
import sys

run = Path(sys.argv[1])
data = Path("circuit_detector_data").resolve()
validation = json.loads((data / "annotations/instances_val.json").read_text())
if (len(validation["images"]), len(validation["annotations"])) != (5, 33):
    raise ValueError("Expected 5 validation images and 33 block annotations.")

stage = run / "input"
images = stage / "images/test"
labels = stage / "labels/test"
annotations = stage / "annotations"
for folder in (images, labels, annotations):
    folder.mkdir(parents=True)

ids = {}
for entry in validation["images"]:
    name = Path(entry["file_name"]).name
    stem = Path(name).stem
    if stem in ids:
        raise ValueError(f"Duplicate validation filename stem: {stem}")
    ids[stem] = entry["id"]
    (images / name).symlink_to((data / "images/val" / name).resolve(strict=True))
    (labels / f"{stem}.txt").symlink_to(
        (data / "labels/val" / f"{stem}.txt").resolve(strict=True)
    )
    entry["id"] = stem
    entry["file_name"] = name

stems = {image_id: stem for stem, image_id in ids.items()}
for entry in validation["annotations"]:
    entry["image_id"] = stems[entry["image_id"]]
    entry["category_id"] = 0
validation["categories"] = [{"id": 0, "name": "block"}]
validation.setdefault("info", {})

(annotations / "instances_test.json").write_text(json.dumps(validation))
(run / "image_ids.json").write_text(json.dumps(ids))
(run / "dataset.yaml").write_text(
    f"test: {json.dumps(str(images))}\nnc: 1\nnames: ['block']\n"
)
PY

(
  cd "$project/YOLOv6"
  TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 "$python" tools/eval.py \
    --data "$sweep_run/dataset.yaml" --weights "$weights" \
    --task test --img-size 640 --batch-size 1 --device 0 \
    --conf-thres 0.001 --save_dir "$sweep_run" --name yolov6_raw
)

"$python" - "$sweep_run" <<'PY'
import json
from pathlib import Path
import sys

run = Path(sys.argv[1])
ids = json.loads((run / "image_ids.json").read_text())
raw = json.loads((run / "yolov6_raw/predictions.json").read_text())
if not raw:
    raise ValueError("YOLOv6 saved no validation detections.")
predictions = [
    {**row, "image_id": ids[str(row["image_id"])], "category_id": 1}
    for row in raw
]
output = run / "validation_predictions.json"
output.write_text(json.dumps(predictions, indent=2) + "\n")
print(f"Saved {len(predictions)} validation detections to {output}")
PY

"$python" -u sweep_detector_port_confidence.py \
  yolov6 "$sweep_run/validation_predictions.json"
