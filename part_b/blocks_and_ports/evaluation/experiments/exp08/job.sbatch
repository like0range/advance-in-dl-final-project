#!/bin/bash
#SBATCH --job-name=rocktnet08
#SBATCH --qos=normal
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:30:00
#SBATCH --output=runs/logs/exp08_%j.log
set -eo pipefail
cd "$SLURM_SUBMIT_DIR"
source setup_env.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONNOUSERSITE=1
export OMP_THREAD_LIMIT=1 TESSERACT_BIN PYTHONUNBUFFERED=1
out=$(mktemp -d "$PWD/runs/exp08-${SLURM_JOB_ID}-XXXXXXXX")
echo "$out"
"$DL_PYTHON" experiments/exp08/evaluate.py "$out"
(
rt="$PWD/runs/exp07c-runtime"
py="$rt/venv/bin/python"
wu="$PWD/../../wyc-circuit-connectivity"
export PYTHONPATH="$rt/deps" PATH="$rt/venv/bin:$rt/deps/bin:$PATH" EASYOCR_MODULE_PATH="$rt/ocr" OMP_NUM_THREADS=4
export TORCH_EXTENSIONS_DIR="$out/build" MPLCONFIGDIR="$out/mpl" MPLBACKEND=Agg MAX_JOBS=2
step="$rt/repo/code/info-extraction-pipeline/step1_component_line_detection.py"
grep -Fq 'np.asarray(ln).reshape(4)' "$step" || { echo 'Missing EXP07C OpenCV fix'; exit 1; }
sha256sum "$step" "$rt/hawp.pth" "$rt/repo/code/info-extraction-pipeline/pipeline_config.yaml" > "$out/runtime.sha256"
sha256sum "$wu"/*.py "$wu"/lib/*/*.py ../circuit_detector_data/annotations/*.json >> "$out/runtime.sha256"
"$py" -c 'import easyocr; easyocr.Reader(["en"],gpu=False,download_enabled=False,verbose=False)'
for m in combined yolo11s; do
 "$py" "$wu/run_connectivity.py" --project "$out/$m/inputs" --repo "$rt/repo" --hawp "$rt/hawp" --checkpoint "$rt/hawp.pth" --output "$out/graphs/$m"
 "$py" "$wu/auto_direction.py" --project "$out/$m/inputs" --results "$out/graphs/$m"
done
)
"$DL_PYTHON" experiments/exp08/graphs.py "$out"
unzip -tq "$out/EXP08_results.zip"
echo "EXP08 complete $out"
