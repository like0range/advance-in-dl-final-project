"""Stage D: paper-level descriptive design-task fields, each with a verbatim, mechanically checked quote.

One generation per paper over a compact context. Fields: circuit_type, function, topology,
design_asset, port, design_variable, test_condition, design_objective. Numbers are not
extracted here (Stage N does that); a design_objective here is a stated qualitative goal.
Every item's quote must occur in the supplied context sources; otherwise the item is
kept only in the audit file as unsupported. Nothing is repaired or filled in.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a as a  # noqa: E402

FIELDS = ['circuit_type', 'function', 'topology', 'design_asset', 'port', 'design_variable', 'test_condition',
          'design_objective']
CONTEXT_SECTIONS = re.compile(r'abstract|introduction|conclusion|proposed|architecture|circuit|design|'
                              r'implementation|measurement|experimental|simulation|result', re.I)
MAX_SOURCE_CHARS = 1500
MAX_CONTEXT_CHARS = 30000

INSTRUCTIONS = '''You read evidence from ONE analog-circuit research paper and record what
the paper states about its main proposed circuit. Return exactly one JSON object:
{"items": [ ... ]}. If nothing is stated for a field, omit that field; never guess.
Each item has exactly these keys: field, value, figure, quote.
- field is one of:
  circuit_type      what kind of circuit it is (e.g. "two-stage op-amp", "LDO regulator")
  function          what the circuit does / is for, in one short phrase
  topology          the architecture or topology name (e.g. "folded cascode", "dual-stage
                    error amplifier with ripple cancellation")
  design_asset      a stated process/PDK, device models, netlist or simulator availability
  port              a named external terminal or signal (e.g. "VIN", "VOUT", "RF input")
  design_variable   a circuit element or parameter the designer sizes or tunes (e.g.
                    "compensation capacitor Cc", "bias current", "transistor W/L")
  test_condition    how results were obtained: analysis type, corner, temperature,
                    stimulus, load, measurement setup, simulator
  design_objective  a stated design goal or requirement in words (e.g. "high PSRR at high
                    frequency"). A reported measurement is NOT an objective.
- value: short text copied or condensed from the paper. Do not add numbers or facts that
  are not in the quote.
- figure: the figure label that shows this item (e.g. "Fig. 2") if the evidence names one,
  otherwise "".
- quote: a verbatim continuous passage copied from the supplied evidence that supports the
  item. Do not paraphrase. Do not invent a quote.
Statements about other works or cited references do not count. Report each distinct item
once. Return the populated object, never a schema.'''


def build_context(pack, method):
    """Pick the sources Stage D reads. Structured: section-aware selection; plain: first/last pages."""
    sources = pack['sources']
    if method == 'plain':
        last = max(s['page'] for s in sources)
        chosen = [s for s in sources if s['page'] in (1, 2, last)]
    else:
        chosen = []
        for s in sources:
            sec = s.get('section') or ''
            if s['page'] == 1 or s['kind'] in ('figure', 'table') or s.get('label') in ('caption', 'section_header') \
                    or CONTEXT_SECTIONS.search(sec):
                chosen.append(s)
    context, used = [], 0
    for s in chosen:
        text = s['text'] if s['kind'] != 'table' else '\n'.join(s['text'].splitlines()[:4])
        text = text[:MAX_SOURCE_CHARS]
        if used + len(text) > MAX_CONTEXT_CHARS:
            break
        used += len(text)
        context.append(dict(s, text=text))
    return {'paper_id': pack['paper_id'], 'sources': context}


def render(context):
    out = []
    for s in context['sources']:
        tag = f"[source_id={s['source_id']} page={s['page']} type={s['kind']}"
        if s.get('section'):
            tag += f" section={s['section'][:60]}"
        if s.get('ref_label'):
            tag += f" label={s['ref_label']}"
        out.append(tag + ']\n' + s['text'])
    return '\n\n'.join(out)


def parse_items(raw):
    text = raw.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```\s*$', '', text)
    data = json.loads(text)
    items = data.get('items') if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError('Expected {"items": [...]}')
    return items


def check_items(items, context, full_pack):
    """Anchor each item's quote in the context; look the source up in the full pack for section/ref."""
    by_id = {s['source_id']: s for s in full_pack['sources']}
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
        nq = a.normalized_text(quote)
        hits = [s for s in context['sources'] if len(nq) >= 12 and nq in a.normalized_text(s['text'])]
        if not hits:
            row['flags'].append('quote_not_found')
        else:
            src = by_id.get(hits[0]['source_id'], hits[0])
            row['evidence'] = {'source_id': src['source_id'], 'page': src['page'], 'section': src.get('section'),
                               'ref_label': src.get('ref_label'), 'quote': quote}
            if len(hits) > 1:
                row['flags'].append('multiple_quote_sources')  # informational; first source cited
        figure = str(item.get('figure', '') or '').strip() if isinstance(item, dict) else ''
        if figure:
            fig_sources = [s for s in full_pack['sources'] if s.get('ref_label') and
                           a.normalized_text(s['ref_label']) == a.normalized_text(figure)]
            row['figure_source_id'] = fig_sources[0]['source_id'] if fig_sources else None
            if not fig_sources:
                row['flags'].append('figure_label_not_found')
        checked.append(row)
    return checked


REJECT = {'incorrect_fields', 'unknown_field', 'empty_value', 'quote_not_found'}


def supported(row):
    return not REJECT.intersection(row['flags'])
