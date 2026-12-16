export PROJECT_ROOT="$PWD"
export PIPELINE="$PWD/.."
export DL_PYTHON="${DL_PYTHON:-$(command -v python3)}"
export TESSERACT_BIN="${TESSERACT_BIN:-$(command -v tesseract)}"
export OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$PIPELINE${PYTHONPATH:+:$PYTHONPATH}"
