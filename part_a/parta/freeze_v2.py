"""Freeze the v2 protocol before any held-out (test) run or evaluation.

  python -m parta.freeze_v2 freeze --reviewer "NAME" [--manifest data/manifest_v2.json]
  python -m parta.freeze_v2 check

freeze writes data/protocol_v2_frozen.json (refuses if it already exists) with SHA-256 of:
  every held-out gold v2 file (each must have annotation_status starting with 'reviewed'),
  the manifest and every held-out PDF, the pipeline + evaluation code, the JSON schemas,
  the pinned model revisions and the evaluation definitions declared in parta.evaluate_v2.
check() recomputes the same and raises if anything changed; parta.run (--split test) and
parta.evaluate_v2 (test runs) call it, mirroring part_a.check_frozen for the v1 protocol.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

FROZEN = ROOT / 'data/protocol_v2_frozen.json'
EXTRA_CODE = ['parta/evaluate_v2.py', 'parta/freeze_v2.py', 'parta/prepare_v2.py', 'part_a.py', 'parta/probe_descriptive_v2.py', 'parta/probe_descriptive_v3.py', 'parta/normalize.py', 'parta/reassemble.py',
              'schemas/block_graph.schema.json', 'schemas/cis_extended.schema.json']


def snapshot(manifest='data/manifest_v2.json'):
    from parta import run, qwen, evaluate_v2
    papers = [p for p in a.load_json(ROOT / manifest)['papers'] if p['split'] == 'test']
    gold, unreviewed, missing = {}, [], []
    for p in papers:
        path = ROOT / 'data/gold_v2' / f"{p['paper_id']}.json"
        if not path.exists():
            missing.append(p['paper_id'])
            continue
        if not str(a.load_json(path).get('annotation_status', '')).startswith('reviewed'):
            unreviewed.append(p['paper_id'])
        gold[p['paper_id']] = a.digest(path)
    models = {}
    for key in qwen.MODELS:
        try:
            models[key] = qwen.model_spec(key)
        except Exception as exc:  # 32b not pinned yet
            models[key] = {'error': str(exc)}
    return {
        'protocol': 'parta-v2', 'manifest': manifest, 'manifest_sha256': a.digest(ROOT / manifest),
        'test_papers': [p['paper_id'] for p in papers],
        'pdf_sha256': {p['paper_id']: a.digest(ROOT / p['pdf']) for p in papers},
        'gold_sha256': gold,
        'code_sha256': {f: a.digest(ROOT / f) for f in sorted(set(run.CODE_FILES + EXTRA_CODE))},
        'models': models,
        'settings': {'stage_n_max_new_tokens': run.N_MAX_NEW, 'stage_d_max_new_tokens': run.D_MAX_NEW,
                     'stage_n_images': run.N_IMAGES, 'stage_d_images': run.D_IMAGES,
                     'min_pixels': qwen.MIN_PIXELS, 'max_pixels': qwen.MAX_PIXELS,
                     'input_token_limit': qwen.INPUT_TOKEN_LIMIT, 'do_sample': False},
        'evaluation_definitions': evaluate_v2.__doc__,
    }, unreviewed, missing


def freeze(reviewer, manifest='data/manifest_v2.json'):
    if FROZEN.exists():
        raise FileExistsError(f'{FROZEN} already exists; a frozen protocol is never overwritten.')
    snap, unreviewed, missing = snapshot(manifest)
    if missing or unreviewed:
        raise RuntimeError(f'Cannot freeze: gold v2 missing for {missing}, not reviewed for {unreviewed}.')
    if not str(reviewer).strip():
        raise ValueError('A reviewer name is required.')
    a.save_json(FROZEN, dict(snap, reviewer=reviewer, frozen_at=a.utcnow()))
    print('frozen ->', FROZEN, '|', len(snap['test_papers']), 'held-out papers')


def check(manifest='data/manifest_v2.json', **_):
    if not FROZEN.exists():
        raise RuntimeError('Held-out v2 runs need data/protocol_v2_frozen.json: review gold v2, then run '
                           'python -m parta.freeze_v2 freeze --reviewer NAME.')
    frozen = a.load_json(FROZEN)
    snap, _, _ = snapshot(frozen['manifest'])
    changed = [k for k in snap if snap[k] != frozen.get(k)]
    if changed:
        raise RuntimeError(f'Protocol changed since freeze: {changed}')
    return frozen


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['freeze', 'check'])
    p.add_argument('--reviewer')
    p.add_argument('--manifest', default='data/manifest_v2.json')
    args = p.parse_args()
    if args.command == 'freeze':
        freeze(args.reviewer, args.manifest)
    else:
        check(args.manifest)
        print('protocol v2 unchanged since freeze')


if __name__ == '__main__':
    main()
