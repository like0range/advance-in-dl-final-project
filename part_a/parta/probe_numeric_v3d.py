"""Stage N probe v3d = v3c + typography-tolerant quote anchoring. Prompt and parser unchanged (v1).

Why (dev e4, IEEE papers): 86 of 232 claims were rejected as quote_not_found although the model had copied the
sentence faithfully and only "tidied" text-layer artefacts of IEEE PDFs: 'C ◦' -> '°C', 'mm 2' -> 'mm^2',
'I LOAD' -> 'I_LOAD', '308 Wduring' -> '308 W during'. Exact matching cannot see these.

What: if a quote is not found verbatim, its letters-and-digits skeleton (NFKC, lower case, µ->u, everything that
is not a letter or digit removed) is searched in the skeletons of the page's sources. If it occurs exactly once
on the page (skeleton >= 16 characters with at least one letter), the quote is REPLACED by the exact source span
(the model's quote is kept in the audit as model_quote, fact anchor='text_span'). All v1 checks then run on the
real source text, so a value is accepted only if it is printed literally in the source: a decimal point lost by
the text layer ('-2 07') still rejects '-2.07'. If no unique span is found, v3c's OCR-row anchoring is tried.
One allowance: the v3 value/unit adjacency check also accepts the model's quote for a re-anchored fact, since it
has the same letters and digits as the source span and differs only in symbols/spacing ('ppm/ C ◦' vs 'ppm/°C').
v1, v3, v3b and v3c are not modified.
"""
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a_grounded_probe as v1  # noqa: E402
import part_a_grounded_probe_v3 as v3  # noqa: E402
from audit_pagewise_guards import review_flags  # noqa: E402
from parta import probe_numeric_v3c as v3c  # noqa: E402

INSTRUCTIONS = v1.INSTRUCTIONS
parse_claims_response = v1.parse_claims_response
MIN_SKELETON = 16


def skeleton(text):
    """Letters and digits only, with the index of the original character each one came from."""
    chars, index = [], []
    for i, ch in enumerate(str(text)):
        for c in unicodedata.normalize('NFKC', ch).lower().replace('µ', 'u').replace('μ', 'u'):
            if c.isalnum():
                chars.append(c)
                index.append(i)
    return ''.join(chars), index


def text_span_anchor(quote, page_pack):
    """Return (source_id, exact source span) for a unique skeleton match of the quote on this page, else None."""
    kq, _ = skeleton(quote)
    if len(kq) < MIN_SKELETON or not any(c.isalpha() for c in kq):
        return None
    hits = []
    for s in page_pack['sources']:
        text = s.get('text') or ''
        ks, idx = skeleton(text)
        start = ks.find(kq)
        while start != -1:
            hits.append((s['source_id'], text[idx[start]:idx[start + len(kq) - 1] + 1]))
            start = ks.find(kq, start + 1)
    spans = {span for _sid, span in hits}
    return hits[0] if len(hits) == 1 or (len(spans) == 1 and len({sid for sid, _ in hits}) == 1) else None


def _found(a, quote, page_pack):
    nq = a.normalized_text(str(quote))
    return len(nq) >= 12 and any(nq in a.normalized_text(s['text']) for s in page_pack['sources'])


def inspect_claims(a, claims, page_pack):
    rewrites = {}  # claim index -> (model quote, anchor kind)
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict) or 'quote' not in claim or _found(a, claim.get('quote', ''), page_pack):
            continue
        hit = text_span_anchor(claim.get('quote', ''), page_pack)
        if hit:
            rewrites[i] = (claim['quote'], 'text_span')
            claim['quote'] = hit[1]
            continue
        row = v3c.ocr_anchor(a, claim, page_pack)
        if row:
            rewrites[i] = (claim['quote'], 'ocr_row')
            claim['quote'] = row
    inspected, anchored = v1.inspect_claims(a, claims, page_pack)
    clean_rows = [r for r in inspected if not r['flags']]
    if len(clean_rows) != len(anchored):
        raise RuntimeError('Unexpected v1 inspection layout; refusing to guess row-fact pairing.')
    by_id = {s['source_id']: s for s in page_pack['sources']}
    kept = []
    for row, fact in zip(clean_rows, anchored):
        source = by_id.get(fact['evidence'][0]['source_id'])
        rewrite = rewrites.get(row['claim_index'])
        if source is not None and source.get('kind') == 'table_ocr':
            flags = []
            if 'reference_number_used_as_quantity_review' in review_flags(fact):
                flags.append('reference_number_used_as_quantity')
            col = v3c.column_check(a, fact, source)
            if col:
                flags.append(col)
        else:
            flags = v3.extra_flags(a, fact, page_pack)
            if rewrite and rewrite[1] == 'text_span' and 'value_unit_not_adjacent' in flags:
                model_fact = dict(fact, evidence=[dict(fact['evidence'][0], quote=rewrite[0])])
                if v3._value_unit_adjacent(a, model_fact):
                    flags.remove('value_unit_not_adjacent')
                    row['adjacency_from_model_quote'] = True
        row['flags'].extend(flags)
        row['v3_checks'] = flags
        if rewrite:
            row['model_quote'] = rewrite[0]
            fact['anchor'] = rewrite[1]
            fact['evidence'][0]['model_quote'] = rewrite[0]
        if not v3.REJECT.intersection(flags):
            kept.append(fact)
    for row in inspected:
        if row['claim_index'] in rewrites and 'model_quote' not in row:
            row['model_quote'] = rewrites[row['claim_index']][0]
    for index, fact in enumerate(kept, 1):
        fact['id'] = f'f{index}'
    return inspected, kept
