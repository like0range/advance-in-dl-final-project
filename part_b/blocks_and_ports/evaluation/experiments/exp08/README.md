# EXP08 | Fixed-split evaluation

See the [evaluation guide](../../README.md) for setup and commands.

This CPU job replays saved original 25-training-image detector outputs. No retraining or diagram-specific adjustments. It reselects the original port profile and confidence cutoffs on the five validation images using EXP04, before test scoring. Expected cutoffs are OpenCV .85, YOLOv6 .4, YOLO11-S .75 and Faster R-CNN .75. The profile is reach 10, support .8, markers disabled. The training vocabulary uses only the 25 training diagrams. freeze.json records settings and hashes. A new run folder preserves previous runs.

The five historical test diagrams have appeared in earlier reporting. Interpret this as a fixed-split replay, not an independent new benchmark. Do not use these results for tuning. Report Combined vs YOLO11-S as primary. Vote4 is a fusion ablation. Single-detector COCO AP uses unfiltered cached predictions (up to 100 boxes). Zero-height YOLOv6 rows from the original cache are retained for AP and fall below the validation cutoff. Fusion AP uses ordinal selection order after filtering, with the original EXP05B ranking. Scores are not calibrated across methods. Port F1 is pooled over 135 reference ports. OCR accuracy divides exact normalized labels by matches. Recovery divides by all 34 labeled blocks.

Wu uses the fixed public HAWPv3 runtime. The yolov6 directory is a compatibility alias. Each arm is isolated. Four cumulative automatic graph stages are stored per diagram in 10_variants.json. Wu is the original tracer, G2 adds straight triangle connections without the junction veto, H adds arrow proposals and I adds experimental multi-port proposals. No manual case overrides or review labels are applied. Coverage counts are descriptive. Directed and undirected correctness require graph references in EXP09. Keep the experimental variant separate.

EXP08_results.zip contains the metric tables, handoff JSONs and graph results. If the tracer fails, the first-stage tables are already in the run directory. Retain the log and freeze.json. The local replay supplied separately uses Tesseract 5.5.0. The cluster previously used 5.5.4. Do not mix OCR runs.
