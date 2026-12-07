# EECE7268 Part B · Functional block diagrams

This folder contains Nicholas Ofoe's block detection, OCR, port evaluation, and graph handoff code. It covers YOLOv6-N, YOLO11-S, Faster R-CNN, and OpenCV. The fixed split contains 25 training, 5 validation, and 5 held-out images. Directed-edge tracing and scoring are separate team components.

## Reproduce the held-out port comparison

The two commands below need Python 3.10+ and the original graph handoff ZIP containing the unfiltered predictions and manual references. They use the standard library and the frozen validation cutoffs in `configs/port_cutoffs.json`.

```bash
python compare_port_thresholds.py graph_handoff_with_yolo11s.zip test_port_comparison.csv
python build_filtered_handoff.py graph_handoff_with_yolo11s.zip graph_handoff_with_filtered_ports.zip
```

The archive keeps original image, block, and port IDs. Compare `predictions/` with `predictions_filtered/` and use the CSV in `protocol/` for held-out port counts. Use `--cutoffs` to supply an alternative JSON mapping selected on validation.

## Regenerate detections and port outputs

Run commands from this folder. Install the packages in `requirements.txt`, a mutually compatible PyTorch/TorchVision pair, and English Tesseract data. For the original CUDA environment, the runs used Python 3.11, PyTorch 2.7.1+cu128, and TorchVision 0.22.1+cu128. YOLO11-S used Ultralytics 8.3.203. Set `TESSERACT_BIN` to the absolute executable path if it is outside `.circuit-ocr/bin/`.

1. Place the original annotated `Circuit_Development_Dataset.zip` beside the scripts and export the fixed split:

   ```bash
   python export_dataset.py Circuit_Development_Dataset.zip configs/circuit_dataset_split.json circuit_detector_data
   ```

2. For AICR, use the project environments expected by the batch files and submit from this folder with `sbatch --account=YOUR_ACCOUNT`. Set `PROJECT_DIR` if submitting from another directory. Set `YOLOV6_WEIGHTS` and `FASTER_RCNN_WEIGHTS` to the original checkpoints for detector evaluation, and put a compatible upstream YOLOv6 checkout in `YOLOv6/`. `train_faster_rcnn.sbatch` trains Faster R-CNN. The YOLO11-S setup and training launchers are in `yolo11_followup/`. An original YOLOv6 training launcher was not supplied with these sources.
3. Run `evaluate_detectors.sbatch` for the original three detectors. Set `DETECTOR_TEST_RUN` to the resulting directory before running `evaluate_block_ocr.py`. Set `YOLO11_RUN` to the YOLO11-S run directory before running `evaluate_yolo11s_downstream.py` or its threshold sweep. Create the port validation and test outputs with:

   ```bash
   python evaluate_ports.py --split val --output port_validation_01
   python evaluate_ports.py --split test --settings port_validation_01/settings.json --output port_test_01
   ```

4. Use `sweep_other_port_thresholds.py METHOD VALIDATION_PREDICTIONS.json` for OpenCV, Faster R-CNN, or YOLOv6. `sweep_yolov6_validation.sbatch` generates the YOLOv6 validation predictions. The original selected settings are recorded under `configs/`; use those files when reproducing a fixed setting. The OpenCV wire recovery ablation uses the validation selection JSON supplied via `OPENCV_THRESHOLD_SELECTION`.
5. `export_graph_handoff.py` creates the initial graph handoff from detector and port outputs. `wu_handoff_yolo11s/build_handoff.py --base graph_handoff_complete.zip --output graph_handoff_with_yolo11s.zip` adds YOLO11-S to the manually supplemented handoff. That base archive must contain the reviewed group and external-terminal annotations. Set `PYTHONPATH=.` when invoking the builder directly. `resume_detector_test_1944067.sbatch` is a recovery script for the historical run directory.

Datasets, checkpoints, generated results, and environments are supplied separately. The comparison and filtered handoff can be reproduced from the shared graph ZIP without training or a GPU.
