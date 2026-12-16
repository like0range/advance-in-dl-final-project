# Part A: From analog-circuit papers to evidence-grounded design tasks

Part A turns an analog-circuit paper (PDF) into a **design task**: the circuit type, function and topology, plus
objectives, fixed constraints, test conditions, design variables and reported results (measured and simulated kept
apart). It also lists which checklist items the paper leaves unstated, instead of guessing them. Every item links to a
page, section, figure or table and to a verbatim quote. Qwen2.5-VL **proposes** claims; deterministic code **verifies
and assembles** them. No model is trained or fine-tuned.

Author: Vikram Verma. Report: Section II of [`../report/main.pdf`](../report/main.pdf).

## Contents

1. [Results](#results)
2. [How it works](#how-it-works)
3. [Dataset](#dataset)
4. [Installation](#installation)
5. [Quick check (CPU, no GPU or PDFs)](#quick-check-cpu-no-gpu-or-pdfs)
6. [Run the pipeline on a paper (CPU + GPU)](#run-the-pipeline-on-a-paper-cpu--gpu)
7. [Held-out reproduction (frozen protocol)](#held-out-reproduction-frozen-protocol)
8. [Outputs](#outputs)
9. [Repository layout](#repository-layout)
10. [Notes](#notes)

## Results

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

## How it works

| Stage | What it does | Runs on |
|---|---|---|
| 1. Parse | Docling converts the PDF into an *evidence pack*: every paragraph, caption, table and figure with its page, type, section heading and figure/table label, in reading order. | CPU |
| 2. Numeric claims | Qwen2.5-VL reads one page at a time (text plus up to two images) and proposes values with name, unit, operator, role, conditions and a verbatim quote. | GPU |
| 3. Descriptive fields | One call per paper over a compact context returns circuit type, function, topology (with its figure), design variables, test conditions and stated objectives. | GPU |
| 4. Table OCR (Stage T) | Finds comparison tables from caption geometry (PyMuPDF), reads them with EasyOCR, keeps only the paper's own "This work" column and asks the model for one claim per row. | CPU (OCR) + GPU or llama.cpp (model) |
| 5. Grounding checks | Code accepts a claim only if its quote is on the cited page, the value is in the quote, the unit is valid and it is not a citation number. Rejected claims go to an audit file. | CPU |
| 6. Assemble | Code converts units to SI, merges duplicates, sorts items by role, and writes every family-checklist item that was not found as "not stated in source". | CPU |

Decoding is greedy, so reruns give identical model responses on the same software stack.

## Dataset

- **Corpus:** 38 papers in 10 analog families (LDO, LNA, power amplifier, bandgap reference, OTA, op-amp, DC-DC
  converter, oscillator, circulator, general amplifier): 15 arXiv and 23 IEEE (JSSC, TCAS-I, TVLSI). Split: 11 dev
  papers for all tuning, 27 held-out papers run once after the protocol was frozen.
- **How it was created:** an AI assistant drafted an initial set of candidate papers and candidate reference items,
  read only from the PDFs. Vikram Verma then filtered and curated it into an analog-circuit-focused dataset: 15 of 24
  arXiv candidates kept (reasons recorded for the 9 dropped), 23 IEEE papers added, and every reference item checked by
  hand against the source paper.
- **Files:** `data/manifest_v3.json` (path, URL or DOI, size and SHA-256 of every PDF), `data/gold_v4/` (1,657
  human-verified reference items; evidence quotes removed for IEEE papers), `data/protocol_v4_frozen.json` (hashes of
  everything the held-out run depended on).

## Installation

Python 3.10 to 3.12. Work inside `part_a/`.

**Quick check only (any OS, CPU):**

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements-check.txt  # pytest, numpy, pandas, jsonschema, pint, matplotlib, PyMuPDF
```

**Full pipeline, Linux with an NVIDIA GPU (as used: Python 3.11, CUDA 12.1, one A100 80 GB):**

```bash
python setup_environment.py            # creates .venv, installs torch 2.5.1 (cu121) and requirements.txt
source .venv/bin/activate
```

**Full pipeline, CPU only:** `python setup_environment.py --cpu` (Linux/macOS). On Windows, create a venv, then
`pip install torch==2.5.1 torchvision==0.20.1` and `pip install -r requirements.txt`.

`requirements.txt` pins transformers 4.51.3, docling 2.31.0, qwen-vl-utils, PyMuPDF, EasyOCR 1.7.2, jsonschema and
pint. Model weights download from Hugging Face on first use into `part_a/.cache/huggingface` (override with
`HF_HOME`): Qwen2.5-VL-7B-Instruct (pinned revision, about 16 GB) and Qwen2.5-VL-32B-Instruct (about 65 GB). EasyOCR
loads its weights from the folder set as `WEIGHTS` in `parta/prepare_v3.py` (the cluster path used for the frozen
runs); change it to a local folder for new OCR runs. The OCR rows used for the reported arXiv tables are already in
`data/table_ocr_v4b` and `data/table_ocr_v5`.

## Quick check (CPU, no GPU or PDFs)

About two minutes. Runs the unit tests, recomputes every confidence interval and paired test in the report from the
saved evaluation tables, redraws the report figures, and validates the example design tasks against the schema.

```bash
# 1. unit tests: expect 49 passed, 1 skipped
python -m pytest -q tests test_evaluation.py

# 2. recompute the report statistics from results/eval; the output is identical to the committed stats_extra.json
cd results/report
python stats_extra.py "32B + OCR (bf16)=v4_test_t1H_32b__goldv4" "7B + OCR (bf16)=v4_test_t1H_7b__goldv4" \
    "32B + OCR v5 (bf16, post-hoc)=v4_test_t2H_32b__goldv4" "7B + OCR v5 (bf16, post-hoc)=v4_test_t2H_7b__goldv4"
git diff --stat stats_extra.json       # no output = identical

# 3. redraw the report's data figures into results/report/figures_v2
python make_figures_v2.py
cd ../..

# 4. validate the example design tasks against the JSON Schema
python -c "import json,glob,jsonschema; s=json.load(open('schemas/design_task.v2.schema.json')); v=jsonschema.Draft202012Validator(s); fs=glob.glob('results/design_tasks/*/*/design_task.json'); bad=[f for f in fs if list(v.iter_errors(json.load(open(f,encoding='utf-8'))))]; print(len(fs),'tasks,',len(bad),'flagged'); print(*bad,sep='\n')"
```

Step 4 reports 63 tasks with 2 flagged. Both are 7B outputs on `bgr_2508_15729`, where the model wrote a test condition
("@10 kHz") in the operator field. The pipeline marks such a task `schema_valid: false` in its `validation.json`
instead of silently repairing it, and we keep the outputs as produced.

Per-paper and per-value scores for every reported run are in `results/eval/<run>/` (`summary.csv`, `per_paper.csv`,
`lenient_values.csv`, `numeric_audit.csv`).

## Run the pipeline on a paper (CPU + GPU)

The dev split is open for new runs (the held-out split is locked, see below). This example uses the arXiv dev paper
`ota_2508_05499`; the other arXiv dev papers are `ldo_2507_20522`, `lna_2509_17242` and `pa_2306_14668`.

```bash
# 1. download the PDF and check its SHA-256 against the manifest (CPU)
python -m parta.get_papers --only ota_2508_05499

# 2. Stage 1: Docling evidence pack -> data/prepared_v2/ota_2508_05499 (CPU, a few minutes)
python -m parta.prepare_v2 --manifest data/manifest_v3.json --only ota_2508_05499

# 3. Stages 2, 3, 5, 6 with the frozen final settings -> results/v2_dev_demo_7b (GPU)
python -m parta.run_heldout --manifest data/manifest_v3.json --split dev --exp demo --model 7b \
    --methods structured --d-probe v3 --stage-c v2 --evidence v2 --n-probe v3d --only ota_2508_05499

# 4. Stage 4, table OCR, added on top -> results/v4_dev_demo_7b (GPU)
python -m parta.run_v4 --split dev --exp demo --model 7b --base results/v2_dev_demo_7b \
    --ocr-dir data/table_ocr_v4b --only ota_2508_05499

# 5. score against the human-verified reference set -> results/v2_eval/v4_dev_demo_7b__demo (CPU)
python -m parta.evaluate_v4 --run results/v4_dev_demo_7b --tag demo
```

- Use `--model 32b` for the final system (needs about 70 GB of GPU memory in bf16); `--methods plain structured` adds
  the plain-text control. Leave out `--only` to run all 11 dev papers (the 7 IEEE ones need their PDFs, see
  `python -m parta.get_papers --check`).
- **CPU only:** steps 1, 2 and 5 are CPU work. Steps 3 and 4 also run on CPU through Transformers, but we did not use
  this and expect it to take hours per paper even for 7B.
- **Stage 4 without CUDA:** start a llama.cpp server with a GGUF build of the model and add `--backend llamacpp` to
  step 4. This is how the frozen held-out table stage ran on a laptop (Intel Arc GPU; 7B at 8 bits, 32B at 3 bits):

  ```bash
  llama-server -m <model.gguf> --mmproj <mmproj.gguf> -c 8192 -ngl 99 --temp 0 --port 8080
  export LLAMA_URL=http://127.0.0.1:8080 LLAMA_GGUF=<model.gguf>
  ```

- **Windows:** the first Docling run downloads its layout models into `part_a/.cache/huggingface`. If it fails with
  "No such file or directory" inside that cache, the path is too long for Windows; set `HF_HOME` to a short folder
  (for example `set HF_HOME=C:\hf`) and rerun. On CPU the parse takes about 40 s per paper.
- The scorer prints `[gold not reviewed: provisional]`. That label comes from an older scoring module and refers to
  earlier reference-set versions; `gold_v4.json` in the same output folder records that every gold v4 file is
  human-verified.

## Held-out reproduction (frozen protocol)

Held-out (`--split test`) inference and scoring first check the frozen protocol: the SHA-256 of every reference file,
evidence pack, table crop, prompt, code file and model file. Any change stops the run instead of producing a silently
different score. These checks need files that cannot be redistributed (the IEEE PDFs and the intermediate outputs
derived from their text), so the held-out numbers cannot be regenerated from this repository alone; the saved
evaluation tables in `results/eval/` and the quick check above are the verifiable record. For completeness, the
held-out runs used these commands on Northeastern's Explorer cluster (`slurm/` has the exact jobs, numbered in run
order):

```bash
python -m parta.prepare_v2 --manifest data/manifest_v3.json
python -m parta.run_heldout --manifest data/manifest_v3.json --split test --exp f1 --model 32b \
    --methods plain structured --d-probe v3 --stage-c v2 --evidence v2 --n-probe v3d
python -m parta.table_crops_v4                              # table crops + EasyOCR -> data/table_ocr_v4b
python -m parta.run_v4h --split test --exp t1H --model 32b --base results/v2_test_f1_32b --ocr-dir data/table_ocr_v4b
python -m parta.evaluate_v4 --run results/v4_test_t1H_32b --tag goldv4 --rocktnet results/original_rocktnet_v2
```

`run_v4h` is the bf16 replication of the frozen laptop run (`run_v4 --backend llamacpp`, exp `t1L`); `run_v5x` with
`data/table_ocr_v5` is the post-hoc table fix. The RoCktNet baseline (`--rocktnet`) comes from
`parta/run_original_v2.py`, which runs the upstream RoCktNet code (not included).

## Outputs

Each run writes `results/<run>/<paper>/<method>/`:

| File | Contents |
|---|---|
| `design_task.json` | The design task: objectives, constraints, test conditions, design variables, reported results, missing information; every item with page, section, source id and quote |
| `design_brief.md` | The same task as a Markdown brief for an LLM design agent |
| `validation.json` | JSON Schema result and SI-unit normalisation of every value |
| `summary.json` | Claim counts (proposed, accepted, rejected by reason) |
| `pages/`, `descriptive/`, `stage_t/` | Raw model responses and the checked claims of each stage (the audit trail) |

## Repository layout

| Path | Contents |
|---|---|
| `parta/` | The pipeline package. `prepare_v2` (Docling evidence), `probe_numeric_v3d` (Stage 2), `probe_descriptive_v3` (Stage 3), `table_crops_v4` + `table_ocr_v4` + `stage_t` (Stage 4), `assemble` (Stage 6), `export_brief_v2`, `run_heldout`, `run_v4`, `evaluate_v2` / `evaluate_v4`, freezes `freeze_v3` / `freeze_v4`, `get_papers` (download and hash-check PDFs) |
| `parta/freeze_v4h.py`, `parta/run_v4h.py` | Replication of the frozen protocol with Stage 4 on bf16 weights; only the backend changes |
| `parta/table_ocr_v5.py`, `parta/run_v5x.py` | Post-hoc table-OCR fixes (split "This work" header, crop width), reported separately |
| `parta/llama_local.py` | llama.cpp server backend for Stage 4 |
| `schemas/` | `design_task.v2`, `block_graph` and `cis_extended` JSON Schemas (the interface to Part B) |
| `integration/` | `link.py` attaches Part B block graphs by figure id; `spec_check.py` checks objectives against simulated metrics |
| `data/` | Manifest, human-verified reference set (`gold_v4/`), frozen protocol, OCR rows of the arXiv tables |
| `results/eval/` | Evaluation tables for every reported run |
| `results/design_tasks/` | Example design tasks and briefs (arXiv papers only) |
| `results/report/` | `stats.json`, `stats_extra.json` (bootstrap CIs, paired tests), figure scripts and figures |
| `slurm/` | Every Explorer job used, numbered in run order |
| `tests/`, `test_evaluation.py` | Unit tests |
| `part_a.py`, `run_parta_pages.py`, `part_a_grounded_probe*.py`, ... | The earlier page-wise pipeline that the `parta` package builds on (imported, unchanged) |
| `IMPROVEMENT_LOG.md` | Every change, why it was made, and its dev result before and after |

## Notes

- **Reference set.** For each paper an AI assistant drafted candidate items from the PDF only, without seeing pipeline
  output. Vikram Verma then verified every item against the source paper by hand. All reported numbers use this
  human-verified set (`data/gold_v4`).
- **Laptop Stage 4.** The frozen held-out table stage (`t1L`) ran on a laptop with quantised GGUF weights through
  llama.cpp because the cluster was down; `t1H` repeats it with bf16 weights on the cluster (difference not
  significant).
- **RoCktNet baseline.** Uses the upstream RoCktNet code (https://github.com/xz-group/RoCktNet), which is not included.
- **IEEE content.** IEEE PDFs, quotes and OCR rows are not redistributed; the manifest identifies each paper by DOI or
  title and SHA-256.
