"""Stage N probe v3c = v3b (v1 prompt and parser, v1 checks, v3 post-checks) + table-OCR anchoring.

Used with evidence v3 (parta.prepare_v3), whose 'table_ocr' sources hold the EasyOCR rows of table images.
The prompt is unchanged. Two additions, both deterministic:
1. OCR-row anchoring. If a claim's quote is not found in any source of the page, but exactly one OCR row of a
   table on that page contains every value of the claim as a literal number and shares a word (>= 3 letters)
   with the quote, the quote is replaced by that OCR row (the model's quote is kept in the audit as
   model_quote). This tolerates the model correcting OCR glitches (u/µ, spacing) without accepting values that
   are not printed in the table. The fact carries anchor='ocr_row'.
2. Column check for OCR rows. A value from a comparison table belongs to this circuit only if its cell lies in
   the 'This work' / 'Proposed' column (nearest header cell by x position). No such header in a comparison
   table -> table_target_column_unknown (rejected, as in v3). Non-comparison tables (e.g. a performance summary
   of this circuit only) pass. v3's reference-number guard still applies; the value/unit adjacency test does
   not (units sit in the row label or header of a table).
Rejections are the v3 REJECT set. v1, v3 and v3b are not modified.
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a_grounded_probe as v1  # noqa: E402
import part_a_grounded_probe_v3 as v3  # noqa: E402
from audit_pagewise_guards import review_flags  # noqa: E402

INSTRUCTIONS = v1.INSTRUCTIONS
parse_claims_response = v1.parse_claims_response
NUM = re.compile(r'(?<![\w.])[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')
THIS_WORK = re.compile(r'this\s*work|proposed|\bours\b', re.I)
COMPARISON = re.compile(r'compar|state[- ]of[- ]the[- ]art|prior', re.I)


def _norm(a, text):
    return a.normalized_text(v3._clean(text))


def _nums(a, text):
    out = []
    for m in NUM.finditer(_norm(a, text)):
        try:
            out.append(float(m.group()))
        except ValueError:
            pass
    return out


def _has_all(values, numbers):
    return all(any(math.isclose(v, n, rel_tol=1e-8, abs_tol=1e-12) for n in numbers) for v in values)


def _values(claim):
    v = claim.get('value')
    vals = v if isinstance(v, list) else [v]
    return [x for x in vals if isinstance(x, (int, float)) and not isinstance(x, bool)]


def ocr_rows(page_pack):
    for s in page_pack['sources']:
        if s.get('kind') == 'table_ocr':
            for cells in s.get('ocr_rows', []):
                yield s, cells, ' | '.join(c['text'] for c in cells)


def ocr_anchor(a, claim, page_pack):
    """Return the unique OCR row text that supports the claim, or None."""
    vals = _values(claim)
    if not vals or len(vals) != len(claim['value'] if isinstance(claim.get('value'), list) else [1]):
        return None
    words = {w for w in re.findall(r'[a-z]{3,}', _norm(a, claim.get('quote', '')))}
    hits = []
    for _s, _cells, text in ocr_rows(page_pack):
        if len(_norm(a, text)) < 12 or not _has_all(vals, _nums(a, text)):
            continue
        if words & set(re.findall(r'[a-z]{3,}', _norm(a, text))):
            hits.append(text)
    return hits[0] if len(set(hits)) == 1 else None


def column_check(a, fact, source):
    rows = source.get('ocr_rows', [])
    caption = (source.get('text') or '').split('\n')[0]
    header = next((r for r in rows[:5] if any(THIS_WORK.search(c['text']) for c in r)), None)
    comparison = bool(COMPARISON.search(caption)) or any(re.search(r'\[\d+\]', c['text']) for r in rows[:5] for c in r)
    quote = _norm(a, fact['evidence'][0]['quote'])
    row = next((r for r in rows if _norm(a, ' | '.join(c['text'] for c in r)) == quote), None)
    if header is None:
        return 'table_target_column_unknown' if comparison else None
    if row is None:
        return 'table_target_column_unknown'
    vals = fact['value'] if isinstance(fact['value'], list) else [fact['value']]
    cells = [c for c in row if _has_all(vals, _nums(a, c['text']))] or \
            [c for c in row if any(_has_all([v], _nums(a, c['text'])) for v in vals)]
    if not cells:
        return 'table_target_column_unknown'
    centre = lambda c: (c['x0'] + c['x1']) / 2  # noqa: E731
    target = next(c for c in header if THIS_WORK.search(c['text']))
    for cell in cells:
        nearest = min(header, key=lambda h: abs(centre(h) - centre(cell)))
        if nearest is not target:
            return 'table_value_not_in_target_column'
    return None


def inspect_claims(a, claims, page_pack):
    rewrites = {}
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict) or 'quote' not in claim:
            continue
        nq = a.normalized_text(str(claim.get('quote', '')))
        found = len(nq) >= 12 and any(nq in a.normalized_text(s['text']) for s in page_pack['sources'])
        if not found:
            row = ocr_anchor(a, claim, page_pack)
            if row:
                rewrites[i] = claim['quote']
                claim['quote'] = row
    inspected, anchored = v1.inspect_claims(a, claims, page_pack)
    clean_rows = [r for r in inspected if not r['flags']]
    if len(clean_rows) != len(anchored):
        raise RuntimeError('Unexpected v1 inspection layout; refusing to guess row-fact pairing.')
    by_id = {s['source_id']: s for s in page_pack['sources']}
    kept = []
    for row, fact in zip(clean_rows, anchored):
        source = by_id.get(fact['evidence'][0]['source_id'])
        if source is not None and source.get('kind') == 'table_ocr':
            flags = []
            if 'reference_number_used_as_quantity_review' in review_flags(fact):
                flags.append('reference_number_used_as_quantity')
            col = column_check(a, fact, source)
            if col:
                flags.append(col)
        else:
            flags = v3.extra_flags(a, fact, page_pack)
        row['flags'].extend(flags)
        row['v3_checks'] = flags
        if row['claim_index'] in rewrites:
            row['model_quote'] = rewrites[row['claim_index']]
            fact['anchor'] = 'ocr_row'
            fact['evidence'][0]['model_quote'] = rewrites[row['claim_index']]
        if not v3.REJECT.intersection(flags):
            kept.append(fact)
    for row in inspected:
        if row['claim_index'] in rewrites and 'model_quote' not in row:
            row['model_quote'] = rewrites[row['claim_index']]
    for index, fact in enumerate(kept, 1):
        fact['id'] = f'f{index}'
    return inspected, kept
