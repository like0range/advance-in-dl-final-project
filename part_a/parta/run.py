"""Part A v2 end-to-end runner: Stage N (pagewise numeric claims, probe v3b) + Stage D (descriptive
fields) + Stage C (deterministic assembly, validation, design brief).

  python -m parta.run --split dev --exp e1 --model 7b [--methods plain structured] [--only ID ...]

Outputs: results/v2_<split>_<exp>_<model>/<paper_id>/<method>/{pages/, descriptive/, design_task.json,
validation.json, design_brief.md}. Resumable: finished page/stage states are reused, so a job that
hits the time limit can simply be resubmitted. A folder created with different settings is refused.
--split test refuses to run unless parta.freeze_v2.check() passes (reviewed gold v2 + frozen code);
for data/manifest_v3.json it is parta.freeze_v3.check() (reviewed gold v3, frozen code + final configuration).
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
import part_a_grounded_probe_v3b as probe  # noqa: E402
import run_pagewise_split as rps  # noqa: E402
from run_parta_pages import _aggregate  # noqa: E402
from parta import assemble, export_brief_v2, probe_descriptive, probe_descriptive_v2, probe_descriptive_v3, qwen  # noqa: E402,E501
from parta import probe_numeric_v3c, probe_numeric_v3d, probe_numeric_v4  # noqa: E402

D_PROBES = {"v1": probe_descriptive, "v2": probe_descriptive_v2, "v3": probe_descriptive_v3}
D_PROBE_FILES = {"v1": [], "v2": ["parta/probe_descriptive_v2.py"],
                 "v3": ["parta/probe_descriptive_v2.py", "parta/probe_descriptive_v3.py"]}
N_PROBES = {"v3b": probe, "v3c": probe_numeric_v3c, "v3d": probe_numeric_v3d, "v4": probe_numeric_v4}
N_PROBE_FILES = {"v3b": [], "v3c": ["parta/probe_numeric_v3c.py"],
                 "v3d": ["parta/probe_numeric_v3c.py", "parta/probe_numeric_v3d.py"],
                 "v4": ["parta/probe_numeric_v3c.py", "parta/probe_numeric_v3d.py", "parta/probe_numeric_v4.py"]}
# v3 = v2 + table-image OCR (first prepare_v3 run); v3b = v3 + OCR decimal-comma fix (current parta.prepare_v3)
EVIDENCE = {"v2": "data/prepared_v2", "v3": "data/prepared_v3", "v3b": "data/prepared_v3b"}
EVIDENCE_FILES = {"v2": [], "v3": ["parta/prepare_v3.py"], "v3b": ["parta/prepare_v3.py"]}

PIPELINE_VERSION = 'parta-v2.0'
N_MAX_NEW, D_MAX_NEW, N_IMAGES, D_IMAGES = 4096, 2048, 2, 2
CODE_FILES = ['part_a_grounded_probe.py', 'part_a_grounded_probe_v3.py', 'part_a_grounded_probe_v3b.py',
              'part_a_grounded_probe_v2.py', 'audit_pagewise_guards.py', 'merge_pagewise_candidates.py',
              'run_pagewise_split.py', 'run_parta_pages.py', 'parta/run.py', 'parta/probe_descriptive.py',
              'parta/assemble.py', 'parta/names.py', 'parta/qwen.py', 'parta/export_brief_v2.py',
              'schemas/design_task.v2.schema.json']


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


class Runner:
    def __init__(self, model_key):
        self.model_key, self._q = model_key, None

    @property
    def q(self):
        if self._q is None:
            self._q = qwen.Qwen(self.model_key)
        return self._q


def stage_numeric(runner, pid, method, pack, base):
    pages = list(range(1, pack['included_pages'] + 1))
    for page in pages:
        out = base / method / 'pages' / f'page_{page}'
        out.mkdir(parents=True, exist_ok=True)
        page_pack = {'paper_id': pid, 'sources': [s for s in pack['sources'] if s['page'] == page]}
        state = out / 'state.json'
        if state.exists() and a.load_json(state)['status'] in ('finished', 'parse_failed'):
            continue
        meta = {'method': method, 'page': page}
        if (out / 'raw_response.txt').exists():
            rps.finish(probe, (out / 'raw_response.txt').read_text(encoding='utf-8'), page_pack, out,
                       dict(meta, origin='recovered_saved_response'))
            continue
        if not page_pack['sources']:
            a.save_json(state, dict(meta, status='parse_failed', error='no sources on page'))
            continue
        a.save_json(state, dict(meta, status='running', started_at=a.utcnow()))
        content = [{'type': 'text', 'text': f'Actual circuit ID: {pid}\nPDF page: {page}\nPAGE EVIDENCE\n'
                    + a.render_evidence(page_pack)}]
        images = a.choose_images(page_pack, N_IMAGES) if method == 'structured' else []
        content += [{'type': 'image', 'image': str(ROOT / s['image_path'])} for s in images]
        print('Stage N', pid, method, 'page', page, flush=True)
        raw, gen = runner.q.generate(probe.INSTRUCTIONS, content, N_MAX_NEW)
        if raw is None:
            a.save_json(state, dict(meta, status='parse_failed', **gen))
            continue
        (out / 'raw_response.txt').write_text(raw, encoding='utf-8')
        rps.finish(probe, raw, page_pack, out, dict(meta, origin='new_inference', finished_at=a.utcnow(),
                                                     image_source_ids=[s['source_id'] for s in images], **gen))
    return pages


def stage_descriptive(runner, pid, method, pack, base, pd=probe_descriptive):
    out = base / method / 'descriptive'
    out.mkdir(parents=True, exist_ok=True)
    state_path = out / 'state.json'
    context = pd.build_context(pack, method)
    if state_path.exists() and a.load_json(state_path)['status'] in ('finished', 'parse_failed'):
        return a.load_json(out / 'checked.json') if (out / 'checked.json').exists() else []
    raw_path, gen = out / 'raw_response.txt', {}
    if raw_path.exists():
        raw = raw_path.read_text(encoding='utf-8')
    else:
        content = [{'type': 'text', 'text': f'Circuit ID: {pid}\nEVIDENCE\n' + pd.render(context)}]
        images = a.choose_images(pack, D_IMAGES) if method == 'structured' else []
        content += [{'type': 'image', 'image': str(ROOT / s['image_path'])} for s in images]
        a.save_json(state_path, {'status': 'running', 'started_at': a.utcnow()})
        print('Stage D', pid, method, flush=True)
        raw, gen = runner.q.generate(pd.INSTRUCTIONS, content, D_MAX_NEW)
        if raw is None:
            a.save_json(state_path, {'status': 'parse_failed', **gen})
            return []
        raw_path.write_text(raw, encoding='utf-8')
        gen['image_source_ids'] = [s['source_id'] for s in images]
    a.save_json(out / 'context_source_ids.json', [s['source_id'] for s in context['sources']])
    try:
        rows = pd.check_items(pd.parse_items(raw), context, pack)
        a.save_json(out / 'checked.json', rows)
        a.save_json(state_path, {'status': 'finished', 'items': len(rows),
                                 'supported': sum(pd.supported(r) for r in rows), **gen})
        return rows
    except Exception as exc:
        a.save_json(state_path, {'status': 'parse_failed', 'error': str(exc), **gen})
        return []


def run(manifest, split, exp, model_key, methods, only=None, d_probe="v1", stage_c="v1", evidence="v2", n_probe="v3b"):
    global probe
    probe = N_PROBES[n_probe]
    evid = EVIDENCE[evidence]
    if split == 'test':
        if 'manifest_v3' in manifest:  # v3 corpus: frozen v3 protocol + the frozen final configuration
            from parta import freeze_v3
            freeze_v3.check(manifest=manifest, model_key=model_key, exp=exp,
                            run_config={'evidence': evidence, 'n_probe': n_probe, 'd_probe': d_probe,
                                        'stage_c': stage_c})
        else:
            from parta import freeze_v2  # created at the freeze step; absent until then
            freeze_v2.check(manifest=manifest, model_key=model_key, exp=exp)
    papers = [p for p in a.load_json(ROOT / manifest)['papers']
              if p['split'] == split and (not only or p['paper_id'] in only)]
    if not papers:
        raise ValueError('No papers selected')
    spec = qwen.model_spec(model_key)
    root = ROOT / 'results' / f'v2_{split}_{exp}_{model_key}'
    runner = Runner(model_key)
    summary = []
    for paper in papers:
        pid = paper['paper_id']
        base = root / pid
        packs = {m: a.load_json(ROOT / evid / pid / f"{m}.json") for m in methods}
        config = {'pipeline_version': PIPELINE_VERSION, 'split': split, 'exp': exp, 'manifest': manifest,
                  'model': spec, 'methods': list(methods), **({"stage_d_probe": d_probe} if d_probe != "v1" else {}),
                  **({"stage_c": stage_c} if stage_c != "v1" else {}),
                  **({"evidence": evidence, "evidence_dir": evid} if evidence != "v2" else {}),
                  **({"stage_n_probe": n_probe} if n_probe != "v3b" else {}),
                  'settings': {'stage_n_max_new_tokens': N_MAX_NEW, 'stage_d_max_new_tokens': D_MAX_NEW,
                               'stage_n_images': N_IMAGES, 'stage_d_images': D_IMAGES, 'seed': 42, 'do_sample': False,
                               'min_pixels': qwen.MIN_PIXELS, 'max_pixels': qwen.MAX_PIXELS,
                               'input_token_limit': qwen.INPUT_TOKEN_LIMIT},
                  'code_sha256': {f: a.digest(ROOT / f) for f in CODE_FILES + D_PROBE_FILES[d_probe] +
                                  (["parta/normalize.py"] if stage_c == "v2" else []) +
                                  N_PROBE_FILES[n_probe] + EVIDENCE_FILES[evidence]},
                  "evidence_sha256": {m: a.digest(ROOT / evid / pid / f"{m}.json") for m in methods},
                  'pdf_sha256': paper['sha256']}
        cfg_path = base / 'config.json'
        if cfg_path.exists() and a.load_json(cfg_path) != config:
            raise RuntimeError(f'{base} exists with different settings; use a new --exp.')
        base.mkdir(parents=True, exist_ok=True)
        a.save_json(cfg_path, config)
        for method in methods:
            pack = packs[method]
            pages = stage_numeric(runner, pid, method, pack, base)
            rows = stage_descriptive(runner, pid, method, pack, base, D_PROBES[d_probe])
            _aggregate(a, probe, pid, [method], pages, base)
            facts = a.load_json(base / method / 'numeric_candidates.json')['facts']
            provenance = {'pipeline_version': PIPELINE_VERSION, 'model_id': spec['id'],
                          'model_revision': spec['revision'], 'method': method,
                          "config_sha256": _sha(config), "generated_at": a.utcnow(), "stage_c": stage_c}
            task = assemble.assemble(paper, pack, facts, rows, provenance, stage_c=stage_c)
            task['source']['title'] = paper.get('title')
            check = assemble.validate(task)
            a.save_json(base / method / 'design_task.json', task)
            a.save_json(base / method / 'validation.json', check)
            (base / method / 'design_brief.md').write_text(export_brief_v2.render(task), encoding='utf-8')
            summary.append({'paper_id': pid, 'method': method, 'schema_valid': check['schema_valid'],
                            'objectives': len(task['objectives']), 'constraints': len(task['constraints']),
                            'reported': sum(len(v) for v in task['reported_results'].values()),
                            'test_conditions': len(task['test_conditions']),
                            'design_variables': len(task['design_variables']),
                            'missing_items': len(task['missing_information'])})
            print(json.dumps(summary[-1]), flush=True)
    a.save_json(root / 'run_summary.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--manifest', default='data/manifest.json')
    parser.add_argument('--split', required=True, choices=['dev', 'test'])
    parser.add_argument('--exp', required=True)
    parser.add_argument('--model', default='7b', choices=sorted(qwen.MODELS))
    parser.add_argument('--methods', nargs='+', default=['plain', 'structured'], choices=['plain', 'structured'])
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--d-probe', default='v1', choices=sorted(D_PROBES), help='Stage D probe version')
    parser.add_argument("--stage-c", default="v1", choices=["v1", "v2"], help="Stage C version (v2 = parta.normalize)")
    parser.add_argument("--evidence", default="v2", choices=sorted(EVIDENCE), help="evidence packs (v3 adds table OCR)")
    parser.add_argument("--n-probe", default="v3b", choices=sorted(N_PROBES), help="Stage N probe (v3c: OCR-row anchoring)")
    args = parser.parse_args()
    run(args.manifest, args.split, args.exp, args.model, args.methods, args.only, args.d_probe, args.stage_c, args.evidence, args.n_probe)


if __name__ == '__main__':
    main()
