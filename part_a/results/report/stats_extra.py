"""Extra statistics for the Part A report (no inference): paper-level bootstrap CIs, paired tests, per-family and
per-role value recall. Reads the frozen held-out evaluation folders; writes stats_extra.json.

  python stats_extra.py [label=eval_folder ...]   (reads ../eval; set PARTA_EVAL_DIR to use another folder)
"""
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import os
EV = Path(os.environ.get('PARTA_EVAL_DIR', Path(__file__).resolve().parent.parent / 'eval'))  # results/eval
SYSTEMS = {  # label: (eval folder, method)
    '7B plain': ('v2_test_f1_7b__heldout_goldv4', 'plain'),
    '7B structured': ('v2_test_f1_7b__heldout_goldv4', 'structured'),
    '7B + OCR': ('v4_test_t1L_7b__heldout_goldv4', 'structured'),
    '32B plain': ('v2_test_f1_32b__heldout_goldv4', 'plain'),
    '32B structured': ('v2_test_f1_32b__heldout_goldv4', 'structured'),
    '32B + OCR': ('v4_test_t1L_32b__heldout_goldv4', 'structured'),
}
EXTRA = {}  # filled from argv: label=folder (structured)
for arg in sys.argv[1:]:
    k, v = arg.split('=', 1)
    EXTRA[k] = (v, 'structured')
SYSTEMS.update(EXTRA)
B = 10000
rng = random.Random(7398)


def rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


lenient, strict, role_of, family_of = {}, {}, {}, {}
roc = {}
for label, (folder, method) in SYSTEMS.items():
    lv = [r for r in rows(EV / folder / 'lenient_values.csv') if r['method'] == method]
    lenient[label] = {(r['paper_id'], r['gold_id']): r['part_a_v2'] == 'True' for r in lv}
    for r in lv:
        roc[(r['paper_id'], r['gold_id'])] = r['original_rocktnet'] == 'True'
    for r in rows(EV / folder / 'numeric_audit.csv'):
        if r['method'] == method:
            role_of[(r['paper_id'], r['gold_id'])] = r['gold_role']
    pp = [r for r in rows(EV / folder / 'per_paper.csv') if r['method'] == method]
    strict[label] = {r['paper_id']: (int(r['numeric_tp']), int(r['numeric_fp']), int(r['numeric_fn'])) for r in pp}
    for r in pp:
        family_of[r['paper_id']] = r['family']
lenient['RoCktNet'] = roc
papers = sorted(family_of)
items_by_paper = defaultdict(list)
for key in roc:
    items_by_paper[key[0]].append(key)


def recall(label, sample):
    hit = tot = 0
    for p in sample:
        for k in items_by_paper[p]:
            tot += 1
            hit += lenient[label][k]
    return hit / tot if tot else float('nan')


def f1(label, sample):
    tp = fp = fn = 0
    for p in sample:
        a, b, c = strict[label][p]
        tp, fp, fn = tp + a, fp + b, fn + c
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def ci(fn, label):
    vals = sorted(fn(label, [rng.choice(papers) for _ in papers]) for _ in range(B))
    return [round(vals[int(0.025 * B)], 3), round(vals[int(0.975 * B)], 3)]


def paired(fn, a, b):
    diffs = sorted(fn(a, s) - fn(b, s) for s in ([rng.choice(papers) for _ in papers] for _ in range(B)))
    point = fn(a, papers) - fn(b, papers)
    p = 2 * min(sum(d <= 0 for d in diffs), sum(d >= 0 for d in diffs)) / B
    return {'diff': round(point, 3), 'ci95': [round(diffs[int(0.025 * B)], 3), round(diffs[int(0.975 * B)], 3)],
            'p_boot': max(p, 1 / B)}


def sign_test(a, b, fn=recall):
    up = sum(fn(a, [p]) > fn(b, [p]) for p in papers)
    down = sum(fn(a, [p]) < fn(b, [p]) for p in papers)
    n = up + down
    k = min(up, down)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return {'better': up, 'worse': down, 'tied': len(papers) - n, 'p_sign_two_sided': p}


out = {'papers': len(papers), 'items': len(roc), 'bootstrap_resamples': B, 'systems': {}}
for label in ['RoCktNet'] + list(SYSTEMS):
    e = {'value_recall': round(recall(label, papers), 3), 'value_recall_ci95': ci(recall, label)}
    if label in strict:
        e['strict_f1'] = round(f1(label, papers), 3)
        e['strict_f1_ci95'] = ci(f1, label)
    out['systems'][label] = e
final = '32B + OCR'
comps = [(final, 'RoCktNet'), ('7B + OCR', 'RoCktNet'), (final, '32B structured'), ('7B + OCR', '7B structured'),
         ('32B structured', '32B plain'), ('7B structured', '7B plain'), (final, '7B + OCR')]
comps += [(k, final) for k in EXTRA]
out['paired_value_recall'] = {f'{a} vs {b}': {**paired(recall, a, b), **sign_test(a, b)} for a, b in comps}
out['paired_strict_f1'] = {f'{a} vs {b}': {**paired(f1, a, b), **sign_test(a, b, f1)} for a, b in comps
                           if a in strict and b in strict}

fam = defaultdict(list)
for p in papers:
    fam[family_of[p]].append(p)
out['per_family'] = {f: {'papers': len(ps), 'items': sum(len(items_by_paper[p]) for p in ps),
                         **{lab: round(recall(lab, ps), 3) for lab in ['RoCktNet', '7B + OCR', final]}}
                     for f, ps in sorted(fam.items(), key=lambda kv: -sum(len(items_by_paper[p]) for p in kv[1]))}
roles = defaultdict(list)
for k, r in role_of.items():
    roles[r].append(k)
out['per_role'] = {r: {'items': len(ks), **{lab: round(sum(lenient[lab][k] for k in ks) / len(ks), 3)
                                             for lab in ['RoCktNet', '7B + OCR', final]}}
                   for r, ks in sorted(roles.items(), key=lambda kv: -len(kv[1]))}
Path(__file__).with_name('stats_extra.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
