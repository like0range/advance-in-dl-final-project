"""Re-run Stage C only (deterministic, CPU, seconds) on the saved model outputs of an existing v2 run.

  python -m parta.reassemble --src results/v2_dev_e3_32b --stage-c v2

Reads <src>/<paper>/<method>/{numeric_candidates.json, descriptive/checked.json, summary.json} and writes
<src>_c2/<paper>/<method>/{design_task.json, validation.json, design_brief.md, summary.json,
descriptive/checked.json} plus <paper>/config.json (source config + stage_c + hashes of the Stage C code).
The source run is read only; the destination must not exist. No model is loaded.
"""
from pathlib import Path
import argparse
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import assemble, export_brief_v2  # noqa: E402

STAGE_C_FILES = ['parta/assemble.py', 'parta/normalize.py', 'parta/names.py', 'parta/export_brief_v2.py',
                 'merge_pagewise_candidates.py', 'audit_pagewise_guards.py', 'schemas/design_task.v2.schema.json']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--src', required=True)
    p.add_argument('--stage-c', default='v2', choices=['v1', 'v2'])
    args = p.parse_args()
    src = ROOT / args.src
    dst = ROOT / (args.src.rstrip('/') + ('_c2' if args.stage_c == 'v2' else '_c1'))
    if dst.exists():
        raise FileExistsError(f'{dst} exists')
    summary = []
    for cfg_path in sorted(src.glob('*/config.json')):
        cfg = a.load_json(cfg_path)
        pid = cfg_path.parent.name
        paper = next(x for x in a.load_json(ROOT / cfg['manifest'])['papers'] if x['paper_id'] == pid)
        out_paper = dst / pid
        out_paper.mkdir(parents=True)
        a.save_json(out_paper / 'config.json', dict(cfg, reassembled_from=args.src, stage_c=args.stage_c,
                                                    stage_c_code_sha256={f: a.digest(ROOT / f) for f in STAGE_C_FILES}))
        for method in cfg['methods']:
            s, o = src / pid / method, out_paper / method
            (o / 'descriptive').mkdir(parents=True)
            facts = a.load_json(s / 'numeric_candidates.json')['facts']
            checked = s / 'descriptive' / 'checked.json'
            rows = a.load_json(checked) if checked.exists() else []
            if checked.exists():
                shutil.copy2(checked, o / 'descriptive' / 'checked.json')
            if (s / 'summary.json').exists():
                shutil.copy2(s / 'summary.json', o / 'summary.json')
            pack = a.load_json(ROOT / cfg.get('evidence_dir', 'data/prepared_v2') / pid / f'{method}.json')
            prov = dict(a.load_json(s / 'design_task.json')['provenance'], stage_c=args.stage_c,
                        reassembled_from=args.src, generated_at=a.utcnow())
            task = assemble.assemble(paper, pack, facts, rows, prov, stage_c=args.stage_c)
            task['source']['title'] = paper.get('title')
            check = assemble.validate(task)
            a.save_json(o / 'design_task.json', task)
            a.save_json(o / 'validation.json', check)
            (o / 'design_brief.md').write_text(export_brief_v2.render(task), encoding='utf-8')
            summary.append({'paper_id': pid, 'method': method, 'schema_valid': check['schema_valid'],
                            'objectives': len(task['objectives']), 'constraints': len(task['constraints']),
                            'renamed': sum(bool(q.get('source_name')) for b in
                                           [task['objectives'], task['constraints'], task['test_conditions'],
                                            *task['reported_results'].values()] for q in b)})
            print(summary[-1])
    a.save_json(dst / 'run_summary.json', summary)
    if not all(r['schema_valid'] for r in summary):
        sys.exit(1)


if __name__ == '__main__':
    main()
