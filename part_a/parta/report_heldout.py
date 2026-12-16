"""Held-out report material from the frozen-protocol evaluation (read-only on results; writes a new folder).

Reads results/v2_eval/v2_test_f1_{7b,32b}__<tag>/ and the held-out design tasks; writes results/v2_heldout_report_<tag>/:
  headline.csv          pooled scores per model x method (+ RoCktNet value recall)
  subgroup.csv          the same pooled numbers without the 4 'pilot, previously inspected' papers
  per_paper.csv         per paper: RoCktNet / 7B / 32B value recall, 32B structured numeric F1
  miss_reasons.csv      why gold quantities were not matched (32B and 7B structured)
  failure_examples.json for 32B structured: per miss reason, gold items with the predictions of the same name
  per_paper_recall.png  per-paper value recall, RoCktNet vs ours
No scores are recomputed: everything comes from the evaluation CSVs written by parta/evaluate_v2.py.

    python -m parta.report_heldout --tag heldout_v3_12467684
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

FAMS = ['numeric', 'numeric_role_lenient', 'lenient_value_recall', 'mechanical_unsupported_rate', 'circuit_family',
        'function', 'topology', 'test_conditions', 'design_variables', 'objectives', 'missing_info']


def rows(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def pooled(pp, method, fam, keep):
    tp = fp = fn = 0
    for r in pp:
        if r['method'] == method and r['paper_id'] in keep:
            tp += int(r[f'{fam}_tp']); fp += int(r[f'{fam}_fp']); fn += int(r[f'{fam}_fn'])
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    return tp, fp, fn, p, rc, (2 * p * rc / (p + rc) if p + rc else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', required=True)
    args = ap.parse_args()
    ev = {m: ROOT / f'results/v2_eval/v2_test_f1_{m}__{args.tag}' for m in ('7b', '32b')}
    out = ROOT / f'results/v2_heldout_report_{args.tag}'
    if out.exists():
        raise SystemExit(f'{out} exists; not overwriting')
    out.mkdir(parents=True)
    man = {p['paper_id']: p for p in a.load_json(ROOT / 'data/manifest_v3.json')['papers'] if p['split'] == 'test'}
    pilot = {k for k, p in man.items() if p.get('pilot_previously_inspected')}
    pp = {m: rows(ev[m] / 'per_paper.csv') for m in ev}
    summ = {m: rows(ev[m] / 'summary.csv') for m in ev}

    # headline (copied from summary.csv) and subgroup (recomputed from per-paper counts, same formula)
    with open(out / 'headline.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['system', 'family', 'tp', 'fp', 'fn', 'precision', 'recall', 'f1'])
        for m in ('7b', '32b'):
            for r in summ[m]:
                w.writerow([f"{r['method']}_{m}" if r['method'] != 'original_rocktnet' else 'original_rocktnet',
                            r['field_family'], r['tp'], r['fp'], r['fn'], r['precision'], r['recall'], r['f1']])
    keep_all, keep_new = set(man), set(man) - pilot
    with open(out / 'subgroup.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['subset', 'papers', 'system', 'family', 'tp', 'fp', 'fn', 'precision', 'recall', 'f1'])
        for name, keep in (('all_heldout', keep_all), ('excluding_pilot_inspected', keep_new)):
            for m in ('7b', '32b'):
                for meth in ('plain', 'structured'):
                    for fam in FAMS:
                        if fam == 'mechanical_unsupported_rate':
                            continue
                        w.writerow([name, len(keep), f'{meth}_{m}', fam, *pooled(pp[m], meth, fam, keep)])
            # RoCktNet value recall on the subset: from lenient_values.csv
            lv = [r for r in rows(ev['32b'] / 'lenient_values.csv') if r['method'] == 'structured' and r['paper_id'] in keep]
            tp = sum(r['original_rocktnet'] == 'True' for r in lv)
            w.writerow([name, len(keep), 'original_rocktnet', 'lenient_value_recall', tp, 0, len(lv) - tp, '', tp / len(lv), ''])

    # per paper
    get = lambda m, meth, pid, col: next(float(r[col]) for r in pp[m] if r['paper_id'] == pid and r['method'] == meth)  # noqa: E731
    per = []
    for pid in sorted(man):
        per.append({'paper_id': pid, 'family': man[pid].get('family', ''), 'source': man[pid].get('source', ''),
                    'pilot_previously_inspected': pid in pilot,
                    'rocktnet_value_recall': get('32b', 'structured', pid, 'rocktnet_lenient_recall'),
                    '7b_plain_value_recall': get('7b', 'plain', pid, 'lenient_value_recall_recall'),
                    '7b_structured_value_recall': get('7b', 'structured', pid, 'lenient_value_recall_recall'),
                    '32b_plain_value_recall': get('32b', 'plain', pid, 'lenient_value_recall_recall'),
                    '32b_structured_value_recall': get('32b', 'structured', pid, 'lenient_value_recall_recall'),
                    '32b_structured_numeric_f1': get('32b', 'structured', pid, 'numeric_f1')})
    with open(out / 'per_paper.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(per[0]))
        w.writeheader(); w.writerows(per)

    # miss reasons
    mr = {}
    for m in ('7b', '32b'):
        aud = [r for r in rows(ev[m] / 'numeric_audit.csv') if r['method'] == 'structured' and r['gold_id']]
        mr[m] = Counter(r['result'] for r in aud)
    with open(out / 'miss_reasons.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['result', '7b_structured', '32b_structured'])
        for k in sorted(set(mr['7b']) | set(mr['32b']), key=lambda k: -mr['32b'][k]):
            w.writerow([k, mr['7b'][k], mr['32b'][k]])

    # failure examples (32B structured): gold item + all predicted quantities with the same name
    aud = [r for r in rows(ev['32b'] / 'numeric_audit.csv') if r['method'] == 'structured' and r['gold_id']]
    gold = {pid: a.load_json(ROOT / f'data/gold_v3/{pid}.json') for pid in man}
    gq = {q['gold_id']: q for g in gold.values() for q in g.get('quantities', [])}
    preds = defaultdict(list)
    for pid in man:
        t = a.load_json(ROOT / f'results/v2_test_f1_32b/{pid}/structured/design_task.json')
        items = t['objectives'] + t['constraints'] + t['test_conditions'] + sum(t['reported_results'].values(), [])
        for q in items:
            if 'name' in q:
                preds[(pid, q['name'])].append({'value': q['value'], 'unit': q.get('unit'), 'operator': q.get('operator'),
                                                'role': q.get('role'), 'conditions': q.get('conditions'),
                                                'status': q.get('status'),
                                                'evidence': [{'page': e.get('page'), 'ref': e.get('ref_label'),
                                                              'quote': (e.get('quote') or '')[:200]} for e in q['evidence'][:1]]})
    ex = defaultdict(list)
    for r in aud:
        if r['result'] == 'match' or len(ex[r['result']]) >= 12:
            continue
        g = gq.get(r['gold_id'], {})
        ex[r['result']].append({'paper_id': r['paper_id'], 'source': man[r['paper_id']].get('source'),
                                'gold': {k: g.get(k) for k in ('gold_id', 'name', 'value', 'unit', 'operator', 'role',
                                                                'condition_patterns', 'acceptable_pages', 'evidence_quote')},
                                'predictions_same_name': preds.get((r['paper_id'], r['name']), [])[:4]})
    json.dump(ex, open(out / 'failure_examples.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

    # chart: per-paper value recall, dumbbell RoCktNet -> 32B ours, 7B ours as third marker
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    pr = lambda m, meth: next(float(r['recall']) for r in summ[m]  # noqa: E731
                              if r['method'] == meth and r['field_family'] == 'lenient_value_recall')
    p_r, p_7, p_32 = pr('32b', 'original_rocktnet'), pr('7b', 'structured'), pr('32b', 'structured')
    per.sort(key=lambda r: r['32b_structured_value_recall'])
    C_R, C_32, C_7 = '#f47230', '#257de0', '#00b894'   # categorical slots 2, 1, 3 (validated all-pairs set)
    fig, ax = plt.subplots(figsize=(7.2, 7.0), dpi=200)
    ys = range(len(per))
    for y, r in zip(ys, per):
        ax.plot([r['rocktnet_value_recall'], r['32b_structured_value_recall']], [y, y], color='#c8c8c8', lw=1.2, zorder=1)
    ax.scatter([r['rocktnet_value_recall'] for r in per], ys, s=34, color=C_R, edgecolor='white', lw=1.2, zorder=3,
               label=f'Original RoCktNet (pooled {p_r:.3f})')
    ax.scatter([r['7b_structured_value_recall'] for r in per], ys, s=30, marker='D', color=C_7, edgecolor='white',
               lw=1.2, zorder=3, label=f'Ours, Qwen2.5-VL 7B (pooled {p_7:.3f})')
    ax.scatter([r['32b_structured_value_recall'] for r in per], ys, s=40, color=C_32, edgecolor='white', lw=1.2,
               zorder=4, label=f'Ours, Qwen2.5-VL 32B (pooled {p_32:.3f})')
    ax.set_yticks(list(ys))
    ax.set_yticklabels([r['paper_id'] + (' *' if r['pilot_previously_inspected'] else '') for r in per], fontsize=6.5,
                       color='#333333')
    ax.set_xlim(0, 1.0)
    ax.set_xlabel('Share of reference values found with the right unit (value recall)', fontsize=8, color='#333333')
    ax.tick_params(axis='x', labelsize=7, colors='#555555')
    ax.tick_params(axis='y', length=0)
    ax.grid(axis='x', color='#e6e6e6', lw=0.6)
    ax.set_axisbelow(True)
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color('#bbbbbb')
    ax.set_title('Held-out papers (27): values found per paper', fontsize=10, color='#191919', loc='left')
    ax.legend(fontsize=7, frameon=False, loc='lower right')
    fig.text(0.01, 0.005, '* pilot paper whose outputs were inspected during early development. '
             'Gold checked by an AI assistant, not a human.', fontsize=6, color='#666666')
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out / 'per_paper_recall.png')
    print('wrote', out)
    for k in sorted(mr['32b'], key=lambda k: -mr['32b'][k]):
        print(f'{k:28s} 7b={mr["7b"][k]:4d} 32b={mr["32b"][k]:4d}')


if __name__ == '__main__':
    main()
