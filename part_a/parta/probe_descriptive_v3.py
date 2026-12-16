"""Stage D, version 3 (dev iteration after e2; see IMPROVEMENT_LOG.md).

Same prompt and context as v2. One change: when the contiguous (alphanumeric-only) anchor fails, the quote
may be anchored by an ORDER-PRESERVING WORD MATCH: every word of the quote occurs in the same source in the
same order, inside a window of at most 2 x (quote words) + 10 words. This recovers verbatim sentences from
the plain-text evidence, whose PyMuPDF layout text interleaves the two PDF columns line by line, so that a
sentence is never contiguous there. Such items carry the flag 'anchored_word_order' and are assembled with
status 'ambiguous' (not 'supported'). Quotes shorter than 6 words cannot use this route.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a as a  # noqa: E402
from parta import probe_descriptive_v2 as v2  # noqa: E402
from parta.probe_descriptive import FIELDS, REJECT, parse_items, render, supported  # noqa: E402,F401

INSTRUCTIONS = v2.INSTRUCTIONS
build_context = v2.build_context
MIN_WORDS = 6


def words(text):
    t = re.sub(r'-\s+', '', a.normalized_text(text))
    return re.findall(r'[a-z0-9]+', t)


def word_order_anchor(quote_words, source_words):
    n = len(quote_words)
    if n < MIN_WORDS:
        return False
    limit = 2 * n + 10
    for start, w in enumerate(source_words):
        if w != quote_words[0]:
            continue
        j, pos = 1, start + 1
        while j < n and pos < len(source_words) and pos - start < limit:
            if source_words[pos] == quote_words[j]:
                j += 1
            pos += 1
        if j == n:
            return True
    return False


def check_items(items, context, full_pack):
    rows = v2.check_items(items, context, full_pack)
    by_id = {s['source_id']: s for s in full_pack['sources']}
    src_words = [(s, words(s['text'])) for s in context['sources']]
    for row in rows:
        if 'quote_not_found' not in row['flags'] or not isinstance(row['item'], dict):
            continue
        qw = words(row['item'].get('quote', ''))
        hits = [s for s, sw in src_words if word_order_anchor(qw, sw)]
        if hits:
            src = by_id.get(hits[0]['source_id'], hits[0])
            row['flags'].remove('quote_not_found')
            row['flags'].append('anchored_word_order')
            row['evidence'] = {'source_id': src['source_id'], 'page': src['page'], 'section': src.get('section'),
                               'ref_label': src.get('ref_label'), 'quote': row['item'].get('quote', '')}
    return rows
