"""Stage D, version 2 (dev iteration after e1; see IMPROVEMENT_LOG.md).

Changes relative to parta/probe_descriptive.py (v1, unchanged and still used by e1):
  1. Quote anchoring compares an alphanumeric-only form of quote and source, so PDF line-break
     hyphenation ("ultra-\\nlow") and punctuation/spacing differences no longer reject verbatim quotes.
     A quote must still contain >= 20 alphanumeric characters and occur in one supplied source.
  2. Plain-text context keeps up to 6000 characters per page (v1 cut each page at 1500, i.e. most
     of pages 2 and last were never shown).
  3. The prompt asks for EVERY distinct test condition and design variable as separate items, and for
     exactly one circuit_type / function / topology item. Same output format and field set.
Item checks, REJECT flags and supported() are otherwise identical to v1.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a as a  # noqa: E402
from parta import probe_descriptive as v1  # noqa: E402
from parta.probe_descriptive import FIELDS, REJECT, parse_items, render, supported  # noqa: E402,F401

PLAIN_MAX_SOURCE_CHARS = 6000
MIN_ANCHOR = 20

INSTRUCTIONS = '''You read evidence from ONE analog-circuit research paper and record what
the paper states about its main proposed circuit. Return exactly one JSON object:
{"items": [ ... ]}. If nothing is stated for a field, omit that field; never guess.
Each item has exactly these keys: field, value, figure, quote.
- field is one of:
  circuit_type      ONE item: what kind of circuit it is (e.g. "four-stage OTA", "LDO regulator")
  function          ONE item: what the circuit is and does, in one phrase (e.g. "low-power
                    four-stage OTA for a wide load-capacitance range")
  topology          ONE item: the architecture with its key techniques (e.g. "folded-cascode
                    input stage with single Miller capacitor and feed-forward stage")
  design_asset      each stated process/PDK, device model, netlist or simulator
  port              each named external terminal or signal (e.g. "VIN", "VOUT", "RF input")
  design_variable   EVERY circuit element or parameter the designer sizes or tunes, one item
                    each (e.g. "compensation capacitor Cc", "bias current", "transistor W/L",
                    "feedback resistors R1 and R2", "stage transconductance gm2")
  test_condition    EVERY distinct way results were obtained, one item each: each analysis or
                    measurement (e.g. "load transient from 50 uA to 4 mA", "AC open-loop
                    response with 10 pF load", "PSRR across process corners", "temperature
                    sweep -40 to 125 C", "Monte Carlo", "noise measurement", "measured on N chips")
  design_objective  each stated design goal or requirement in words (e.g. "high PSRR at high
                    frequency"). A reported measurement is NOT an objective.
- value: short text copied or condensed from the paper. Do not add numbers or facts that
  are not in the quote.
- figure: the figure label that shows this item (e.g. "Fig. 2") if the evidence names one,
  otherwise "".
- quote: a verbatim continuous passage (one sentence or less) copied from the supplied
  evidence that supports the item. Do not paraphrase. Do not invent a quote.
Statements about other works or cited references do not count. Report each distinct item
once. Return the populated object, never a schema.'''


def anchor_key(text):
    t = a.normalized_text(text)
    t = re.sub(r'-\s+', '', t)  # undo line-break hyphenation before stripping punctuation
    return re.sub(r'[^a-z0-9]', '', t)


def build_context(pack, method):
    if method != 'plain':
        return v1.build_context(pack, method)
    last = max(s['page'] for s in pack['sources'])
    context, used = [], 0
    for s in pack['sources']:
        if s['page'] not in (1, 2, last):
            continue
        text = s['text'][:PLAIN_MAX_SOURCE_CHARS]
        if used + len(text) > v1.MAX_CONTEXT_CHARS:
            break
        used += len(text)
        context.append(dict(s, text=text))
    return {'paper_id': pack['paper_id'], 'sources': context}


def check_items(items, context, full_pack):
    by_id = {s['source_id']: s for s in full_pack['sources']}
    keyed = [(s, anchor_key(s['text'])) for s in context['sources']]
    checked = []
    for i, item in enumerate(items):
        row = {'index': i, 'item': item, 'flags': [], 'evidence': None}
        if not isinstance(item, dict) or set(item) != {'field', 'value', 'figure', 'quote'}:
            row['flags'].append('incorrect_fields')
        field = item.get('field') if isinstance(item, dict) else None
        if field not in FIELDS:
            row['flags'].append('unknown_field')
        value = str(item.get('value', '')).strip() if isinstance(item, dict) else ''
        if not value:
            row['flags'].append('empty_value')
        quote = str(item.get('quote', '')) if isinstance(item, dict) else ''
        qk = anchor_key(quote)
        hits = [s for s, k in keyed if len(qk) >= MIN_ANCHOR and qk in k]
        if not hits:
            row['flags'].append('quote_not_found')
        else:
            src = by_id.get(hits[0]['source_id'], hits[0])
            row['evidence'] = {'source_id': src['source_id'], 'page': src['page'], 'section': src.get('section'),
                               'ref_label': src.get('ref_label'), 'quote': quote}
            if len(hits) > 1:
                row['flags'].append('multiple_quote_sources')
        figure = str(item.get('figure', '') or '').strip() if isinstance(item, dict) else ''
        if figure:
            fig_sources = [s for s in full_pack['sources'] if s.get('ref_label') and
                           a.normalized_text(s['ref_label']) == a.normalized_text(figure)]
            row['figure_source_id'] = fig_sources[0]['source_id'] if fig_sources else None
            if not fig_sources:
                row['flags'].append('figure_label_not_found')
        checked.append(row)
    return checked
