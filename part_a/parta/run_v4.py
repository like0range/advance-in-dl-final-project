"""Part A v4 runner: the frozen v3 pipeline output + Stage T (image-table OCR), structured method only.

  python -m parta.run_v4 --split dev --exp t1 --model 32b --base results/v2_dev_e4d_32b [--no-stage-t] [--only ID ...]

For each paper the Stage N facts (numeric_candidates.json) and Stage D rows (descriptive/checked.json) of the BASE
run are read unchanged (that run must use the frozen v3 final configuration: evidence v2, Stage N v3d, Stage D v3,
Stage C v2). Stage T adds facts from the accepted tables of data/table_ocr_v4/<paper>.json; a table fact whose
value (SI, 1 %) and unit equal those of an existing supported fact is dropped (no duplicates). Stage C (parta.assemble,
stage_c v2) then assembles the design task exactly as in v3. --no-stage-t reproduces the base design tasks (sanity
check). The plain-text control is not changed by v4 (it has no images), so it is not re-run.
Outputs: results/v4_<split>_<exp>_<model>/<paper>/structured/{design_task.json, validation.json, design_brief.md,
summary.json, stage_t/<table>/...}. --split test requires parta.freeze_v4.check().
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import assemble, qwen, stage_t  # noqa: E402
from parta import run_heldout  # noqa: E402,F401  (installs the list-safe brief formatter)
from parta import export_brief_v2  # noqa: E402

PIPELINE_VERSION = 'parta-v4.1'
BASE_CONFIG = {'stage_d_probe': 'v3', 'stage_c': 'v2', 'stage_n_probe': 'v3d'}  # evidence v2 = key absent
CODE_FILES = ['parta/run_v4.py', 'parta/stage_t.py', 'parta/table_ocr_v4.py', 'parta/table_crops_v4.py',
              'parta/llama_local.py', 'parta/prepare_v3.py',
              'parta/assemble.py', 'parta/names.py', 'parta/normalize.py', 'parta/qwen.py', 'parta/export_brief_v2.py',
              'parta/run_heldout.py', 'merge_pagewise_candidates.py', 'audit_pagewise_guards.py', 'part_a.py',
              'schemas/design_task.v2.schema.json']
OCR_DIR = 'data/table_ocr_v4'


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def base_ok(base_cfg):
    bad = {k: base_cfg.get(k) for k, v in BASE_CONFIG.items() if base_cfg.get(k) != v}
    if base_cfg.get('evidence') not in (None, 'v2'):
        bad['evidence'] = base_cfg.get('evidence')
    return bad


def base_values(f):
    try:
        vals, unit = a.numeric_base(f['value'], f.get('unit'))
        return vals, unit
    except Exception:
        return None, None


def duplicate(fact, others):
    v, u = base_values(fact)
    if v is None:
        return False
    for o in others:
        ov, ou = base_values(o)
        if ov is not None and ou == u and len(ov) == len(v) and all(
                abs(x - y) <= 0.01 * max(abs(y), 1e-15) for x, y in zip(v, ov)):
            return True
    return False


class Lazy:
    def __init__(self, key):
        self.key, self._q = key, None

    def generate(self, *args):
        if self._q is None:
            self._q = qwen.Qwen(self.key)
        return self._q.generate(*args)


def run(split, exp, model_key, base, only=None, stage_t_on=True, manifest='data/manifest_v3.json',
        ocr_dir=OCR_DIR, backend='hf'):
    if split == 'test':
        from parta import freeze_v4
        import os
        freeze_v4.check(run_config={'base': base, 'model': model_key, 'stage_t': stage_t_on, 'ocr_dir': ocr_dir,
                                    'backend': backend, 'gguf': os.environ.get('LLAMA_GGUF')})
    papers = [p for p in a.load_json(ROOT / manifest)['papers'] if p['split'] == split
              and (not only or p['paper_id'] in only)]
    root = ROOT / 'results' / f'v4_{split}_{exp}_{model_key}'
    if backend == 'llamacpp':
        from parta import llama_local
        model, runtime = llama_local.LlamaLocal(model_key), llama_local.describe()
    else:
        model, runtime = Lazy(model_key), {'runtime': 'transformers bf16 (parta.qwen)'}
    spec = qwen.model_spec(model_key)
    summary = []
    for paper in papers:
        pid = paper['paper_id']
        bdir = ROOT / base / pid
        bcfg = a.load_json(bdir / 'config.json')
        if bcfg['model']['id'] != spec['id'] or bcfg['split'] != split or base_ok(bcfg):
            raise RuntimeError(f'{bdir}: base run is not the frozen v3 configuration for this model/split: '
                               f'{base_ok(bcfg)} {bcfg["model"]["id"]} {bcfg["split"]}')
        ocr_path = ROOT / ocr_dir / f'{pid}.json'
        inputs = {'base_numeric_candidates': bdir / 'structured/numeric_candidates.json',
                  'base_descriptive': bdir / 'structured/descriptive/checked.json',
                  'base_summary': bdir / 'structured/summary.json',
                  'evidence': ROOT / 'data/prepared_v2' / pid / 'structured.json', 'table_ocr': ocr_path}
        config = {'pipeline_version': PIPELINE_VERSION, 'split': split, 'exp': exp, 'manifest': manifest,
                  'model': spec, 'methods': ['structured'], 'base_run': base, 'base_config_sha256': _sha(bcfg),
                  'stage_t': stage_t.VERSION if stage_t_on else None, 'stage_t_max_new_tokens': stage_t.MAX_NEW,
                  'do_sample': False, 'stage_c': 'v2', 'table_ocr_dir': ocr_dir,
                  'stage_t_backend': backend, 'stage_t_runtime': runtime if stage_t_on else None,
                  'input_sha256': {k: a.digest(v) if v.exists() else 'MISSING' for k, v in inputs.items()},
                  'code_sha256': {f: a.digest(ROOT / f) for f in CODE_FILES}}
        base_dir = root / pid
        cfg_path = base_dir / 'config.json'
        if cfg_path.exists() and a.load_json(cfg_path) != config:
            raise RuntimeError(f'{base_dir} exists with different settings; use a new --exp.')
        out = base_dir / 'structured'
        out.mkdir(parents=True, exist_ok=True)
        a.save_json(cfg_path, config)

        pack = a.load_json(inputs['evidence'])
        facts = a.load_json(inputs['base_numeric_candidates'])['facts']
        rows = a.load_json(inputs['base_descriptive']) if inputs['base_descriptive'].exists() else []
        bsum = a.load_json(inputs['base_summary'])
        t_raw = t_kept = t_dup = 0
        t_log = []
        if stage_t_on and ocr_path.exists():
            supported = [f for f in facts if f.get('status', 'supported') == 'supported']
            for k, table in enumerate(t for t in a.load_json(ocr_path)['tables'] if t['status'] == 'accepted'):
                print('Stage T', pid, table['source_id'], flush=True)
                new, audit, meta = stage_t.run_table(model, table, out / 'stage_t' / table['source_id'])
                t_raw += len(audit)
                pack['sources'].append(stage_t.pseudo_source(table))
                for f in new:
                    if duplicate(f, supported):
                        t_dup += 1
                        continue
                    f['id'] = f't{len(facts) + 1}'
                    facts.append(f)
                    supported.append(f)
                    t_kept += 1
                t_log.append({'table': table['source_id'], 'page': table['page'], 'ref_label': table.get('ref_label'),
                              'claims': len(audit), 'kept': sum(r['result'] == 'kept' for r in audit),
                              'rejected': {r['result']: sum(x['result'] == r['result'] for x in audit)
                                           for r in audit if r['result'] != 'kept'}, **meta})
        provenance = {'pipeline_version': PIPELINE_VERSION, 'model_id': spec['id'], 'model_revision': spec['revision'],
                      'method': 'structured', 'config_sha256': _sha(config), 'generated_at': a.utcnow(),
                      'stage_c': 'v2'}  # base run and Stage T settings: config.json (schema forbids extra keys)
        task = assemble.assemble(paper, pack, facts, rows, provenance, stage_c='v2')
        task['source']['title'] = paper.get('title')
        check = assemble.validate(task)
        a.save_json(out / 'design_task.json', task)
        a.save_json(out / 'validation.json', check)
        (out / 'design_brief.md').write_text(export_brief_v2.render(task), encoding='utf-8')
        # raw / anchored counts for the evaluator's mechanical unsupported rate: base Stage N + Stage T claims
        # (a duplicate table claim was checked and supported, so it counts as anchored)
        s = dict(bsum, raw_claims=bsum['raw_claims'] + t_raw,
                 anchored_before_merge=bsum['anchored_before_merge'] + t_kept + t_dup,
                 stage_t={'claims': t_raw, 'kept_new': t_kept, 'duplicates_of_stage_n': t_dup, 'tables': t_log})
        a.save_json(out / 'summary.json', s)
        if rows:
            (out / 'descriptive').mkdir(exist_ok=True)
            a.save_json(out / 'descriptive' / 'checked.json', rows)
        summary.append({'paper_id': pid, 'schema_valid': check['schema_valid'], 'stage_t_claims': t_raw,
                        'stage_t_new_facts': t_kept, 'stage_t_duplicates': t_dup})
        print(json.dumps(summary[-1]), flush=True)
    a.save_json(root / 'run_summary.json', summary)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--split', required=True, choices=['dev', 'test'])
    p.add_argument('--exp', required=True)
    p.add_argument('--model', required=True, choices=sorted(qwen.MODELS))
    p.add_argument('--base', required=True)
    p.add_argument('--only', nargs='*')
    p.add_argument('--no-stage-t', action='store_true')
    p.add_argument('--ocr-dir', default=OCR_DIR)
    p.add_argument('--backend', choices=['hf', 'llamacpp'], default='hf')
    args = p.parse_args()
    run(args.split, args.exp, args.model, args.base, args.only, not args.no_stage_t,
        ocr_dir=args.ocr_dir, backend=args.backend)


if __name__ == '__main__':
    main()
