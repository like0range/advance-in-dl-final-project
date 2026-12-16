"""Stage T: numeric claims from the "This work" column of image-only tables (one model call per accepted table).

Input: one table of data/table_ocr_v4/<paper>.json with status 'accepted' (parta.table_ocr_v4).
The model sees the table crop and the OCR'd This-work column as numbered rows "[row] label | cell" and returns one
JSON object per numeric cell. The model only names and types the numbers; code decides what is kept:

  * the row must be one of the listed rows;
  * every number of the value must be printed literally in that row's This-work cell (after OCR digit repair);
  * the unit must be a valid unit (part_a.numeric_base) and its letters must appear in the cell or the row label
    (case-insensitive: OCR often lowercases units); '%' must appear; a unitless value is allowed only for names
    that are ratios / counts;
  * role must be implementation, reported_measurement, reported_simulation, reported_result_unspecified or
    test_definition. A table cell is never a design requirement (it is turned into reported_result_unspecified).
Kept claims become Stage N style facts (anchor 'table_ocr_v4', quote = "label | cell") ; every rejected claim is
kept with its reason in the audit.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import names  # noqa: E402

VERSION = 'stage_t_v1.1'
MAX_NEW = 1536
ROLES = {'implementation', 'reported_measurement', 'reported_simulation', 'reported_result_unspecified',
         'test_definition'}
UNITLESS_OK = re.compile(r'ratio|resolution|bits?|enob|number|count|stages?|fom|figure_of_merit|gain_ratio|'
                         r'conversion|order|channels?|ways?|levels?', re.I)
PREFERRED = sorted({n for v in names.QUANTITY_CHECKLIST.values() for n in v})

INSTRUCTIONS = f"""You read one table from an analog/mixed-signal circuit paper.
You get the table image and the OCR text of the column that reports THIS paper's own design, one numbered row per line:
[row] row label | cell of this design
For every row whose cell contains a numerical specification, return one JSON object:
{{"row": <row number>, "name": "<snake_case specification name>", "value": <number, or [low, high] for a range>,
 "unit": "<unit as printed, e.g. mW, dB, %, V, nm, mm^2, MHz, ppm/C; empty string if none>",
 "operator": "=" | "<" | ">" | "<=" | ">=" | "~" | "range",
 "role": "implementation" | "reported_measurement" | "reported_simulation" | "reported_result_unspecified" | "test_definition",
 "conditions": "<conditions printed in the row label or cell, else empty string>"}}
