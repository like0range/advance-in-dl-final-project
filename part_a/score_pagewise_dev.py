"""Score pagewise DEV candidates against the draft dev references (development use only).

Reuses part_a's core-field matching (name, role, operator, unit-normalised value,
condition patterns, evidence page; bipartite matching, no duplicate credit) and
audit_pagewise_guards.review_flags. Writes new files only, under
results/pagewise_dev_scores/<label>_*.csv. Scores use DRAFT references (14 facts on
2 dev papers) and are not evidence about held-out performance.
"""
from pathlib import Path
import argparse
import json
import sys

import part_a as a
from audit_pagewise_guards import review_flags

OUT = a.ROOT / 'results/pagewise_dev_scores'
METHODS = ['plain', 'structured']


def score(run_dir, label):
    run_dir = (a.ROOT / run_dir).resolve()
    targets = [OUT / f'{label}_{kind}.csv' for kind in ['summary', 'per_paper', 'matching_audit']]
    if any(t.exists() for t in targets):
        raise RuntimeError(f'Scores for label {label!r} already exist; choose a new label.')
    rows, audit = [], []
    for paper in a.papers('dev'):
        pid = paper['paper_id']
        ref = a.load_json(a.ROOT / 'data/gold' / (pid + '.json'))
        for method in METHODS:
            base = run_dir / pid / method
            cand_path = base / 'numeric_candidates.json'
            if not cand_path.exists():
                raise FileNotFoundError(f'{cand_path} missing: every dev paper/method must be scored')
            facts = a.load_json(cand_path)['facts']
            summ = a.load_json(base / 'summary.json') if (base / 'summary.json').exists() else {}
            in_scope = [f for f in facts if a.canonical_name(f.get('name', '')) in ref['scope_names']]
            matching = a.maximum_matching(in_scope, ref['facts'])
            m = a.metrics(len(matching), len(in_scope) - len(matching), len(ref['facts']) - len(matching))
            warned = sum(bool(review_flags(f)) for f in facts)
            rows.append({'label': label, 'paper_id': pid, 'method': method, **m,
                         'candidates_total': len(facts), 'candidates_in_scope': len(in_scope),
                         'gold_facts': len(ref['facts']), 'failed_pages': summ.get('failed_pages'),
                         'raw_claims': summ.get('raw_claims'), 'flagged_claims': summ.get('flagged_claims'),
                         'candidates_with_guard_warnings': warned})
            for i, f in enumerate(in_scope):
                j = matching.get(i)
                reasons = sorted({a.match_fact(f, g)[1] for g in ref['facts']
                                  if g['name'] == a.canonical_name(f.get('name'))}) if j is None else []
                audit.append({'paper_id': pid, 'method': method, 'result': 'TP' if j is not None else 'FP',
                              'gold_id': ref['facts'][j]['gold_id'] if j is not None else '',
                              'prediction': json.dumps(f, ensure_ascii=False),
                              'mismatch_reasons': ','.join(reasons)})
            for j, g in enumerate(ref['facts']):
                if j not in matching.values():
                    audit.append({'paper_id': pid, 'method': method, 'result': 'FN', 'gold_id': g['gold_id'],
                                  'prediction': '', 'mismatch_reasons': json.dumps(g, ensure_ascii=False)})
    summary = []
    for method in METHODS:
        sel = [r for r in rows if r['method'] == method]
        pooled = a.metrics(*(sum(r[k] for r in sel) for k in ['tp', 'fp', 'fn']))
        summary.append({'label': label, 'run_dir': str(run_dir.relative_to(a.ROOT)), 'method': method, **pooled,
                        'mean_per_paper_f1': sum(r['f1'] for r in sel) / len(sel),
                        'failed_pages': sum(r['failed_pages'] or 0 for r in sel),
                        'candidates_total': sum(r['candidates_total'] for r in sel),
                        'candidates_with_guard_warnings': sum(r['candidates_with_guard_warnings'] for r in sel),
                        'note': 'draft dev references; development diagnostic only'})
    OUT.mkdir(parents=True, exist_ok=True)
    for path, records in zip(targets, [summary, rows, audit]):
        a.write_csv(path, records)
    print(json.dumps(summary, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', required=True, help='e.g. results/pagewise_development_v1')
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    score(args.run_dir, args.label)


if __name__ == '__main__':
    sys.exit(main())
