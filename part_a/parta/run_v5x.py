"""POST-HOC run: protocol v4-H (bf16 Stage T) with the table-OCR v5 fixes (parta/table_ocr_v5.py).

  python -m parta.run_v5x --split test --exp t2H --model 32b --base results/v2_test_f1_32b --ocr-dir data/table_ocr_v5

The fixes were written AFTER the frozen held-out run, from its error analysis, so this run is reported separately
as post-hoc and never replaces the frozen v4 result. Everything else is checked exactly as in parta.freeze_v4h
(gold v4, base runs, evidence, code, model revisions unchanged); only --ocr-dir data/table_ocr_v5 is allowed in
place of the frozen OCR directory. On the 11 dev papers table_ocr_v5 changes no table (same accepted set and rows).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parta import freeze_v4, freeze_v4h, run_v4  # noqa: E402

POSTHOC_OCR = 'data/table_ocr_v5'


def check(manifest=freeze_v4.MANIFEST, run_config=None, **kw):
    if run_config is not None:
        if run_config.get('ocr_dir') != POSTHOC_OCR:
            raise RuntimeError(f'run_v5x is only for {POSTHOC_OCR}: {run_config}')
        run_config = dict(run_config, ocr_dir=freeze_v4.OCR_DIR)
    return freeze_v4h.check(manifest, run_config=run_config, **kw)


freeze_v4.check = check

if __name__ == '__main__':
    if '--backend' not in sys.argv:
        sys.argv += ['--backend', 'hf']
    run_v4.main()
