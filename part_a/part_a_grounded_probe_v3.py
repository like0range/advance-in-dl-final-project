"""Pagewise probe v3 = v2 prompt + extra mechanical post-checks (development; see IMPROVEMENT_LOG.md).

Same INSTRUCTIONS as v2, so v3 can re-check saved v2 raw responses on CPU
(run_pagewise_split.py --reprocess-from results/pagewise_dev_v2). Added checks:
  * reject reference_number_used_as_quantity   - "(12)" after equation/fig/table
  * reject value_unit_not_adjacent             - text quote must show the value
                                                  followed by a unit of the claimed dimension
  * reject table_value_not_in_target_column     - Docling table: value must sit in the
                                                  "This work"/proposed column of the quoted row
  * reject table_target_column_unknown          - multi-column table, no this-work column
  * reject comparison_row_unverifiable          - plain-text quote that looks like a
                                                  numeric comparison-table row
  * review flag (kept) capability_labeled_requirement_review
Rejected claims stay in all_claims_with_checks.json with their flags. Values,
units and roles are never edited.
"""
import math
import re
import unicodedata

import part_a_grounded_probe_v2 as v2
from audit_pagewise_guards import review_flags

INSTRUCTIONS = v2.INSTRUCTIONS
parse_claims_response = v2.parse_claims_response

NUMBER = re.compile(r'(?<![\w.])[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')
UNIT_TOKEN = re.compile(r'[\s\-\u00a0\u2009\u202f]{0,2}([A-Za-zµμΩ°%/²³^0-9]{1,12})')
TARGET_HEADER = re.compile(r'this\s*work|proposed|\bours\b', re.I)
REJECT = {'reference_number_used_as_quantity', 'value_unit_not_adjacent', 'table_value_not_in_target_column',
          'table_target_column_unknown', 'comparison_row_unverifiable'}


def _clean(text):
    text = unicodedata.normalize('NFKC', str(text)).replace('−', '-').replace('–', '-')
    return text.replace('µ', 'u').replace('μ', 'u')


def _numbers(text):
    out = []
    for m in NUMBER.finditer(text):
        try:
            out.append((float(m.group()), m.end()))
        except ValueError:
            pass
    return out


def _same(x, y):
    return math.isclose(x, y, rel_tol=1e-8, abs_tol=1e-12)


def _value_unit_adjacent(a, fact):
    unit = str(fact.get('unit') or '').strip()
    try:
        _, want = a.numeric_base(1, unit)
    except Exception:
        return True  # v1 already flags invalid units; nothing more to check here
    if want == 'dimensionless' and unit != '%':
        return True  # counts and ratios carry no unit to look for
    values = fact['value'] if isinstance(fact['value'], list) else [fact['value']]
    quote = _clean(fact['evidence'][0]['quote'])
    for target in values[::-1]:  # "5 to 48 V": the unit usually follows the last bound
        for number, end in _numbers(quote):
            if not _same(number, target):
                continue
            m = UNIT_TOKEN.match(quote, end)
            if not m:
                continue
            token = m.group(1)
            for cut in range(len(token), 0, -1):
                piece = token[:cut]
                if want in ('dB', 'dBm', 'dBc', 'dBc/Hz'):
                    if piece == want:
                        return True
                    continue
                try:
                    if a.numeric_base(1, piece)[1] == want:
                        return True
                except Exception:
                    continue
    return False


def _table_rows(text):
    rows = []
    for line in str(text).splitlines():
        line = line.strip()
        if line.startswith('|') and not re.fullmatch(r'\|[\s:\-|]+\|?', line):
            rows.append([c.strip() for c in line.strip('|').split('|')])
    return rows


def _table_check(fact, source):
    rows = _table_rows(source['text'])
    if len(rows) < 2:
        return None
    header, body = rows[0], rows[1:]
    if len(header) <= 2:
        target = 1
    else:
        hits = [i for i, h in enumerate(header) if TARGET_HEADER.search(h)]
        if len(hits) != 1:
            return 'table_target_column_unknown'
        target = hits[0]
    quote = _clean(fact['evidence'][0]['quote']).lower()
    matches = [r for r in body if r and _clean(r[0]).lower() and _clean(r[0]).lower() in quote]
    if not matches:
        return 'table_value_not_in_target_column'
    values = fact['value'] if isinstance(fact['value'], list) else [fact['value']]
    for row in matches:
        if target < len(row):
            cell = [n for n, _ in _numbers(_clean(row[target]))]
            if all(any(_same(v, n) for n in cell) for v in values):
                return None
    return 'table_value_not_in_target_column'


def extra_flags(a, fact, page_pack):
    flags = []
    source = next((s for s in page_pack['sources'] if s['source_id'] == fact['evidence'][0]['source_id']), None)
    guard = review_flags(fact)
    if 'reference_number_used_as_quantity_review' in guard:
        flags.append('reference_number_used_as_quantity')
    if 'reported_capability_labeled_requirement_review' in guard:
        flags.append('capability_labeled_requirement_review')
    is_table = source is not None and source.get('kind') == 'table'
    if is_table:
        result = _table_check(fact, source)
        if result:
            flags.append(result)
    else:
        if 'comparison_row_target_column_unverified' in guard:
            flags.append('comparison_row_unverifiable')
        elif not _value_unit_adjacent(a, fact):
            flags.append('value_unit_not_adjacent')
    return flags


def inspect_claims(a, claims, page_pack):
    inspected, anchored = v2.inspect_claims(a, claims, page_pack)
    clean_rows = [r for r in inspected if not r['flags']]
    if len(clean_rows) != len(anchored):
        raise RuntimeError('Unexpected v1/v2 inspection layout; refusing to guess row-fact pairing.')
    kept = []
    for row, fact in zip(clean_rows, anchored):
        flags = extra_flags(a, fact, page_pack)
        row['flags'].extend(flags)
        row['v3_checks'] = flags
        if not REJECT.intersection(flags):
            kept.append(fact)
    for index, fact in enumerate(kept, 1):
        fact['id'] = f'f{index}'
    return inspected, kept
