# Extending RoCktNet: Design Tasks and Block Graphs from Analog-Circuit Papers

Final project for Advances in Deep Learning (Northeastern University) by **Vikram Verma**, **Nicholas Tetteh Ofoe** and
**Yichang Wu**.

[RoCktNet](https://github.com/xz-group/RoCktNet) turns schematic images from analog-circuit papers into
simulation-verified netlists. It does not record what each circuit must achieve, and it does not read the paper's
functional block diagrams. This project adds both:

| Part | What it does | Headline result |
|---|---|---|
| **[Part A](part_a/README.md)**: evidence-grounded design tasks | Turns a paper (PDF) into a design task: objectives, constraints, test conditions, design variables, reported results and explicitly missing information, each linked to a page and a verbatim quote. Qwen2.5-VL proposes claims; deterministic code verifies and assembles them. | Finds 70.1% of 499 human-verified reference values on 27 held-out papers, against 24.8% for RoCktNet's spec extraction; better on all 27 papers. |
| **[Part B](part_b/blocks_and_ports/README.md)**: functional block diagrams | Detects blocks, labels and ports in block diagrams, then traces wires into nets and directed edges ([connectivity module](part_b/wyc-circuit-connectivity/README.md)). | Detector consensus (Vote4) raises pooled port F1 from 54.3% to 65.0% (five folds) and from 34.5% to 44.1% (fixed test split). |

The two parts share JSON schemas (`part_a/schemas/`): the design task refers to the paper's topology figure, which
Part B parses into a block graph.

**Report:** [`report/main.pdf`](report/main.pdf) (IEEE conference format). LaTeX sources are in [`report/`](report);
upload the folder to Overleaf and compile `main.tex`.

## Repository layout

```
.
├── part_a/                       Part A: papers -> design tasks (Vikram Verma)
│   ├── parta/                    pipeline package (parse, probes, table OCR, checks, assembly, evaluation)
│   ├── data/                     corpus manifest, human-verified reference set, frozen protocol, table OCR
│   ├── results/                  evaluation tables, example design tasks, report statistics and figures
│   ├── schemas/                  design_task / block_graph / cis_extended JSON Schemas
│   ├── slurm/                    every cluster job, numbered in run order
│   └── tests/                    unit tests
├── part_b/
│   ├── blocks_and_ports/         block detection, OCR, ports, consensus (Nicholas Tetteh Ofoe)
│   └── wyc-circuit-connectivity/ wires, nets, port attachment, signal direction (Yichang Wu)
└── report/                       LaTeX sources, figures and main.pdf
```

## Requirements

- Python 3.10 to 3.12 (tested with 3.11 on the cluster and 3.12 on Windows).
- **CPU only** is enough for the unit tests, the quick checks, downloading and parsing papers, table OCR, scoring and
  statistics.
- **GPU** is needed to run the vision-language models: Part A used one NVIDIA A100 80 GB (CUDA 12.1) for
  Qwen2.5-VL-7B/32B; Part B trained its detectors on CUDA GPUs. Part A's table stage can also run on a laptop through
  a llama.cpp server (see the Part A README).

Each part has its own dependencies; install them in a separate virtual environment per part.

## Quick start (CPU, a few minutes, no GPU or data downloads)

```bash
git clone https://github.com/like0range/advance-in-dl-final-project.git
cd advance-in-dl-final-project

# Part A: 49 unit tests, report statistics recomputed from saved results, schema validation
cd part_a
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-check.txt
python -m pytest -q tests test_evaluation.py           # 49 passed, 1 skipped
deactivate && cd ..

# Part B: unit tests on synthetic inputs
cd part_b/blocks_and_ports
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests                   # 4 tests OK
cd ../wyc-circuit-connectivity
pip install pytest scipy pyyaml
python -m pytest -q test_auto_direction.py             # 1 passed
```

The Part A README continues with the remaining quick checks (statistics, figures, schema validation) and the full
pipeline on CPU and GPU. The Part B READMEs describe training, evaluation and the replay of saved predictions.

## Data

- **Part A:** 38 papers (15 arXiv, 23 IEEE). `python -m parta.get_papers` downloads the arXiv PDFs and checks each
  against the SHA-256 in the manifest. IEEE PDFs cannot be redistributed; the script lists the DOI and target path of
  each. The human-verified reference set (1,657 items) is included, with evidence quotes removed for IEEE papers.
- **Part B:** diagram images, annotations and checkpoints come from published papers and are supplied separately
  (see the Part B READMEs).

## Team and division of work

- **Vikram Verma:** all of Part A (corpus, reference set, pipeline, evaluation, experiments, code, report Section II).
- **Nicholas Tetteh Ofoe:** Part B blocks, labels and ports (corpus, detectors, port search, OCR, consensus,
  evaluation, graph handoff, report Section III).
- **Yichang Wu:** Part B connectivity and signal direction (wire extraction, nets, port attachment, direction
  inference and their evaluation).

Details are in Section V of the report.
