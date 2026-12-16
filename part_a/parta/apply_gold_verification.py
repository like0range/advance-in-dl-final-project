"""Apply the assistant verification (pass 2) to the held-out gold v3 files, label them honestly, and build the
human spot-check sample.

Inputs: data/gold_v3_verification/findings/*.json (item-by-item verdicts made against the PDF text and page images
only; no pipeline output exists for held-out papers). Original gold is kept in data/gold_v3_preverify/.
Every change is written to data/gold_v3_verification/changes.csv (item, field, old, new, reason, page).

Label: annotation_status = 'reviewed_assistant_verification' and a 'review' block stating that the check was done
by an AI assistant (Claude), not by a human, with the per-file verdict counts and the pending human spot-check.

Spot-check: data/gold_v3_spotcheck/ — a seeded random sample (for an unbiased error estimate of the verified gold)
plus, separately, every item the verification changed, deleted, added or left uncertain.

    python -m parta.apply_gold_verification [--dry-run]
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

VER = ROOT / 'data/gold_v3_verification'
GOLD = ROOT / 'data/gold_v3'
PRE = ROOT / 'data/gold_v3_preverify'
SPOT = ROOT / 'data/gold_v3_spotcheck'
LISTS = ('quantities', 'test_conditions', 'design_variables', 'stated_objectives')
SINGLE = ('circuit_type', 'function', 'topology')
QFIELDS = {'gold_id', 'name', 'value', 'unit', 'operator', 'accepted_operators', 'role', 'condition_patterns',
           'acceptable_pages', 'relative_tolerance', 'evidence_quote', 'note'}
SEED, PER_PAPER_Q, PER_PAPER_T = 7398, 4, 1


def load_findings():
    rows = []
    for f in sorted((VER / 'findings').glob('*.json')):
        for r in json.load(open(f, encoding='utf-8')):
            r['_group'] = f.stem
            rows.append(r)
    return rows


def locate(gold, item_id):
    pid = gold['paper_id']
    for key in SINGLE:
        if item_id == f'{pid}_{key}':
            return key, None
    if item_id.startswith(f'{pid}_checklist_'):
        return 'checklist', item_id[len(f'{pid}_checklist_'):]
    for key in LISTS:
        for i, it in enumerate(gold.get(key, [])):
            if it.get('gold_id') == item_id:
                return key, i
    return None, None


def next_id(gold, kind):
    prefix = {'quantities': 'q', 'test_conditions': 't', 'design_variables': 'v', 'stated_objectives': 'o'}[kind]
    used = {it['gold_id'] for it in gold.get(kind, [])}
    n = 1
    while f"{gold['paper_id']}_{prefix}{n:02d}" in used or f"{gold['paper_id']}_{prefix}a{n:02d}" in used:
        n += 1
    return f"{gold['paper_id']}_{prefix}a{n:02d}"  # 'a' marks items added by the verification


def apply(dry):
    papers = [p for p in a.load_json(ROOT / 'data/manifest_v3.json')['papers'] if p['split'] == 'test']
    pids = {p['paper_id'] for p in papers}
    findings = [r for r in load_findings() if r.get('paper_id') in pids]
    changes, problems, counts = [], [], {}
    golds = {pid: a.load_json(PRE / f'{pid}.json') for pid in pids}   # always start from the pre-verification copy
    seen = {}
    for r in findings:
        pid, iid, verdict = r['paper_id'], r.get('item_id', ''), r.get('verdict')
        g = golds[pid]
        counts.setdefault(pid, {}).setdefault(verdict, 0)
        counts[pid][verdict] += 1
        if verdict in ('confirmed', 'uncertain'):
            seen[(pid, iid)] = verdict
            continue
        if verdict == 'add':
            item = dict(r.get('changes') or {})
            kind = item.pop('kind', None) or ('quantities' if 'value' in item and 'unit' in item else None)
            if kind not in LISTS:
                problems.append((pid, iid, 'add without a valid kind'))
                continue
            item['gold_id'] = next_id(g, kind)
            if kind == 'quantities':
                item.setdefault('accepted_operators', [item.get('operator', '=')])
                item.setdefault('relative_tolerance', 0.01)
                item.setdefault('condition_patterns', [])
                if not {'name', 'value', 'unit', 'operator', 'role', 'acceptable_pages'} <= set(item):
                    problems.append((pid, iid, f'add missing fields: {sorted(item)}'))
                    continue
            g.setdefault(kind, []).append(item)
            seen[(pid, item['gold_id'])] = 'add'
            changes.append([pid, item['gold_id'], 'ADD', '', json.dumps(item, ensure_ascii=False), r.get('reason', ''),
                            r.get('page', ''), r['_group']])
            continue
        kind, idx = locate(g, iid)
        if kind is None:
            problems.append((pid, iid, f'unknown item for verdict {verdict}'))
            continue
        seen[(pid, iid)] = verdict
        if verdict == 'delete':
            if kind in LISTS:
                old = g[kind][idx]
                g[kind][idx] = None
                changes.append([pid, iid, 'DELETE', json.dumps(old, ensure_ascii=False), '', r.get('reason', ''),
                                r.get('page', ''), r['_group']])
            else:
                problems.append((pid, iid, 'delete of a single field is not allowed'))
            continue
        for field, new in (r.get('changes') or {}).items():
            if kind == 'checklist':
                old = g['checklist'].get(idx)
                if isinstance(new, dict):
                    new = new.get(idx, next(iter(new.values()), None) if len(new) == 1 else None)
                if new not in ('stated', 'not_stated'):
                    problems.append((pid, iid, f'checklist value {new!r} not stated/not_stated'))
                    continue
                g['checklist'][idx] = new   # any field name; the value is the new status
                changes.append([pid, iid, 'checklist', json.dumps(old), json.dumps(new), r.get('reason', ''),
                                r.get('page', ''), r['_group']])
                continue
            target = g[kind] if idx is None else g[kind][idx]
            if kind == 'quantities' and field not in QFIELDS:
                problems.append((pid, iid, f'unknown quantity field {field}'))
                continue
            old = target.get(field)
            target[field] = new
            if field == 'operator' and kind == 'quantities':
                target['accepted_operators'] = [new]
            changes.append([pid, iid, field, json.dumps(old, ensure_ascii=False), json.dumps(new, ensure_ascii=False),
                            r.get('reason', ''), r.get('page', ''), r['_group']])
    # coverage: every original item must have a verdict
    unverified = []
    for pid, g0 in ((pid, a.load_json(PRE / f'{pid}.json')) for pid in pids):
        ids = [it['gold_id'] for k in LISTS for it in g0.get(k, [])] + [f'{pid}_{k}' for k in SINGLE]
        ids += [f'{pid}_checklist_{k}' for k in (g0.get('checklist') or {})]
        unverified += [(pid, i) for i in ids if (pid, i) not in seen]
    for pid, g in golds.items():
        for k in LISTS:
            g[k] = [it for it in g.get(k, []) if it is not None]
        c = counts.get(pid, {})
        n_unv = sum(1 for p, _ in unverified if p == pid)
        g['annotation_status'] = 'reviewed_assistant_verification'
        g['review'] = {
            'type': 'assistant_verification',
            'by': 'Claude (AI assistant). NOT a human review.',
            'method': 'pass 1: automatic check of every quote and value against the PDF text layer '
                      '(parta/verify_gold_v3.py); pass 2: item-by-item check of every item against the PDF page text '
                      'and rendered page images, with corrections applied by parta/apply_gold_verification.py. '
                      'No pipeline output was seen (none exists for held-out papers before the freeze).',
            'date': a.utcnow(), 'verdict_counts': c, 'items_without_verdict': n_unv,
            'human_spot_check': 'pending: see data/gold_v3_spotcheck/',
            'pre_verification_copy': f'data/gold_v3_preverify/{pid}.json',
        }
    if dry:
        print('DRY RUN')
    else:
        for pid, g in golds.items():
            (GOLD / f'{pid}.json').write_text(json.dumps(g, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        with open(VER / 'changes.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['paper_id', 'item_id', 'field', 'old', 'new', 'reason', 'page', 'group'])
            w.writerows(changes)
        json.dump({'counts': counts, 'problems': problems, 'unverified': unverified, 'n_changes': len(changes)},
                  open(VER / 'apply_summary.json', 'w'), indent=1)
        spot_check(golds, findings)
    tot = {}
    for c in counts.values():
        for k, v in c.items():
            tot[k] = tot.get(k, 0) + v
    print('verdicts', tot, 'changes', len(changes), 'problems', len(problems), 'items without verdict', len(unverified))
    for p in problems[:30]:
        print('PROBLEM', p)
    for u in unverified[:30]:
        print('UNVERIFIED', u)


def spot_check(golds, findings):
    SPOT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    rows = []
    for pid in sorted(golds):
        g = golds[pid]
        qs = list(g.get('quantities', []))
        ts = [it for k in ('test_conditions', 'design_variables', 'stated_objectives') for it in g.get(k, [])]
        for it in rng.sample(qs, min(PER_PAPER_Q, len(qs))) + rng.sample(ts, min(PER_PAPER_T, len(ts))):
            rows.append({'sample': 'random', 'paper_id': pid, 'item_id': it['gold_id'], 'name': it.get('name', ''),
                         'value': json.dumps(it.get('value'), ensure_ascii=False), 'unit': it.get('unit', ''),
                         'operator': it.get('operator', ''), 'role': it.get('role', ''),
                         'pages': ' '.join(map(str, it.get('acceptable_pages') or [])),
                         'evidence_quote': it.get('evidence_quote', ''), 'verification_note': '',
                         'human_verdict (correct/wrong/unsure)': '', 'human_note': ''})
    for r in findings:
        if r.get('verdict') in ('fix', 'delete', 'add', 'uncertain'):
            rows.append({'sample': 'changed_or_uncertain', 'paper_id': r['paper_id'], 'item_id': r.get('item_id', ''),
                         'name': '', 'value': json.dumps(r.get('changes') or {}, ensure_ascii=False)[:300], 'unit': '',
                         'operator': r.get('verdict'), 'role': '', 'pages': str(r.get('page', '')),
                         'evidence_quote': '', 'verification_note': r.get('reason', ''),
                         'human_verdict (correct/wrong/unsure)': '', 'human_note': ''})
    with open(SPOT / 'spot_check_sheet.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    n_rand = sum(r['sample'] == 'random' for r in rows)
    (SPOT / 'README.md').write_text(
        '# Human spot-check of the assistant-verified held-out gold\n\n'
        f'`spot_check_sheet.csv` has {n_rand} randomly sampled items (seed {SEED}: {PER_PAPER_Q} quantities + '
        f'{PER_PAPER_T} text item per paper) and {len(rows) - n_rand} items the verification changed, deleted, added or '
        'left uncertain. For each row open the paper at the given page and fill `human_verdict` with correct / wrong / '
        'unsure. The share of `wrong` in the random rows estimates the error rate of the verified gold; report it '
        'with the held-out scores. Until this is done the held-out gold is labelled '
        '`reviewed_assistant_verification` (checked by an AI assistant, not by a human).\n', encoding='utf-8')
    print('spot-check rows', len(rows), 'random', n_rand)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    apply(ap.parse_args().dry_run)
