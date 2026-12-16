"""Evaluate v2 design tasks against the gold v2 reference set.

  python -m parta.evaluate_v2 --run results/v2_dev_e1_7b [--manifest data/manifest_v2.json]
         [--rocktnet results/original_rocktnet_v2] [--review FILE] [--tag NAME]

Writes results/v2_eval/<run name>[__<tag>]/ (refuses to overwrite an existing folder):
  summary.csv            pooled P/R/F1 per method x field family (+ macro over papers)
  per_paper.csv          the same per paper
  numeric_audit.csv      every gold quantity: matched prediction or the closest failure reason
  text_review_sheet.csv  every predicted / missed text item with the automatic decision and empty
                         reviewer_accept / reviewer_note columns (fill in, pass back with --review)
  claim_review_sheet.csv every emitted item with its quote, for the unsupported-claim review
  missing_info.csv       checklist item: gold stated?, predicted stated?
  lenient_values.csv     lenient value recall: Part A v2 vs original RoCktNet key_specs
  eval_meta.json         inputs, hashes, gold review status, declared definitions

Field families and rules
  numeric      part_a.match_fact + bipartite matching (name, role, operator, unit-normalised value within
               the gold tolerance, conditions, cited page). Precision counts only predictions whose name is
               in the gold scope_names (same convention as part_a.evaluate). 'numeric_role_lenient' repeats
               the match with the role ignored (diagnostic only).
  circuit_family  predicted circuit_type.family == gold family; ota, op_amp and amplifier (chopper /
               instrumentation / biopotential) count as the same family.
  function / topology  at least half of the gold keywords (alternatives split by '|') appear in the
               predicted value (majority rule; the review sheet is the authoritative judgement).
               A keyword must start at a word boundary (not inside a word or number), and a keyword ending
               in a digit must not continue into further digits ("50" does not match "350" or "500").
               Keywords without trailing digits may be word stems ("regulat" matches "regulation").
  test_conditions / design_variables / objectives  bipartite match; a prediction matches a gold item
               when at least half of that item's keywords appear in its value. Numeric objectives are
               rendered as 'name op value unit conditions' text.
  missing_info  per gold checklist item, predicted 'stated' = the task carries a quantity of that canonical
               name (quantities) or does not list the item in missing_information (structure items).
  lenient_value_recall  a gold quantity counts as found if any emitted value has the same unit-normalised
               magnitude (1% tolerance, every range endpoint), ignoring name, role and page. Applied
               identically to Part A v2 output and to original RoCktNet key_specs strings.
  unsupported claims  mechanical: share of raw model items rejected by the evidence checks (before
               filtering); reviewed: share of emitted items a reviewer marked unsupported (claim sheet).
Gold drafted by the assistant and not yet reviewed is reported as such in every output.
"""
from pathlib import Path
import argparse
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import names  # noqa: E402

FAMILIES = ['numeric', 'numeric_role_lenient', 'circuit_family', 'function', 'topology', 'test_conditions',
            'design_variables', 'objectives', 'missing_info', 'lenient_value_recall']
QTY_BUCKETS = ('objectives', 'constraints', 'test_conditions')
STRUCTURE = {'design_objectives', 'test_conditions', 'design_variables', 'design_assets'}
NUM_RE = re.compile(r'(-?\d+(?:\.\d+)?(?:[eE]-?\d+)?)\s*([a-zA-Zµμ°%/^\d.·]*[a-zA-Zµμ°%])?')


# ---------------------------------------------------------------- helpers
def norm(text):
    return re.sub(r'[\s\-_]+', ' ', a.normalized_text(text or '')).strip()


def kw_in(kw, t):
    """kw occurs in t starting at a word boundary; a trailing digit may not run into more digits."""
    if not kw:
        return False
    tail = r"(?![0-9]|\.[0-9])" if kw[-1].isdigit() else ""
    return re.search(r"(?<![a-z0-9.])" + re.escape(kw) + tail, t) is not None


def kw_match(text, keywords):
    """Majority rule: at least ceil(n/2) of the gold keywords (alternatives split by '|') occur."""
    t = norm(text)
    hits = sum(any(kw_in(norm(alt), t) for alt in str(k).split("|")) for k in keywords)
    return bool(keywords) and 2 * hits >= len(keywords)


