"""v4: conservative merge of equivalent pagewise candidates into a NEW results folder.

Two candidates merge only if they have the same canonical name, role and operator,
the same values after unit normalisation (relative tolerance 1e-6, so a rounded
119 dB never merges with 119.3 dB), and the same normalised conditions or one of
them has empty conditions. The kept record is the one with the more specific
conditions; all evidence is unioned. Nothing is merged across differing roles or
conditions. The source folder is only read. Every merge is logged.
"""
from pathlib import Path
import argparse
import json
import math
import shutil

import part_a as a


def _key(fact):
    values, unit = a.numeric_base(fact['value'], fact.get('unit'))
    return a.canonical_name(fact['name']), fact['role'], fact['operator'], unit, values


def _same_values(x, y):
    return len(x) == len(y) and all(math.isclose(p, q, rel_tol=1e-6, abs_tol=1e-15) for p, q in zip(x, y))


def merge(facts):
    kept, log = [], []
    for fact in facts:
        try:
            name, role, op, unit, values = _key(fact)
        except Exception:
            kept.append(dict(fact, evidence=list(fact['evidence'])))
            continue
        cond = a.normalized_text(fact.get('conditions') or '')
        target = None
        for other in kept:
            try:
                o_name, o_role, o_op, o_unit, o_values = _key(other)
            except Exception:
                continue
            o_cond = a.normalized_text(other.get('conditions') or '')
            if ((name, role, op, unit) == (o_name, o_role, o_op, o_unit) and _same_values(values, o_values)
                    and (cond == o_cond or not cond or not o_cond)):
                target = other
                break
        if target is None:
            kept.append(dict(fact, evidence=list(fact['evidence'])))
            continue
        log.append({'kept': {k: target[k] for k in ['name', 'value', 'unit', 'conditions']},
                    'merged': {k: fact[k] for k in ['name', 'value', 'unit', 'conditions']},
                    'merged_evidence': fact['evidence']})
        if len(a.normalized_text(fact.get('conditions') or '')) > len(a.normalized_text(target.get('conditions') or '')):
            for k in ['name', 'value', 'unit', 'conditions']:
                target[k] = fact[k]
        for ev in fact['evidence']:
            if ev not in target['evidence']:
                target['evidence'].append(ev)
    for index, fact in enumerate(kept, 1):
        fact['id'] = f'f{index}'
    return kept, log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--src', required=True, help='e.g. results/pagewise_dev_v3')
    parser.add_argument('--dst', required=True, help='new folder, e.g. results/pagewise_dev_v4')
    args = parser.parse_args()
    src, dst = (a.ROOT / args.src).resolve(), (a.ROOT / args.dst).resolve()
    if not src.is_dir():
        raise FileNotFoundError(src)
    if dst.exists():
        raise RuntimeError(f'{dst} exists; choose a new folder.')
    if not str(src.name).startswith('pagewise_dev_') and src.name != 'pagewise_development_v1':
        raise ValueError('Development folders only.')
    rows = []
    for cand in sorted(src.glob('*/*/numeric_candidates.json')):
        rel = cand.parent.relative_to(src)
        out = dst / rel
        out.mkdir(parents=True)
        task = a.load_json(cand)
        facts, log = merge(task['facts'])
        a.save_json(out / 'numeric_candidates.json', dict(task, facts=facts))
        a.save_json(out / 'merge_log.json', {'source': str(cand.relative_to(a.ROOT)),
                                              'source_sha256': a.digest(cand), 'merges': log})
        summary = a.load_json(cand.parent / 'summary.json') if (cand.parent / 'summary.json').exists() else {}
        summary.update(v4_merges=len(log), unique_after_v4_merge=len(facts))
        a.save_json(out / 'summary.json', summary)
        rows.append({'paper_method': str(rel), 'before': len(task['facts']), 'after': len(facts), 'merges': len(log)})
    shutil.copy2(__file__, dst / 'merge_script_snapshot.py')
    a.save_json(dst / 'run_summary.json', rows)
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
