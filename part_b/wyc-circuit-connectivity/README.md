# WYC · Circuit connectivity and signal direction

This module takes schematic images, predicted component boxes, and port coordinates from the upstream handoff. It detects wire segments with HAWPv3 and residual foreground recovery, groups connected segments into nets, attaches ports within 10 pixels, and infers directed block edges from arrows, labels, and symbol orientation. Missing or conflicting direction evidence is recorded as unknown.

## Code

- `run_connectivity.py` extracts wires, classifies crossings, builds nets, and attaches ports.
- `auto_direction.py` assigns port roles and produces directed edges.
- `evaluate.py` scores saved predictions against reference annotations.
- `lib/` contains the development modules that supply shared geometry and routing functions.
- `test_auto_direction.py` checks direction cues on synthetic inputs.

## Running locally

Use a compatible Python environment with PyTorch, OpenCV, EasyOCR, NumPy, SciPy, and PyYAML. Set `PYTHON` to its interpreter and `ROCKTNET_RUNTIME` to the local runtime containing `deps/`, `repo/` (RoCktNet), `hawp/`, `hawp.pth`, and `ocr/` (EasyOCR models).

Place the test scope at `inputs/test_scope.json` (key `included_image_ids`), images at `inputs/graph_handoff_1945861 2/images/<id>.png`, and handoff predictions at `inputs/graph_handoff_1945861 2/predictions_filtered/yolov6/<id>.json`. Run `bash run.sh predict` to write predictions under `results/`.

For scoring, set `REFERENCE_PROJECT` to the directory containing `ground_truth/`, `test_scope.json`, and the manual and predicted handoffs under `graph_handoff_1945861 2/`. Run `bash run.sh evaluate` after prediction. Input data, references and runtime resources must be supplied separately.
