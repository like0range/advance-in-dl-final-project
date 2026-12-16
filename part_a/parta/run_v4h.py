"""Run parta.run_v4 under protocol v4-H (bf16 Stage T on the cluster; see parta/freeze_v4h.py).

  python -m parta.run_v4h --split test --exp t1H --model 32b --base results/v2_test_f1_32b

Same arguments and outputs as parta.run_v4 (backend forced to 'hf'); only the held-out freeze check is replaced by
parta.freeze_v4h.check, which exempts the (unused) GGUF hashes and requires backend 'hf'.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parta import freeze_v4, freeze_v4h, run_v4  # noqa: E402

freeze_v4.check = freeze_v4h.check

if __name__ == '__main__':
    if '--backend' not in sys.argv:
        sys.argv += ['--backend', 'hf']
    elif sys.argv[sys.argv.index('--backend') + 1] != 'hf':
        raise SystemExit('run_v4h uses the hf backend only')
    run_v4.main()
