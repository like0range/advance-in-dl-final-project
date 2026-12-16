# EECE7268 Part B · Functional block diagrams

This component contains Nicholas Ofoe's block detection, OCR, port evaluation, and graph handoff code. It covers YOLOv6-N, YOLO11-S, Faster R-CNN, and OpenCV. The fixed split contains 25 training, 5 validation, and 5 held-out images. Directed-edge tracing and scoring are separate team components.

## Final evaluation

See the [fixed-split report](evaluation/docs/report.md) and [replay instructions](evaluation/README.md) for detector fusion, OCR and the directed-wire audit. The replay uses saved predictions and the team connectivity component.

## Component layout

- The Python scripts in this directory export data, train and evaluate detectors, score ports and OCR, and build graph archives.
- `configs/` holds the fixed dataset split and validation settings.
- `slurm/` contains AICR batch jobs. Submit them from the component directory (`part_b/blocks_and_ports`), for example with `sbatch --account=YOUR_ACCOUNT slurm/evaluate_block_detectors.sbatch`.
- `scripts/setup_yolo11.sh` creates the YOLO11 environment using the existing `.yolov6-cu128` environment.
- `tests/` checks the handoff workflow with synthetic data. Run `python -m unittest discover -s tests -v` with Python 3.10+.

## Which script should I run?

| Task | Python entry point |
| --- | --- |
| Export the fixed split in YOLO and COCO formats | `export_circuit_yolo_coco.py` |
| Detect blocks using contours | `detect_blocks_opencv.py` |
| Train or evaluate Faster R-CNN | `train_eval_faster_rcnn.py train` or `train_eval_faster_rcnn.py eval` |
| Fine-tune YOLO11-S and evaluate the selected checkpoint | `train_eval_yolo11s.py` |
| Evaluate block labels and ports | `evaluate_block_ocr.py` and `evaluate_block_ports.py` |
| Score YOLO11-S labels and ports | `evaluate_yolo11s_ocr_ports.py` |
| Select a cutoff for OpenCV, Faster R-CNN, or YOLOv6 | `sweep_detector_port_confidence.py` |
| Select a cutoff for YOLO11-S | `sweep_yolo11s_port_confidence.py` |
| Package graph inputs, add YOLO11-S, then add filtered predictions | `export_graph_handoff.py`, `build_yolo11s_handoff.py`, `build_port_filtered_handoff.py` |

## Reproduce the held-out port comparison

The two commands below need Python 3.10+ and the original graph handoff ZIP containing the unfiltered predictions and manual references. They use the standard library and the frozen validation cutoffs in `configs/port_cutoffs.json`.

```bash
python compare_port_thresholds.py graph_handoff_with_yolo11s.zip test_port_comparison.csv
python build_port_filtered_handoff.py graph_handoff_with_yolo11s.zip graph_handoff_with_filtered_ports.zip
```

Use new output paths for each run. The archive keeps original image, block, and port IDs. Compare `predictions/` with `predictions_filtered/` and use the CSV in `protocol/` for held-out port counts. Use `--cutoffs` to supply an alternative JSON mapping selected on validation.

## Regenerate detections and port outputs

Run commands from the component directory (`part_b/blocks_and_ports`). Install the packages in `requirements.txt`, a mutually compatible PyTorch/TorchVision pair, and English Tesseract data. For the original CUDA environment, the runs used Python 3.11, PyTorch 2.7.1+cu128, and TorchVision 0.22.1+cu128. YOLO11-S used Ultralytics 8.3.203. Set `TESSERACT_BIN` to the absolute executable path if it is outside `.circuit-ocr/bin/`.

1. Place the original annotated `Circuit_Development_Dataset.zip` beside the scripts and export the fixed split:

   ```bash
   python export_circuit_yolo_coco.py Circuit_Development_Dataset.zip configs/circuit_dataset_split.json circuit_detector_data
   ```

2. For AICR, use the project environments expected by the batch files. Set `PROJECT_DIR` if submitting from another directory. Set `YOLOV6_WEIGHTS` and `FASTER_RCNN_WEIGHTS` to the original checkpoints for detector evaluation, and put a compatible upstream YOLOv6 checkout in `YOLOv6/`. `slurm/train_faster_rcnn.sbatch` trains Faster R-CNN. For YOLO11-S, run `bash scripts/setup_yolo11.sh` and submit `slurm/train_eval_yolo11s.sbatch`. An original YOLOv6 training launcher was not supplied with these sources.
3. Run `slurm/evaluate_block_detectors.sbatch` for the original three detectors. Set `DETECTOR_TEST_RUN` to the resulting directory before running `evaluate_block_ocr.py`. Set `YOLO11_RUN` to the YOLO11-S run directory before running `evaluate_yolo11s_ocr_ports.py` or its threshold sweep. Create the port validation and test outputs with:

   ```bash
   python evaluate_block_ports.py --split val --output port_validation_01
   python evaluate_block_ports.py --split test --settings port_validation_01/settings.json --output port_test_01
   ```

4. Use `sweep_detector_port_confidence.py METHOD VALIDATION_PREDICTIONS.json` for OpenCV, Faster R-CNN, or YOLOv6. `slurm/sweep_yolov6_port_confidence.sbatch` generates the YOLOv6 validation predictions. The original selected settings are recorded under `configs/`; use those files when reproducing a fixed setting. The OpenCV wire recovery ablation uses the validation selection JSON supplied via `OPENCV_THRESHOLD_SELECTION`.
5. `export_graph_handoff.py` creates the initial graph handoff from detector and port outputs. `python build_yolo11s_handoff.py --base graph_handoff_complete.zip --output graph_handoff_with_yolo11s.zip` adds YOLO11-S to the manually supplemented handoff. That base archive must contain the reviewed group and external-terminal annotations. `slurm/resume_detector_test_1944067.sbatch` is a recovery script for the historical run directory.

Datasets, checkpoints, generated results, and environments are supplied separately. The comparison and filtered handoff can be reproduced from the shared graph ZIP without training or a GPU.

## Development

Run `python -m unittest discover -s tests -v` from this directory. These tests use only the standard library. With Ruff installed, run `ruff check .` and `ruff format --check .` before committing.

Both confidence sweeps use `port_threshold_selection.py`. They evaluate predictions in memory and select the highest validation F1, breaking ties by higher recall and then lower cutoff. The original run names are defaults in `experiment_io.py`. Set `DETECTOR_TEST_RUN` and `YOLO11_RUN` to use your own run directories.
