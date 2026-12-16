"""Freeze the v3 protocol (v3 corpus, gold v3, final pipeline) before any held-out (test) run or evaluation.

  python -m parta.freeze_v3 freeze --reviewer "NAME"
  python -m parta.freeze_v3 check

Same rules as parta.freeze_v2, for data/manifest_v3.json and data/gold_v3. freeze writes
data/protocol_v3_frozen.json (refuses if it exists) with SHA-256 of: every held-out gold v3 file (each must have
annotation_status starting with 'reviewed'), the manifest and every held-out PDF, the held-out evidence packs of
the final configuration, the pipeline + evaluation code, the JSON schemas, the pinned model revisions, the
generation settings, the evaluation definitions in parta.evaluate_v2, and FINAL_CONFIG (the pipeline chosen on
the dev papers). check() recomputes everything and raises if anything changed; parta.run (--split test) and
parta.evaluate_v2 (test runs) call it for a v3 manifest. The v2 protocol (parta.freeze_v2) is unchanged.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

FROZEN = ROOT / 'data/protocol_v3_frozen.json'
MANIFEST = 'data/manifest_v3.json'
GOLD = 'data/gold_v3'
# Chosen on the 11 dev papers (IMPROVEMENT_LOG.md); the held-out runs must use exactly this.
FINAL_CONFIG = {'evidence': 'v2', 'n_probe': 'v3d', 'd_probe': 'v3', 'stage_c': 'v2',
                'methods': ['plain', 'structured'], 'models': ['7b', '32b']}
EXTRA_CODE = ['parta/evaluate_v2.py', 'parta/freeze_v3.py', 'parta/prepare_v2.py', 'parta/prepare_v3.py',
              'parta/build_manifest_v3.py', 'part_a.py', 'parta/probe_descriptive_v2.py',
              'parta/probe_descriptive_v3.py', 'parta/probe_numeric_v3c.py', 'parta/probe_numeric_v3d.py',
              'parta/normalize.py', 'parta/reassemble.py', 'parta/recheck.py',
              'schemas/block_graph.schema.json', 'schemas/cis_extended.schema.json']


def snapshot(manifest=MANIFEST):
    from parta import run, qwen, evaluate_v2
    papers = [p for p in a.load_json(ROOT / manifest)['papers'] if p['split'] == 'test']
    gold, unreviewed, missing = {}, [], []
    for p in papers:
        path = ROOT / GOLD / f"{p['paper_id']}.json"
        if not path.exists():
            missing.append(p['paper_id'])
            continue
        if not str(a.load_json(path).get('annotation_status', '')).startswith('reviewed'):
            unreviewed.append(p['paper_id'])
        gold[p['paper_id']] = a.digest(path)
    evid = run.EVIDENCE[FINAL_CONFIG['evidence']]
    packs = {}
    for p in papers:
        for m in FINAL_CONFIG['methods']:
            path = ROOT / evid / p['paper_id'] / f'{m}.json'
            packs[f"{p['paper_id']}/{m}"] = a.digest(path) if path.exists() else 'MISSING'
    models = {}
    for key in qwen.MODELS:
        try:
            models[key] = qwen.model_spec(key)
        except Exception as exc:
            models[key] = {'error': str(exc)}
    return {
        'protocol': 'parta-v3', 'manifest': manifest, 'manifest_sha256': a.digest(ROOT / manifest),
        'gold_dir': GOLD, 'final_config': FINAL_CONFIG,
        'test_papers': [p['paper_id'] for p in papers],
        'pdf_sha256': {p['paper_id']: a.digest(ROOT / p['pdf']) for p in papers},
        'gold_sha256': gold,
        'evidence_sha256': packs,
        'code_sha256': {f: a.digest(ROOT / f) for f in sorted(set(run.CODE_FILES + EXTRA_CODE))},
        'models': models,
        'settings': {'stage_n_max_new_tokens': run.N_MAX_NEW, 'stage_d_max_new_tokens': run.D_MAX_NEW,
                     'stage_n_images': run.N_IMAGES, 'stage_d_images': run.D_IMAGES,
                     'min_pixels': qwen.MIN_PIXELS, 'max_pixels': qwen.MAX_PIXELS,
                     'input_token_limit': qwen.INPUT_TOKEN_LIMIT, 'do_sample': False},
        'evaluation_definitions': evaluate_v2.__doc__,
    }, unreviewed, missing


def freeze(reviewer, manifest=MANIFEST):
    if FROZEN.exists():
        raise FileExistsError(f'{FROZEN} already exists; a frozen protocol is never overwritten.')
    snap, unreviewed, missing = snapshot(manifest)
    bad_packs = [k for k, v in snap['evidence_sha256'].items() if v == 'MISSING']
    if missing or unreviewed or bad_packs:
        raise RuntimeError(f'Cannot freeze: gold v3 missing for {missing}, not reviewed for {unreviewed}, '
                           f'evidence packs missing for {bad_packs}.')
    if not str(reviewer).strip():
        raise ValueError('A reviewer name is required.')
    a.save_json(FROZEN, dict(snap, reviewer=reviewer, frozen_at=a.utcnow()))
    print('frozen ->', FROZEN, '|', len(snap['test_papers']), 'held-out papers')


def check(manifest=MANIFEST, model_key=None, exp=None, run_config=None, **_):
    """Raise unless the frozen v3 protocol is unchanged (and, if given, the run uses FINAL_CONFIG)."""
    if not FROZEN.exists():
        raise RuntimeError('Held-out v3 runs need data/protocol_v3_frozen.json: review gold v3, then run '
                           'python -m parta.freeze_v3 freeze --reviewer NAME.')
    frozen = a.load_json(FROZEN)
    snap, _, _ = snapshot(frozen['manifest'])
    changed = [k for k in snap if snap[k] != frozen.get(k)]
    if changed:
        raise RuntimeError(f'Protocol changed since freeze: {changed}')
    if run_config is not None:
        diff = {k: (run_config.get(k), v) for k, v in FINAL_CONFIG.items()
                if k in run_config and run_config.get(k) != v}
        if diff:
            raise RuntimeError(f'Held-out run differs from the frozen final configuration: {diff}')
    return frozen


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['freeze', 'check'])
    p.add_argument('--reviewer')
    args = p.parse_args()
    if args.command == 'freeze':
        freeze(args.reviewer)
    else:
        check()
        print('protocol v3 unchanged since freeze')


if __name__ == '__main__':
    main()