Rules: use only the listed rows and only this design's cell; copy numbers exactly as printed in the cell (fix only
obvious OCR letter/digit confusions visible in the image); one object per number; skip rows with no number;
implementation = process, supply, area, component values of the built circuit; results of the circuit are
reported_measurement unless the table says simulated. Prefer these names when they fit: {', '.join(PREFERRED)}.
Return only a JSON list of objects."""


def render(table):
    lines = [f"Table: {table.get('ref_label') or ''} {table.get('caption') or ''}".strip(),
             'Column of this design (row label | cell):']
    lines += [f"[{r['row']}] {r['label']} | {r['cell']}" for r in table['rows']]
    return '\n'.join(lines)


def parse(raw):
    text = raw.strip()
    text = re.sub(r'^```(?:json)?\s*|\s*```\s*$', '', text)
    start, end = text.find('['), text.rfind(']')
    if start < 0 or end <= start:
        raise ValueError('no JSON list in response')
    data = json.loads(text[start:end + 1])
    if not isinstance(data, list):
        raise ValueError('expected a JSON list')
    return [d for d in data if isinstance(d, dict)]


def _literals(v):
    s = f'{v:g}' if isinstance(v, float) else str(v)
    out = {s}
    if s.startswith('0.'):
        out.add(s[1:])
    if s.startswith('-0.'):
        out.add('-' + s[2:])
    if isinstance(v, (int, float)) and float(v).is_integer():
        out.add(str(int(v)))
    return out


_CELL_NUM = re.compile(r'(?<![\d.])-?\d+(?:\.\d+)?(?![\d])')


def number_in(v, text):
    """True if the cell holds this number: as printed, or numerically equal (0.0470 == 0.047)."""
    if any(re.search(r'(?<![\d.])' + re.escape(lit) + r'(?![\d])', text) for lit in _literals(v)):
        return True
    try:
        x = float(v)
    except (TypeError, ValueError):
        return False
    return any(abs(abs(float(n)) - abs(x)) <= 1e-9 * max(abs(x), 1.0) and (float(n) < 0) == (x < 0)
               for n in _CELL_NUM.findall(text))


def _unit_letters(unit):
    u = str(unit or '').replace('µ', 'u').replace('μ', 'u').replace('Ω', 'ohm').replace('°', '')
    return re.sub(r'[^a-z%]', '', u.lower())


def check(claim, table):
    """Return (fact or None, reason)."""
    rows = {r['row']: r for r in table['rows']}
    try:
        row = rows[int(claim.get('row'))]
    except Exception:
        return None, 'row_not_listed'
    value, unit = claim.get('value'), str(claim.get('unit') or '').strip()
    values = value if isinstance(value, list) else [value]
    if not values or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
        return None, 'value_not_numeric'
    cell = a.normalized_text(row['cell'])
    if not all(number_in(v, cell) for v in values):
        return None, 'value_not_in_this_work_cell'
    try:
        a.numeric_base(value if isinstance(value, list) else values[0], unit)
    except Exception:
        return None, 'unit_invalid'
    letters = _unit_letters(unit)
    where = _unit_letters(row['label'] + ' ' + row['cell'])
    name = str(claim.get('name') or '').strip()
    if not name:
        return None, 'no_name'
    if letters:
        if letters not in where:
            return None, 'unit_not_in_row'
    elif not UNITLESS_OK.search(name):
        return None, 'unitless_value_for_dimensional_name'
    role = claim.get('role')
    notes = []
    if role == 'design_requirement':
        role, notes = 'reported_result_unspecified', ['table cell is not a requirement: role set to reported_result_unspecified']
    if role not in ROLES:
        return None, 'role_invalid'
    op = claim.get('operator') or '='
    if isinstance(value, list) and len(value) == 2:
        op = 'range'
    fact = {'category': 'table_ocr', 'name': name, 'value': value, 'unit': unit, 'operator': op, 'role': role,
            'conditions': str(claim.get('conditions') or '').strip(), 'status': 'supported', 'anchor': 'table_ocr_v4',
            'evidence': [{'source_id': table['source_id'] + '_ocr4', 'page': table['page'],
                          'quote': f"{row['label']} | {row['cell']}".strip(' |')}]}
    if notes:
        fact['normalization'] = notes
    return fact, 'kept'


def pseudo_source(table):
    """Evidence source for assemble's section / figure-label lookup."""
    return {'source_id': table['source_id'] + '_ocr4', 'page': table['page'], 'kind': 'table_ocr_v4',
            'label': 'table_ocr_v4', 'section': table.get('section'), 'ref_label': table.get('ref_label'),
            'image_path': table.get('image_path'), 'text': render(table)}


def run_table(model, table, out_dir):
    """One model call (resumable via raw_response.txt), then checks. Returns (facts, audit rows, meta)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path, meta = out_dir / 'raw_response.txt', {}
    if raw_path.exists():
        raw = raw_path.read_text(encoding='utf-8')
        meta['origin'] = 'saved_response'
    else:
        content = [{'type': 'text', 'text': render(table)}, {'type': 'image', 'image': str(ROOT / table['image_path'])}]
        raw, meta = model.generate(INSTRUCTIONS, content, MAX_NEW)
        if raw is None:
            a.save_json(out_dir / 'state.json', dict(status='failed', **meta))
            return [], [], meta
        raw_path.write_text(raw, encoding='utf-8')
    try:
        claims = parse(raw)
    except Exception as exc:
        a.save_json(out_dir / 'state.json', dict(status='parse_failed', error=str(exc), **meta))
        return [], [], meta
    facts, audit = [], []
    for c in claims:
        fact, reason = check(c, table)
        audit.append({'claim': c, 'result': reason})
        if fact:
            facts.append(fact)
    a.save_json(out_dir / 'checked.json', audit)
    a.save_json(out_dir / 'state.json', dict(status='finished', claims=len(claims), kept=len(facts), **meta))
    return facts, audit, meta
