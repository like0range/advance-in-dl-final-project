# From circuit blocks to directed connections

**Nicholas Ofoe · Functional block diagram recognition**

Can agreement among detectors improve the reconstruction of a circuit diagram? On five historical test diagrams, the combined pipeline recovered 50 of 135 annotated ports. YOLO11-S recovered 39. The extra 11 correct ports came with 29 additional false positives, limiting the gain in pooled port F1 to **3.08 percentage points**.

## Fixed-split results

All values are percentages. AP averages precision over the ranked block predictions. The second AP column averages thresholds from 0.50 to 0.95. Precision, recall and F1 in the last three columns measure ports.

| Method | AP50 | AP50–95 | Precision | Recall | F1 |
|:--|--:|--:|--:|--:|--:|
| OpenCV | 53.04 | 36.12 | 38.00 | 42.22 | 40.00 |
| YOLOv6-N | 46.22 | 35.80 | 34.40 | 31.85 | 33.08 |
| YOLO11-S | 52.40 | 38.53 | 42.86 | 28.89 | 34.51 |
| Faster R-CNN | **57.49** | 39.48 | 29.27 | 20.74 | 24.24 |
| Vote4 | 54.95 | 36.57 | **47.06** | 41.48 | **44.09** |
| Combined | 53.52 | **43.53** | 38.17 | 37.04 | 37.59 |

The best block detector depends on the overlap criterion. Faster R-CNN led at IoU 0.50 but had the lowest port F1. Vote4 retained the original box coordinates and achieved the best test port F1. Combined remained the primary comparison with YOLO11-S because that choice preceded the replay.

## What the comparison measures

The original split contains 25 training diagrams, five validation diagrams and five test diagrams with 37 annotated blocks. These test figures appeared in earlier reporting. This evaluation reuses saved detector outputs and measures the frozen pipeline on that historical split. The small sample and prior exposure limit claims about new publications.

Single detectors use native cached rankings, limited to 100 detections per image. Fusion ranks retained boxes by selection order after filtering. This difference in ranking limits direct interpretation of AP differences. Pooled port F1 is the primary endpoint.


# How the pipeline was selected

Development used five outer folds grouped by paper across 30 diagrams. The original five test figures were excluded. Within each fold, inner validation data determined detector cutoffs and the port profile. Each paper contributed outer predictions once. Iterative comparisons on these same folds make the development results exploratory.

| Method | Development F1 | Test F1 | Change in points |
|:--|--:|--:|--:|
| YOLO11-S | 54.30 | 34.51 | −19.79 |
| Vote4 | 65.04 | 44.09 | −20.94 |
| Combined | 66.58 | 37.59 | −28.98 |

Vote4 improved development F1 by 10.74 points over YOLO11-S. A paired bootstrap over diagrams gave a 95% interval of 5.19 to 17.83 points. Combined gained 1.54 points over Vote4, with an interval of −1.26 to 4.15. These 20,000 resamples condition on fitted models and omit uncertainty from refitting and multiple comparisons. The data do not establish a reliable advantage for Combined over Vote4.

## Block agreement and port matching

Vote4 considers OpenCV, YOLO11-S, Faster R-CNN and YOLOv6-N in that order. A candidate needs support from at least one other detector at IoU 0.50. Combined averages coordinates using confidence weights. When only YOLOv6-N and one other detector agree, it also requires IoU 0.70 and wire contact evidence. Detector confidence scales were not calibrated jointly.

The fixed split used validation cutoffs of 0.85, 0.75, 0.75 and 0.40 in the same order. The port extractor used reach 10, support 0.8 and disabled markers. A predicted block must match at IoU ≥ 0.50. Within a matched block, one-to-one port matching allows an eight-pixel distance. Unmatched blocks contribute false or missed ports.

## Where the errors concentrate

| Combined by figure | Correct | False | Missed | Port F1 |
|:--|--:|--:|--:|--:|
| Powerline energy harvester | 5 | 0 | 4 | 71.43% |
| CMOS image sensor | 1 | 22 | 51 | 2.67% |
| Adaptive wireless power | 20 | 4 | 5 | 81.63% |
| Split-capacitor SAR ADC | 12 | 10 | 10 | 54.55% |
| Asynchronous SAR ADC | 12 | 45 | 15 | 28.57% |

The CMOS sensor accounts for 51 of 85 missed ports. The asynchronous ADC contributes 45 of 81 false ports. Pooled F1 weights these dense diagrams heavily.


# Label recovery and connectivity

The hybrid reader removes large or border-connected marks, applies Tesseract in page segmentation mode 6, falls back to an inset crop for empty text and uses a training-only vocabulary. A geometric check identifies summing symbols. With development predictions, hybrid recovery reached 92/220. None of the 57 context-dependent labels were recovered, even with manual boxes.

| Test method | Matched | Exact | On matches | All 34 labels |
|:--|--:|--:|--:|--:|
| YOLO11-S, inset | 15 | 9 | 60.00% | 26.47% |
| YOLO11-S, hybrid | 15 | 11 | 73.33% | 32.35% |
| Combined, inset | 21 | 9 | 42.86% | 26.47% |
| Combined, hybrid | 21 | 12 | 57.14% | 35.29% |

Combined found six more labeled blocks but read only one more label correctly. The two methods matched different subsets. The table uses AICR Tesseract 5.5.4. Local 5.5.0 returned ten exact labels for Combined inset. Both hybrid counts reproduced.

## What the directed edges show

Wu’s tracer uses HAWPv3 and residual wire segments to attach ports to nets. The extensions first use triangle orientation along straight connections, then arrowheads, then experimental fanout. The table gives cumulative directed block edges. Attachment counts predicted ports assigned to nets regardless of correctness.

| Method | Attached | Wu | Straight | Arrows | Fanout |
|:--|--:|--:|--:|--:|--:|
| Combined | 89/131 | 4 | 5 | 5 | 5 |
| YOLO11-S | 78/91 | 2 | 3 | 4 | 4 |

Visual review found three explicit arrows per method. Combined also recovered a capacitor-array connection to the comparator’s negative input. Counting that inferred direction gives 4/5 supported wires for Combined and 3/4 for YOLO11-S. Requiring an explicit arrow gives 3/5 and 3/4. Both methods incorrectly assigned the receiver wire to the phase detector at the lower control input. The upper input carries the actual phase detector signal.

Only the wireless power and asynchronous ADC figures produced directed edges. The nine predictions include shared connections. The review cannot establish graph recall, graph F1 or superiority in graph accuracy. The clearest next step is to annotate complete directed nets on new diagrams, including branch points and exact endpoints.

**Evidence.** AICR job 2206029, EXP08 tables and EXP09 case review. The accompanying repository records the frozen inputs, tracer revisions and individual verdicts.
