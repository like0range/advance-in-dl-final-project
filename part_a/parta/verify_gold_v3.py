"""Assistant verification, pass 1 (deterministic): check every held-out gold v3 item against the PDF text layer.

Reads ONLY the paper PDFs and the gold files (no pipeline output exists for held-out papers, none is read).
For every quantity: is its evidence_quote on one of its acceptable_pages (typography-tolerant match), and is
its value printed in that quote? For text items (test conditions, design variables, objectives): do their
keywords occur on the paper's pages? Items that cannot be confirmed from the text layer (e.g. values in tables
that are embedded images) are flagged needs_visual for a page-image check. Writes data/gold_v3_verification/
(pass1_items.csv, pass1_summary.json); never modifies gold.

    python -m parta.verify_gold_v3 [--split test]
"""
import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import fitz  # noqa: E402
import part_a as a  # noqa: E402
from parta.probe_numeric_v3d import skeleton  # noqa: E402

OUT = ROOT / 'data/gold_v3_verification'


def norm(text):
    t = unicodedata.normalize('NFKC', text or '').replace('−', '-').replace('–', '-').replace('—', '-')
    return t.replace('µ', 'u').replace('μ', 'u').lower()


def page_texts(pdf):
    doc = fitz.open(pdf)
    return {i + 1: page.get_text() for i, page in enumerate(doc)}


def value_strings(v):
    """Printed forms of a gold value (number, or both ends of a range)."""
    vals = v if isinstance(v, list) else [v]
    out = []
    for x in vals:
        if not isinstance(x, (int, float)):
            out.append([str(x)])
            continue
        forms = {repr(x), str(x), f'{x:g}'}
        if float(x).is_integer():
            forms.add(str(int(x)))
        forms |= {f.lstrip('-') for f in list(forms)}
        forms |= {f.replace('0.', '.', 1) for f in list(forms) if f.startswith(('0.', '-0.'))}
        out.append(sorted(forms))
    return out


def value_in(v, text):
    t = norm(text)
    digits = lambda s: re.compile(r'(?<![\d.])' + re.escape(s) + r'(?![\d])')  # noqa: E731
    return all(any(digits(f).search(t) for f in forms) for forms in value_strings(v))


def quote_pages(quote, texts):
    """Pages whose text contains the quote (letters-and-digits skeleton, so spacing / ligatures / sub- and
    superscripts do not matter)."""
    sq = skeleton(quote)[0]
    if len(sq) < 6:
        return []
    return [p for p, t in texts.items() if sq in skeleton(t)[0]]


def check_paper(gold, texts):
    rows = []
    pid = gold['paper_id']
    for q in gold.get('quantities', []):
        quote = q.get('evidence_quote', '') or ''
        on = quote_pages(quote, texts)
        acc = q.get('acceptable_pages') or []
        in_quote = value_in(q['value'], quote) if quote else False
        if on and set(on) & set(acc) and in_quote:
            status = 'auto_verified'
        elif on and in_quote:
            status = 'page_mismatch'           # quote is in the paper, but not on a listed page
        elif on and not in_quote:
            status = 'value_not_in_quote'
        else:
            on_any = [p for p in (acc or texts) if value_in(q['value'], texts.get(p, ''))]
            status = 'needs_visual' if not on_any else 'needs_visual_value_on_page'
        rows.append({'paper_id': pid, 'item_id': q['gold_id'], 'kind': 'quantity', 'name': q['name'],
                     'value': json.dumps(q['value']), 'unit': q.get('unit', ''), 'role': q.get('role', ''),
                     'acceptable_pages': ' '.join(map(str, acc)), 'quote_found_on_pages': ' '.join(map(str, on)),
                     'value_in_quote': in_quote, 'status': status, 'evidence_quote': quote[:300]})
    alltext = norm(' '.join(texts.values()))
    for kind in ('test_conditions', 'design_variables', 'stated_objectives'):
        for it in gold.get(kind, []):
            kws = it.get('keywords') or []
            missing = [k for k in kws if norm(k) not in alltext and skeleton(k)[0] not in skeleton(alltext)[0]]
            rows.append({'paper_id': pid, 'item_id': it['gold_id'], 'kind': kind, 'name': '',
                         'value': it['value'][:200], 'unit': '', 'role': '',
                         'acceptable_pages': ' '.join(map(str, it.get('acceptable_pages') or [])),
                         'quote_found_on_pages': '', 'value_in_quote': '',
                         'status': 'auto_verified' if not missing else 'needs_visual',
                         'evidence_quote': 'keywords missing: ' + '; '.join(missing) if missing else ''})
    for key in ('circuit_type', 'function', 'topology'):
        it = gold.get(key) or {}
        kws = it.get('keywords') or []
        missing = [k for k in kws if norm(k) not in alltext]
        rows.append({'paper_id': pid, 'item_id': f'{pid}_{key}', 'kind': key, 'name': '', 'value': str(it.get('value', ''))[:200],
                     'unit': '', 'role': '', 'acceptable_pages': ' '.join(map(str, it.get('acceptable_pages') or [])),
                     'quote_found_on_pages': '', 'value_in_quote': '',
                     'status': 'needs_review_semantic' if not kws or missing else 'auto_verified',
                     'evidence_quote': ('keywords missing: ' + '; '.join(missing)) if missing else ''})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default='test')
    ap.add_argument('--manifest', default='data/manifest_v3.json')
    args = ap.parse_args()
    papers = [p for p in a.load_json(ROOT / args.manifest)['papers'] if p['split'] == args.split]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in papers:
        gold = a.load_json(ROOT / 'data/gold_v3' / f"{p['paper_id']}.json")
        rows += check_paper(gold, page_texts(ROOT / p['pdf']))
    with open(OUT / f'pass1_items_{args.split}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    summ = {}
    for r in rows:
        summ.setdefault(r['paper_id'], {}).setdefault(r['status'], 0)
        summ[r['paper_id']][r['status']] += 1
    tot = {}
    for r in rows:
        tot[r['status']] = tot.get(r['status'], 0) + 1
    json.dump({'split': args.split, 'items': len(rows), 'totals': tot, 'per_paper': summ,
               'created_at': a.utcnow()}, open(OUT / f'pass1_summary_{args.split}.json', 'w'), indent=1)
    print('items', len(rows), tot)
    for pid, s in summ.items():
        print(f'{pid:28s}', s)


if __name__ == '__main__':
    main()
