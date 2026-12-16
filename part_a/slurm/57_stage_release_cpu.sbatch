#!/bin/bash
#SBATCH --job-name=parta-stage-release
#SBATCH --partition=short
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=01:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
# Build a GitHub-ready copy of Part A (allow-list) in /scratch and pack it. Reads the project, writes only to the new
# staging folder. Excluded: every PDF, paper page text/images, figure crops (copyrighted paper content), prepared
# evidence packs (contain paper text and images), zips, .venv, vendor (upstream RoCktNet, referenced by commit), caches,
# untitled notebooks and stray slurm-*.out files.
set -euo pipefail
cd "$HOME/Final_Project_DL/RoCktNet_PartA_Starter"
DST=/scratch/$USER/parta_release_$SLURM_JOB_ID/RoCktNet_PartA
mkdir -p "$DST"
EXC=(--exclude '__pycache__/' --exclude '*.pyc' --exclude '*.pdf' --exclude '*.png' --exclude '*.jpg' --exclude '*.zip'
     --exclude '*.tgz' --exclude '.ipynb_checkpoints/')
# top-level files
rsync -a "${EXC[@]}" part_a.py part_a_grounded_probe*.py audit_pagewise_guards.py merge_pagewise_candidates.py \
  run_pagewise_split.py run_parta_pages.py score_pagewise_dev.py freeze_pagewise.py recover_parta_probe.py \
  fix_parta_prompt.py build_notebooks.py setup_environment.py check_gold_v2.py check_gold_v3.py test_evaluation.py \
  requirements.txt task_schema.json extraction_prompt.txt 00_Setup.ipynb 01_PartA_Experiments.ipynb \
  README.md README_PARTA_V3_DRAFT.md PARTA_PIPELINE_V3.md IMPROVEMENT_LOG.md VERIFICATION.md VERIFICATION_v2.md \
  BASELINE_PROGRESS.md PartA_Pagewise_Development_Report.md "$DST/"
# code folders
for d in parta tests schemas integration slurm verification; do rsync -a "${EXC[@]}" "$d" "$DST/"; done
# data: manifests, gold, verification records, spot-check, frozen protocol (no papers, no prepared evidence, no pages)
mkdir -p "$DST/data"
rsync -a "${EXC[@]}" data/manifest.json data/manifest_v2.json data/manifest_v3.json data/corpus_candidates_v2.json \
  data/reference_fields.csv data/protocol_v3_frozen.json data/protocol_v3_frozen.superseded_*.json "$DST/data/"
for d in gold gold_v2 gold_v3 gold_v3_preverify gold_v3_review gold_v3_spotcheck; do rsync -a "${EXC[@]}" "data/$d" "$DST/data/"; done
rsync -a "${EXC[@]}" --exclude 'pages/' --exclude 'pages_test.tgz' data/gold_v3_verification "$DST/data/"
# results: final held-out runs, their evaluation and report, final dev runs, original RoCktNet baseline (no figure crops)
mkdir -p "$DST/results/v2_eval"
for d in v2_test_f1_7b v2_test_f1_32b v2_heldout_report_heldout_v3_12467684 original_rocktnet_v2 \
         v2_dev_e4d_7b_c2 v2_dev_e4d_32b; do
  rsync -a "${EXC[@]}" --exclude 'figures/' "results/$d" "$DST/results/"
done
rsync -a "${EXC[@]}" results/v2_eval/ "$DST/results/v2_eval/"
cp results/v2_heldout_report_heldout_v3_12467684/per_paper_recall.png "$DST/results/v2_heldout_report_heldout_v3_12467684/"
# logs of the held-out pipeline (execution record)
mkdir -p "$DST/logs"
for j in 12458635 12461065 12461066 12461067 12467684 12482878 12482936; do cp logs/*-$j.out "$DST/logs/" 2>/dev/null || true; done
# .gitignore for the repository
cat > "$DST/.gitignore" <<'GI'
# paper PDFs and anything derived from paper pages (copyright): obtain via data/manifest_v3.json
*.pdf
data/papers*/
data/prepared*/
data/gold_v3_verification/pages/
data/gold_v3_verification/pages_test.tgz
results/original_rocktnet*/**/figures/
# environments, caches, archives
.venv/
vendor/
__pycache__/
*.pyc
*.zip
*.tgz
slurm-*.out
.ipynb_checkpoints/
GI
# checks: nothing forbidden, nothing huge
echo "== forbidden files (must be empty except the report figure):"
find "$DST" -type f \( -iname '*.pdf' -o -iname '*.png' -o -iname '*.jpg' -o -iname '*.zip' -o -iname '*.tgz' \) -print
echo "== files over 20 MB:"
find "$DST" -type f -size +20M -exec ls -la {} \;
echo "== size and counts:"
du -sh "$DST"; find "$DST" -type f | wc -l
du -sh "$DST"/* | sort -h | tail -12
cd "$(dirname "$DST")" && tar czf ../parta_release.tgz RoCktNet_PartA && ls -la ../parta_release.tgz
echo "STAGED $DST"
echo "DONE $(date -Is)"