def matching(preds, gold, fn):
    """Maximum bipartite matching with an arbitrary predicate; returns {pred_index: gold_index}."""
    adj = {i: [j for j, g in enumerate(gold) if fn(p, g)] for i, p in enumerate(preds)}
    owner = {}

    def augment(i, seen):
        for j in adj[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or augment(owner[j], seen):
                owner[j] = i
                return True
        return False
    for i in adj:
        augment(i, set())
    return {i: j for j, i in owner.items()}


def quantities(task):
    out = [q for b in QTY_BUCKETS for q in task.get(b, []) if 'name' in q]
    out += [q for bucket in task['reported_results'].values() for q in bucket]
    return out


def text_items(task, field):
    if field == 'objectives':
        out = []
        for o in task['objectives']:
            if 'name' in o:
                out.append(dict(o, value=f"{o['name']} {o['operator']} {o['value']} {o.get('unit') or ''} "
                                         f"{o.get('conditions') or ''}".strip()))
            else:
                out.append(o)
        return out
    return [t for t in task.get(field, []) if 'name' not in t]


def base_values(value, unit):
    try:
        vals, base = a.numeric_base(value, unit)
        return [(v, base) for v in vals]
    except Exception:
        return []


def value_found(gold_q, pool):
    want = base_values(gold_q['value'], gold_q.get('unit'))
    if not want:
        return False
    return all(any(u == bu and abs(v - bv) <= 0.01 * max(abs(bv), 1e-15) for v, u in pool) for bv, bu in want)


def pool_from_task(task):
    pool = []
    for q in quantities(task):
        pool += base_values(q['value'], q.get('unit'))
    return pool


def pool_from_strings(strings):
    pool = []
    for s in strings:
        for num, unit in NUM_RE.findall(str(s).replace('−', '-').replace('µ', 'u').replace('μ', 'u')):
            unit = (unit or '').replace('°', 'deg').strip()
            pool += base_values(float(num), unit) if unit else []
    return pool


def prf(tp, fp, fn):
    return a.metrics(tp, fp, fn)


def canonical_gold(gold):
    g = json.loads(json.dumps(gold))
    for q in g['quantities']:
        q['name'] = names.canonical(q['name'])
        q.setdefault('accepted_operators', [q['operator']])
    g['scope_names'] = sorted({names.canonical(n) for n in g['scope_names']} | {q['name'] for q in g['quantities']})
    return g


def gold_reviewed(gold):
    return str(gold.get('annotation_status', '')).startswith('reviewed')


# ---------------------------------------------------------------- scoring one paper/method
def score_numeric(task, gold, pid, method, audit):
    preds = [q for q in quantities(task) if names.canonical(q['name']) in gold['scope_names']]
    strict = matching(preds, gold['quantities'], lambda p, g: a.match_fact(p, g)[0])
    lenient = matching(preds, gold['quantities'],
                       lambda p, g: a.match_fact(dict(p, role=g['role']), g)[0])
    matched = {j: i for i, j in strict.items()}
    for j, g in enumerate(gold['quantities']):
        if j in matched:
            p = preds[matched[j]]
            reason = 'match'
        else:
            reasons = [a.match_fact(p, g)[1] for p in preds if names.canonical(p['name']) == g['name']]
            order = ['evidence_page', 'conditions', 'value', 'unit_or_range', 'operator', 'role']
            reason = next((r for r in order if r in reasons), 'no_prediction_with_name')
            p = None
        audit.append({'paper_id': pid, 'method': method, 'gold_id': g['gold_id'], 'name': g['name'],
                      'gold_value': g['value'], 'gold_unit': g.get('unit'), 'gold_role': g['role'],
                      'result': reason, 'pred_id': p['id'] if p else '',
                      'pred_value': p['value'] if p else '', 'pred_unit': p.get('unit') if p else '',
                      'pred_role': p['role'] if p else ''})
    n_all = len(quantities(task))
    return ({'numeric': prf(len(strict), len(preds) - len(strict), len(gold['quantities']) - len(strict)),
             'numeric_role_lenient': prf(len(lenient), len(preds) - len(lenient),
                                         len(gold['quantities']) - len(lenient))},
            {'predicted_quantities': n_all, 'in_scope_predictions': len(preds)})


def score_text(task, gold, pid, method, sheet, overrides):
    out = {}
    ct = task.get('circuit_type') or {}
    fam_ok = ct.get('family') == gold['family'] or (
        {ct.get('family'), gold['family']} <= {'ota', 'op_amp', 'amplifier'})  # amplifier families count as one
    out['circuit_family'] = prf(int(fam_ok), int(bool(ct) and not fam_ok), int(not fam_ok))
    for field, key in [('function', 'function'), ('topology', 'topology_ref')]:
        pred = task.get(key) or {}
        ok = kw_match(pred.get('value', ''), gold[field]['keywords'])
        ok = overrides.get((pid, method, field, pred.get('id', field)), ok)
        out[field] = prf(int(ok), int(bool(pred) and not ok), int(not ok))
        sheet.append({'paper_id': pid, 'method': method, 'field': field, 'pred_id': pred.get('id', field),
                      'predicted': pred.get('value', ''), 'gold_id': field, 'gold': gold[field]['value'],
                      'gold_keywords': '; '.join(gold[field]['keywords']), 'auto_match': ok,
                      'reviewer_accept': '', 'reviewer_note': ''})
    for field, gkey in [('test_conditions', 'test_conditions'), ('design_variables', 'design_variables'),
                        ('objectives', 'stated_objectives')]:
        preds, golds = text_items(task, field), gold.get(gkey, [])

        def ok(p, g, field=field):
            auto = kw_match(p.get('value', ''), g['keywords'])
            return overrides.get((pid, method, field, p['id'], g['gold_id']), auto)
        m = matching(preds, golds, ok)
        out[field] = prf(len(m), len(preds) - len(m), len(golds) - len(m))
        for i, p in enumerate(preds):
            g = golds[m[i]] if i in m else None
            sheet.append({'paper_id': pid, 'method': method, 'field': field, 'pred_id': p['id'],
                          'predicted': p.get('value', ''), 'gold_id': g['gold_id'] if g else '',
                          'gold': g['value'] if g else '', 'gold_keywords': '; '.join(g['keywords']) if g else '',
                          'auto_match': i in m, 'reviewer_accept': '', 'reviewer_note': ''})
        for j, g in enumerate(golds):
            if j not in m.values():
                sheet.append({'paper_id': pid, 'method': method, 'field': field, 'pred_id': '',
                              'predicted': '', 'gold_id': g['gold_id'], 'gold': g['value'],
                              'gold_keywords': '; '.join(g['keywords']), 'auto_match': 'missed',
                              'reviewer_accept': '', 'reviewer_note': ''})
    return out


def score_missing(task, gold, pid, method, rows):
    present = {names.canonical(q['name']) for q in quantities(task)}
    listed = {m['item'] for m in task['missing_information']}
    correct = 0
    for item, status in gold['checklist'].items():
        gold_stated = status == 'stated'
        pred_stated = (item not in listed) if item in STRUCTURE else (names.canonical(item) in present)
        correct += gold_stated == pred_stated
        rows.append({'paper_id': pid, 'method': method, 'item': item, 'gold': status,
                     'predicted': 'stated' if pred_stated else 'not_stated',
                     'outcome': 'correct' if gold_stated == pred_stated else
                     ('false_missing' if gold_stated else 'missed_gap')})
    n = len(gold['checklist'])
    return {'missing_info': {'tp': correct, 'fp': 0, 'fn': n - correct, 'precision': correct / n if n else 0.0,
                             'recall': correct / n if n else 0.0, 'f1': correct / n if n else 0.0}}


def mechanical_unsupported(run_dir, pid, method):
    base = run_dir / pid / method
    raw = rejected = 0
    s = base / 'summary.json'
    if s.exists():
        summ = a.load_json(s)
        raw += summ['raw_claims']
        rejected += summ['raw_claims'] - summ['anchored_before_merge']
    d = base / 'descriptive' / 'checked.json'
    if d.exists():
        from parta.probe_descriptive import supported
        rows = a.load_json(d)
        raw += len(rows)
        rejected += sum(not supported(r) for r in rows)
    return raw, rejected


def claim_rows(task, pid, method):
    rows = []
    items = [(q, 'quantity') for q in quantities(task)]
    for field in ('test_conditions', 'design_variables', 'design_assets', 'ports', 'objectives'):
        items += [(t, field) for t in task.get(field, []) if 'name' not in t]
    for key in ('circuit_type', 'function', 'topology_ref'):
        if task.get(key):
            items.append((task[key], key))
    for item, kind in items:
        ev = (item.get('evidence') or [{}])[0]
        value = (f"{item['name']} {item['operator']} {item['value']} {item.get('unit') or ''} | "
                 f"{item.get('conditions') or ''} | {item['role']}") if kind == 'quantity' else item.get('value')
        rows.append({'paper_id': pid, 'method': method, 'item_id': item.get('id', kind), 'kind': kind,
                     'value': value, 'status': item.get('status'), 'page': ev.get('page'),
                     'section': ev.get('section'), 'quote': ev.get('quote'),
                     'supported_by_quote': '', 'correct_for_this_paper': '', 'reviewer_note': ''})
    return rows


# ---------------------------------------------------------------- driver
def load_overrides(path):
    out = {}
    if not path:
        return out
    with open(path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            v = r.get('reviewer_accept', '').strip().lower()
            if v not in ('y', 'yes', 'n', 'no', '1', '0', 'true', 'false'):
                continue
            if not r.get('reviewer_note', '').strip():
                raise ValueError('Every reviewer decision needs a reviewer_note: ' + json.dumps(r))
            accept = v in ('y', 'yes', '1', 'true')
            if r['field'] in ('function', 'topology'):
                out[(r['paper_id'], r['method'], r['field'], r['pred_id'])] = accept
            elif r['pred_id'] and r['gold_id']:
                out[(r['paper_id'], r['method'], r['field'], r['pred_id'], r['gold_id'])] = accept
    return out


def pooled(rows, family):
    tp = sum(r[family]['tp'] for r in rows)
    fp = sum(r[family]['fp'] for r in rows)
    fn = sum(r[family]['fn'] for r in rows)
    out = prf(tp, fp, fn)
    out['macro_f1'] = sum(r[family]['f1'] for r in rows) / len(rows) if rows else 0.0
    return out


def evaluate(run, manifest='data/manifest_v2.json', gold_dir='data/gold_v2', rocktnet=None, review=None,
             tag=None, require_frozen=None):
    run_dir = ROOT / run
    split = a.load_json(next(run_dir.glob('*/config.json')))['split']
    if (split == 'test') if require_frozen is None else require_frozen:
        if 'manifest_v3' in manifest:
            from parta import freeze_v3
            freeze_v3.check(manifest=manifest)
        else:
            from parta import freeze_v2
            freeze_v2.check(manifest=manifest)
    out_dir = ROOT / 'results/v2_eval' / (run_dir.name + (f'__{tag}' if tag else ''))
    if out_dir.exists():
        raise FileExistsError(f'{out_dir} exists; pass a new --tag instead of overwriting.')
    overrides = load_overrides(review)
    papers = [p for p in a.load_json(ROOT / manifest)['papers'] if p['split'] == split]
    per_paper, audit, sheet, claims, missing, lenient = [], [], [], [], [], []
    gold_status = {}
    for paper in papers:
        pid = paper['paper_id']
        gpath = ROOT / gold_dir / f'{pid}.json'
        if not gpath.exists():
            print('no gold v2 for', pid)
            continue
        raw_gold = a.load_json(gpath)
        gold_status[pid] = {'annotation_status': raw_gold.get('annotation_status'), 'sha256': a.digest(gpath)}
        gold = canonical_gold(raw_gold)
        rk_pool = None
        if rocktnet:
            rk = ROOT / rocktnet / pid / 'analysis.json'
            if rk.exists():
                rk_pool = pool_from_strings(a.load_json(rk)['paper_circuit_context'].get('key_specs', []))
        for method in ('plain', 'structured'):
            tpath = run_dir / pid / method / 'design_task.json'
            if not tpath.exists():
                print('no design task:', pid, method)
                continue
            task = a.load_json(tpath)
            scores, counts = score_numeric(task, gold, pid, method, audit)
            scores.update(score_text(task, gold, pid, method, sheet, overrides))
            scores.update(score_missing(task, gold, pid, method, missing))
            pool = pool_from_task(task)
            found = [value_found(g, pool) for g in gold['quantities']]
            n = len(found)
            scores['lenient_value_recall'] = {'tp': sum(found), 'fp': 0, 'fn': n - sum(found),
                                              'precision': 0.0, 'recall': sum(found) / n if n else 0.0, 'f1': 0.0}
            rk_found = [value_found(g, rk_pool) for g in gold['quantities']] if rk_pool is not None else None
            for g, f, r in zip(gold['quantities'], found, rk_found or [None] * n):
                lenient.append({'paper_id': pid, 'method': method, 'gold_id': g['gold_id'], 'name': g['name'],
                                'value': g['value'], 'unit': g.get('unit'), 'part_a_v2': f,
                                'original_rocktnet': r if r is not None else 'not_run'})
            raw, rej = mechanical_unsupported(run_dir, pid, method)
            claims += claim_rows(task, pid, method)
            per_paper.append(dict(paper_id=pid, method=method, family=gold['family'],
                                  gold_reviewed=gold_reviewed(raw_gold), raw_model_items=raw,
                                  mechanically_rejected=rej, **counts, **scores,
                                  rocktnet_lenient_recall=(sum(rk_found) / n if rk_found and n else None)))
    if not per_paper:
        raise RuntimeError('Nothing to evaluate')
    out_dir.mkdir(parents=True)
    flat = []
    for r in per_paper:
        row = {k: v for k, v in r.items() if k not in FAMILIES}
        for fam in FAMILIES:
            for k in ('tp', 'fp', 'fn', 'precision', 'recall', 'f1'):
                row[f'{fam}_{k}'] = r[fam][k]
        flat.append(row)
    a.write_csv(out_dir / 'per_paper.csv', flat)
    summary = []
    for method in ('plain', 'structured'):
        rows = [r for r in per_paper if r['method'] == method]
        if not rows:
            continue
        raw = sum(r['raw_model_items'] for r in rows)
        rej = sum(r['mechanically_rejected'] for r in rows)
        for fam in FAMILIES:
            summary.append(dict(method=method, field_family=fam, papers=len(rows), **pooled(rows, fam)))
        summary.append(dict(method=method, field_family='mechanical_unsupported_rate', papers=len(rows),
                            tp=rej, fp=0, fn=raw - rej, precision=rej / raw if raw else 0.0, recall=0.0, f1=0.0,
                            macro_f1=0.0))
        rk = [r for r in lenient if r['method'] == method and r['original_rocktnet'] != 'not_run']
        if rk:
            hit = sum(bool(r['original_rocktnet']) for r in rk)
            summary.append(dict(method='original_rocktnet', field_family='lenient_value_recall',
                                papers=len({r['paper_id'] for r in rk}), tp=hit, fp=0, fn=len(rk) - hit,
                                precision=0.0, recall=hit / len(rk), f1=0.0, macro_f1=0.0))
    summary = [dict(s) for i, s in enumerate(summary)
               if not (s['method'] == 'original_rocktnet' and any(
                   t['method'] == 'original_rocktnet' for t in summary[:i]))]
    a.write_csv(out_dir / 'summary.csv', summary)
    a.write_csv(out_dir / 'numeric_audit.csv', audit)
    a.write_csv(out_dir / 'text_review_sheet.csv', sheet)
    a.write_csv(out_dir / 'claim_review_sheet.csv', claims)
    a.write_csv(out_dir / 'missing_info.csv', missing)
    a.write_csv(out_dir / 'lenient_values.csv', lenient)
    reviewed = all(gold_reviewed({'annotation_status': g['annotation_status']}) for g in gold_status.values())
    a.save_json(out_dir / 'eval_meta.json', {
        'run': run, 'split': split, 'manifest': manifest, 'gold_dir': gold_dir, 'gold_files': gold_status,
        'gold_all_reviewed': reviewed, 'review_overrides_file': review, 'review_overrides': len(overrides),
        'rocktnet_dir': rocktnet, 'evaluated_at': a.utcnow(),
        'code_sha256': {f: a.digest(ROOT / f) for f in ['parta/evaluate_v2.py', 'parta/names.py', 'part_a.py']},
        'note': None if reviewed else 'Gold v2 is an assistant draft pending user review; scores are provisional.'})
    for s in summary:
        print(f"{s['method']:18s} {s['field_family']:28s} P={s['precision']:.3f} R={s['recall']:.3f} "
              f"F1={s['f1']:.3f} (tp={s['tp']} fp={s['fp']} fn={s['fn']})")
    print('->', out_dir, '' if reviewed else '[gold not reviewed: provisional]')
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--run', required=True)
    p.add_argument('--manifest', default='data/manifest_v2.json')
    p.add_argument('--gold', default='data/gold_v2')
    p.add_argument('--rocktnet', default=None)
    p.add_argument('--review', default=None)
    p.add_argument('--tag', default=None)
    args = p.parse_args()
    evaluate(args.run, args.manifest, args.gold, args.rocktnet, args.review, args.tag)


if __name__ == '__main__':
    main()
