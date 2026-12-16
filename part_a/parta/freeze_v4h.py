"""Protocol v4-H: the frozen v4 protocol with Stage T on full-precision (bf16, transformers) weights.

  python -m parta.freeze_v4h check

Why: Explorer GPUs were down Dec 12-16 2026, so the frozen v4 held-out Stage T ran on a laptop with quantised GGUF
weights (32B IQ3_XS, 7B Q8_0). The cluster is back, so Stage T is repeated with the bf16 weights that produced the
frozen Stage N/D base runs. This is a replication of the frozen protocol with ONE declared substitution (the Stage T
backend); it is not a new tuning step and it does not replace the frozen v4 result.

check() recomputes the v4 snapshot (parta.freeze_v4.snapshot) and requires every frozen hash to be unchanged
(gold v4, manifest, PDFs, table-OCR files and crops, evidence packs, base runs, code, model revisions, Stage T
instructions, evaluation definitions). Only 'gguf_sha256' is exempt (the GGUF files are not on the cluster and are not
used). The run configuration must match FINAL_CONFIG except backend == 'hf'.
parta/freeze_v4.py and data/protocol_v4_frozen.json are not modified.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import freeze_v4  # noqa: E402

EXEMPT = {'gguf_sha256'}
BACKEND = 'hf'


def check(manifest=freeze_v4.MANIFEST, run_config=None, **_):
    frozen = a.load_json(freeze_v4.FROZEN)
    snap, _, _ = freeze_v4.snapshot(frozen['manifest'])
    changed = [k for k in snap if k not in EXEMPT and snap[k] != frozen.get(k)]
    if changed:
        detail = {}
        for k in changed:
            if isinstance(snap[k], dict) and isinstance(frozen.get(k), dict):
                detail[k] = sorted(x for x in set(snap[k]) | set(frozen[k]) if snap[k].get(x) != frozen[k].get(x))[:10]
        raise RuntimeError(f'Protocol v4 changed since freeze: {changed} {detail}')
    if run_config is not None:
        fc = freeze_v4.FINAL_CONFIG
        if run_config.get('stage_t') != fc['stage_t'] or \
                run_config.get('base') != freeze_v4.BASES.get(run_config.get('model')) or \
                run_config.get('ocr_dir') != freeze_v4.OCR_DIR or run_config.get('backend') != BACKEND:
            raise RuntimeError(f'Held-out run differs from protocol v4-H: {run_config}')
    return frozen


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['check'])
    p.parse_args()
    check()
    print('protocol v4 unchanged since freeze (gguf hashes exempt); v4-H backend = hf')


if __name__ == '__main__':
    main()
