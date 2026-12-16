# Part B evaluation

[Final report](docs/report.md) · [Port results](results/ports.csv) · [Wire review](results/edges.csv)

Run from `part_b/blocks_and_ports/evaluation`. With Python 3.11 or newer, check the published tables without any private inputs.

    python test_results.py

The fixed-split replay uses saved detector outputs. The development table summarizes EXP05B job 2201990. Test tables come from EXP08 job 2206029. The nine EXP09 verdicts are a visual review of those specific predictions. Only two of five diagrams yielded edges. Complete directed reference graphs were unavailable.

## Replay the fixed split

Use a clean checkout on Linux with Bash, unzip, Python 3.11 or 3.12 and English Tesseract 5.5 on PATH. Copy the three archives listed in [inputs.sha256](inputs.sha256) from the private project package into this directory's ignored data/ folder. The dataset and generated detector export live in the parent component. Use a clean checkout to avoid reusing stale exports.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    sha256sum -c inputs.sha256
    bash replay.sh
    python replay_graphs.py

The detector replay runs regression checks, selects settings from the original validation split and writes scores and settings under runs/replay-*/. Tesseract 5.5.0 reproduced the hybrid counts but returned ten correct Combined inset labels versus nine on AICR 5.5.4.

The graph replay independently recomputes extensions from saved Wu traces, verifies both coverage tables and regenerates the original visual audit under runs/graphs-*/EXP09/review.html. The generated ZIP contains only the graph subset. Keep the full input archive. The review script uses fixed decisions keyed to the original cases and cannot evaluate new predictions.

## Optional fresh tracing on AICR

Use the cluster Python with torch 2.7.1, torchvision 0.22.1, SciPy, PyYAML and replay dependencies. Set DL_PYTHON to its absolute path and SLURM_ACCOUNT to your allocation. Run replay.sh first. With Git, network access, compilers and curl, prepare the external runtime once.

    source setup_env.sh
    bash experiments/exp07c/setup.sh
    "$DL_PYTHON" experiments/exp07c/patch_lines.py
    sbatch --account="$SLURM_ACCOUNT" experiments/exp08/job.sbatch

Skip setup on an already patched runtime. The job uses the [team tracer](../../wyc-circuit-connectivity/) and writes runs/exp08-*/EXP08_results.zip. The [setup script](experiments/exp07c/setup.sh) pins the upstream RoCktNet and HAWP revisions. Historical development modules supply functions imported by EXP08. Running their individual entry points may require prior development jobs. For detector training see the [component guide](../README.md).
