"""Freeze the v4 protocol (gold v4 = human-verified reference set; pipeline = frozen v3 outputs + Stage T).

  python -m parta.freeze_v4 freeze --reviewer "NAME"
  python -m parta.freeze_v4 check

freeze writes data/protocol_v4_frozen.json (refuses if it exists) with SHA-256 of: every held-out gold v4 file
(annotation_status must be 'human_verified'), the manifest and held-out PDFs, the held-out table-OCR files
(data/table_ocr_v4) and evidence packs, the reused held-out v3 outputs (Stage N numeric_candidates.json, Stage D
checked.json, summary.json of results/v2_test_f1_{7b,32b}/<paper>/structured), all v4 pipeline and evaluation code,
the pinned model revisions and FINAL_CONFIG (chosen on the 11 dev papers, IMPROVEMENT_LOG.md). check() recomputes
everything and raises on any change; parta.run_v4 --split test and parta.evaluate_v4 call it.
The v3 protocol (data/protocol_v3_frozen.json) is not touched.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

FROZEN = ROOT / 'data/protocol_v4_frozen.json'
MANIFEST = 'data/manifest_v3.json'
GOLD = 'data/gold_v4'
BASES = {'7b': 'results/v2_test_f1_7b', '32b': 'results/v2_test_f1_32b'}
OCR_DIR = 'data/table_ocr_v4b'
# Explorer GPUs were down Dec 12-16 2026: Stage T runs on the laptop with llama.cpp (Vulkan) and quantised GGUF
# weights of the same Qwen2.5-VL models (the base Stage N/D outputs are the frozen bf16 cluster runs).
LLM_DIR = ROOT.parent / 'llm'
GGUF = {'7b': 'Qwen2.5-VL-7B-Instruct-Q8_0.gguf', '32b': 'Qwen2.5-VL-32B-Instruct-IQ3_XS.gguf'}
MMPROJ = {'7b': 'mmproj-7B-f16.gguf', '32b': 'mmproj-32B-f16.gguf'}
# Set from the dev decision (IMPROVEMENT_LOG.md, 2026-12-12). stage_t False would mean "v3 outputs, gold v4".
FINAL_CONFIG = {'stage_t': True, 'table_ocr': 'table_ocr_v4.3', 'stage_t_version': 'stage_t_v1.1', 'stage_c': 'v2',
                'bases': BASES, 'models': ['7b', '32b'], 'ocr_dir': OCR_DIR, 'backend': 'llamacpp',
                'gguf': GGUF, 'mmproj': MMPROJ}
EXTRA_CODE = ['parta/freeze_v4.py', 'parta/evaluate_v4.py', 'parta/evaluate_v2.py', 'parta/run_v4.py',
              'parta/stage_t.py', 'parta/table_ocr_v4.py', 'parta/table_crops_v4.py', 'parta/llama_local.py',
              'parta/prepare_v3.py', 'parta/assemble.py',
              'parta/names.py', 'parta/normalize.py', 'parta/qwen.py', 'parta/export_brief_v2.py',
              'parta/run_heldout.py', 'merge_pagewise_candidates.py', 'audit_pagewise_guards.py', 'part_a.py',
              'schemas/design_task.v2.schema.json']


def snapshot(manifest=MANIFEST):
    from parta import qwen, evaluate_v2, stage_t, table_ocr_v4, table_crops_v4
    papers = [p for p in a.load_json(ROOT / manifest)['papers'] if p['split'] == 'test']
    gold, unreviewed, missing = {}, [], []
    for p in papers:
        path = ROOT / GOLD / f"{p['paper_id']}.json"
        if not path.exists():
            missing.append(p['paper_id'])
            continue
        if a.load_json(path).get('annotation_status') != 'human_verified':
            unreviewed.append(p['paper_id'])
        gold[p['paper_id']] = a.digest(path)

    def dig(path):
        return a.digest(path) if path.exists() else 'MISSING'
    inputs = {}
    for p in papers:
        pid = p['paper_id']
        inputs[f'{pid}/table_ocr'] = dig(ROOT / OCR_DIR / f'{pid}.json')
        for img in sorted((ROOT / OCR_DIR / 'crops' / pid).glob('*.png')):
            inputs[f'{pid}/crop/{img.name}'] = a.digest(img)
        inputs[f'{pid}/evidence'] = dig(ROOT / 'data/prepared_v2' / pid / 'structured.json')
        for key, base in BASES.items():
            for f in ('numeric_candidates.json', 'descriptive/checked.json', 'summary.json'):
                inputs[f'{pid}/{key}/{f}'] = dig(ROOT / base / pid / 'structured' / f)
    models = {}
    for key in qwen.MODELS:
        try:
            models[key] = qwen.model_spec(key)
        except Exception as exc:
            models[key] = {'error': str(exc)}
    return {
        'protocol': 'parta-v4', 'manifest': manifest, 'manifest_sha256': a.digest(ROOT / manifest),
        'gold_dir': GOLD, 'final_config': FINAL_CONFIG, 'test_papers': [p['paper_id'] for p in papers],
        'pdf_sha256': {p['paper_id']: a.digest(ROOT / p['pdf']) for p in papers},
        'gold_sha256': gold, 'input_sha256': inputs,
        'code_sha256': {f: a.digest(ROOT / f) for f in sorted(set(EXTRA_CODE))},
        'models': models, 'gguf_sha256': {f: dig(LLM_DIR / f) for f in sorted(set(GGUF.values()) | set(MMPROJ.values()))},
        'stage_t_instructions': stage_t.INSTRUCTIONS, 'stage_t_max_new': stage_t.MAX_NEW,
        'table_ocr_rules': {'analyse': table_ocr_v4.VERSION, 'crops': table_crops_v4.VERSION, 'zoom': table_crops_v4.ZOOM,
                            'text_layer_skip': 'not applied (v4.3)'},
        'evaluation_definitions': evaluate_v2.__doc__,
    }, unreviewed, missing


def freeze(reviewer, manifest=MANIFEST):
    if FROZEN.exists():
        raise FileExistsError(f'{FROZEN} already exists; a frozen protocol is never overwritten.')
    snap, unreviewed, missing = snapshot(manifest)
    bad = [k for k, v in snap['input_sha256'].items() if v == 'MISSING' and not k.endswith('descriptive/checked.json')]
    if missing or unreviewed or bad:
        raise RuntimeError(f'Cannot freeze: gold v4 missing {missing}, not human_verified {unreviewed}, inputs missing {bad}')
    if not str(reviewer).strip():
        raise ValueError('A reviewer name is required.')
    a.save_json(FROZEN, dict(snap, reviewer=reviewer, frozen_at=a.utcnow()))
    print('frozen ->', FROZEN, '|', len(snap['test_papers']), 'held-out papers')


def check(manifest=MANIFEST, run_config=None, **_):
    if not FROZEN.exists():
        raise RuntimeError('Held-out v4 runs need data/protocol_v4_frozen.json (python -m parta.freeze_v4 freeze).')
    frozen = a.load_json(FROZEN)
    snap, _, _ = snapshot(frozen['manifest'])
    changed = [k for k in snap if snap[k] != frozen.get(k)]
    if changed:
        raise RuntimeError(f'Protocol v4 changed since freeze: {changed}')
    if run_config is not None:
        if run_config.get('stage_t') != FINAL_CONFIG['stage_t'] or \
                run_config.get('base') != BASES.get(run_config.get('model')) or \
                run_config.get('ocr_dir') != OCR_DIR or run_config.get('backend') != FINAL_CONFIG['backend'] or \
                Path(str(run_config.get('gguf') or '')).name != GGUF.get(run_config.get('model')):
            raise RuntimeError(f'Held-out run differs from the frozen v4 configuration: {run_config}')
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
        print('protocol v4 unchanged since freeze')


if __name__ == '__main__':
    main()
