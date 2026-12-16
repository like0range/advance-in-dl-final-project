# Part A — From analog-circuit papers to evidence-grounded design tasks

Part A turns an analog-circuit paper (PDF) into a **design task**. The task lists the circuit type, function and topology, plus objectives, fixed constraints, test conditions, design variables and reported results (measured and simulated kept separate). It also states which checklist items the paper leaves unstated. Every item links to a page, section, figure or table, and to a verbatim quote. Qwen2.5-VL **proposes** claims, and deterministic code **verifies and assembles** them. No model is fine-tuned.

Results on 27 held-out papers, scored against the human-verified reference set (`data/gold_v4`), with the protocol frozen on 11 dev papers:

| System | Value recall [95% CI] | Strict numeric F1 | Unsupported-claim rate |
|---|---|---|---|
| RoCktNet spec extraction | 0.248 [0.21, 0.29] | – | – |
| Qwen2.5-VL-7B, plain text | 0.146 | 0.083 | 0.705 |
| 7B, structured evidence | 0.343 | 0.177 | 0.454 |
| 7B, structured + table OCR | 0.377 | 0.182 | 0.496 |
| Qwen2.5-VL-32B, plain text | 0.409 | 0.182 | 0.617 |
| 32B, structured evidence | 0.637 | 0.289 | 0.351 |
| **32B, structured + table OCR (final)** | **0.701 [0.63, 0.76]** | **0.310** | **0.355** |

The frozen OCR stage ran on a laptop with quantised weights (32B at 3 bits) because the cluster was down. When the cluster returned, we repeated it with bf16 weights on the identical frozen inputs (`parta/run_v4h.py`). We then also tested two table-OCR fixes found in the held-out error analysis (`parta/table_ocr_v5.py`); because these were designed after the frozen run, they are reported separately as post-hoc:

| 32B, structured + table OCR | Value recall [95% CI] | Strict F1 | Unsupported |
|---|---|---|---|
| 3-bit llama.cpp (frozen, headline) | 0.701 [0.63, 0.76] | 0.310 | 0.355 |
| bf16 Transformers (replication) | 0.689 [0.62, 0.75] | 0.293 | 0.353 |
| bf16 + table-OCR fixes (post-hoc) | 0.701 [0.64, 0.76] | 0.294 | 0.353 |

The replication differs by −0.012 in recall (CI −0.025 to 0.000), which is not significant, so the table stage is robust to the quantisation used.

The final system finds more reference values than RoCktNet on all 27 held-out papers (sign test p = 1.5e-8).

## Layout

| Path | Contents |
|---|---|
| `parta/` | The pipeline package. `prepare_v2` (Docling evidence), `probe_numeric_v3d` (Stage N), `probe_descriptive_v3` (Stage D), `table_crops_v4` + `table_ocr_v4` + `stage_t` (Stage T, table OCR), `assemble` (Stage C), `export_brief_v2`, `run_heldout`, `run_v4`, `evaluate_v2` / `evaluate_v4`, and the freezes `freeze_v3` / `freeze_v4` |
| `parta/freeze_v4h.py`, `parta/run_v4h.py` | Replication of the frozen protocol with Stage T on bf16 weights. Only the backend changes |
| `parta/table_ocr_v5.py`, `parta/run_v5x.py` | Post-hoc table-OCR fixes (split "This work" header, crop width). Reported separately |
| `schemas/` | `design_task.v2`, `block_graph` and `cis_extended` JSON Schemas (the interface to Part B) |
| `integration/` | `link.py` attaches Part B block graphs by figure id; `spec_check.py` runs objectives against simulated metrics |
| `data/manifest_v3.json` | All 38 papers: split, family, URL (arXiv), title/venue (IEEE), SHA-256 |
| `data/gold_v4/` | Human-verified reference set: 1,657 items. Evidence quotes are removed for IEEE papers |
| `data/protocol_v4_frozen.json` | Frozen protocol: hashes of gold, inputs, code, prompts and models |
| `results/eval/` | Evaluation tables for every reported run (pooled, per paper, per value) |
| `results/design_tasks/` | Example design tasks and Markdown briefs (arXiv papers only) |
| `results/report/` | `stats.json`, `stats_extra.json` (bootstrap CIs, paired tests), the figure scripts and the figures |
| `slurm/` | Every Explorer job used, numbered in run order |
| `tests/`, `test_evaluation.py` | Unit tests (`python -m pytest -q tests`) |
| `IMPROVEMENT_LOG.md` | Every change, why it was made, and its dev result before and after |

IEEE PDFs are not redistributed. Get them from IEEE Xplore and put them at the `pdf` path given in the manifest. The SHA-256 check confirms that it is the same file. arXiv PDFs can be re-fetched with `python -m parta.fetch_corpus`.

## Reproduce (Northeastern Explorer, one A100 80 GB)

```bash
# environment (pinned versions; torch wheels first)
python setup_environment.py && pip install -r requirements.txt
python -m pytest -q tests                                   # 39 pass

# 1. evidence packs (CPU)
python -m parta.prepare_v2 --manifest data/manifest_v3.json

# 2. Stages N, D, C for plain and structured evidence (GPU)
python -m parta.run_heldout --manifest data/manifest_v3.json --split test --exp f1 --model 32b \
    --methods plain structured --d-probe v3 --stage-c v2 --evidence v2 --n-probe v3d

# 3. Stage T (table OCR) on top of the frozen outputs
python -m parta.table_crops_v4                              # CPU, EasyOCR -> data/table_ocr_v4b
python -m parta.run_v4h --split test --exp t1H --model 32b --base results/v2_test_f1_32b --ocr-dir data/table_ocr_v4b

# 4. score against the human-verified reference set
python -m parta.evaluate_v4 --run results/v4_test_t1H_32b --tag heldout_goldv4 --rocktnet results/original_rocktnet_v2
```

Held-out inference and scoring check the frozen protocol hashes first. A changed reference file, prompt, crop or model file is refused instead of being scored silently. Decoding is greedy, so reruns produce identical responses. The Slurm scripts in `slurm/` wrap these commands with the account and partition settings that were used.

## Notes

- **Reference set.** For each paper, an AI assistant drafted candidate items from the PDF only, without seeing any pipeline output. A team member then verified every item against the source paper by hand.
- **Laptop Stage T.** The frozen held-out Stage T (`t1L`) ran on a laptop with quantised GGUF weights via llama.cpp, because the cluster was down. `t1H` repeats it with bf16 weights on the cluster.
- **RoCktNet baseline.** The baseline uses the upstream RoCktNet code (https://github.com/xz-group/RoCktNet). It is not included here; `parta/run_original_v2.py` runs it.
