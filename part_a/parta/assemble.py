"""Stage C: deterministic assembly of a v2 design task from checked Stage N and Stage D outputs.

Rules (no model involved):
  * objectives      = numeric claims with role design_requirement + stated design_objective text.
                      A reported measurement/simulation is never promoted to an objective.
  * constraints     = numeric claims with role implementation (supply, process, load, area, ...).
  * test_conditions = numeric claims with role test_definition + test_condition text.
  * reported_results split by role into measured / simulated / unspecified.
  * evidence of every item gains section and figure/table label looked up from the evidence pack.
  * duplicates merged conservatively (merge_pagewise_candidates.merge: same name, role, operator,
    unit-normalised value, compatible conditions); every source kept.
  * items carrying guard warnings (audit_pagewise_guards.review_flags) get status 'ambiguous'.
  * missing_information lists checklist items the paper does not state (parta.names).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from audit_pagewise_guards import review_flags  # noqa: E402
from merge_pagewise_candidates import merge  # noqa: E402
from parta import names  # noqa: E402
from parta.probe_descriptive import supported  # noqa: E402

SCHEMA_PATH = ROOT / 'schemas/design_task.v2.schema.json'
WEAK_ANCHOR = {'multiple_quote_sources', 'anchored_word_order'}  # anchored_word_order: Stage D v3
ROLE_BUCKET = {'reported_measurement': 'measured', 'reported_simulation': 'simulated',
               'reported_result_unspecified': 'unspecified'}


def _evidence(ev, by_id):
    src = by_id.get(ev['source_id'], {})
    return {'source_id': ev['source_id'], 'page': ev['page'], 'section': src.get('section'),
            'ref_label': src.get('ref_label'), 'quote': ev['quote']}


def _quantity(fact, by_id, index):
    flags = review_flags(fact)
    item = {'id': f'q{index}', 'name': names.canonical(fact['name']), 'operator': fact['operator'],
            'value': fact['value'], 'unit': fact.get('unit'), 'conditions': fact.get('conditions') or '',
            'role': fact['role'], 'status': 'ambiguous' if flags else 'supported',
            'evidence': [_evidence(e, by_id) for e in fact['evidence']]}
    if fact.get('statistics'):
        item['statistics'] = fact['statistics']
    if fact.get('source_name'):
        item['source_name'] = fact['source_name']
    if fact.get('normalization'):
        item['normalization'] = fact['normalization']
        if any(n.startswith(('role', 'return loss')) for n in fact['normalization']):
            item['status'] = 'ambiguous'
    if flags:
        item['review_flags'] = flags
    return item


def _text_items(rows, field, prefix):
    out, seen = [], set()
    for row in rows:
        if row['item'].get('field') != field or not supported(row):
            continue
        key = a.normalized_text(row['item']['value'])
        if key in seen:
            continue
        seen.add(key)
        out.append({'id': f'{prefix}{len(out) + 1}', 'field': field, 'value': row['item']['value'].strip(),
                    'status': 'ambiguous' if WEAK_ANCHOR.intersection(row['flags']) else 'supported',
                    'evidence': [row['evidence']]})
    return out


def assemble(paper, pack, numeric_facts, descriptive_rows, provenance, stage_c='v1'):
    """stage_c='v2' first applies parta.normalize (name rules, return loss -> S-parameter, requirement wording)."""
    by_id = {s['source_id']: s for s in pack['sources']}
    if stage_c == 'v2':
        from parta import normalize
        numeric_facts = [normalize.fact(f) for f in numeric_facts]
    facts, _merge_log = merge(numeric_facts)
    quantities = [_quantity(f, by_id, i) for i, f in enumerate(facts, 1)]
    objectives = [q for q in quantities if q['role'] == 'design_requirement']
    constraints = [q for q in quantities if q['role'] == 'implementation']
    test_q = [q for q in quantities if q['role'] == 'test_definition']
    reported = {'measured': [], 'simulated': [], 'unspecified': []}
    for q in quantities:
        if q['role'] in ROLE_BUCKET:
            reported[ROLE_BUCKET[q['role']]].append(q)

    ct_rows = [r for r in descriptive_rows if r['item'].get('field') == 'circuit_type' and supported(r)]
    circuit_type = None
    if ct_rows:
        r = ct_rows[0]
        circuit_type = {'family': names.family_of(r['item']['value']), 'value': r['item']['value'].strip(),
                        'status': 'ambiguous' if 'anchored_word_order' in r['flags'] else 'supported',
                        'evidence': [r['evidence']]}
    fn = _text_items(descriptive_rows, 'function', 'fn')
    topo_rows = [r for r in descriptive_rows if r['item'].get('field') == 'topology' and supported(r)]
    topology = None
    if topo_rows:
        r = topo_rows[0]
        topology = {'value': r['item']['value'].strip(), 'figure': (r['item'].get('figure') or '').strip() or None,
                    'figure_source_id': r.get('figure_source_id'),
                    'status': 'ambiguous' if {'figure_label_not_found', 'anchored_word_order'}.intersection(r['flags']) else 'supported',
                    'evidence': [r['evidence']], 'block_graph': None}

    task = {
        'schema_version': '2.0', 'task_id': paper['paper_id'],
        'source': {'paper_id': paper['paper_id'], 'title': None, 'pdf_sha256': paper['sha256'],
                   'pages_processed': pack['included_pages']},
        'circuit_type': circuit_type, 'function': fn[0] if fn else None, 'topology_ref': topology,
        'objectives': objectives + _text_items(descriptive_rows, 'design_objective', 'ob'),
        'constraints': constraints,
        'test_conditions': test_q + _text_items(descriptive_rows, 'test_condition', 'tc'),
        'design_variables': _text_items(descriptive_rows, 'design_variable', 'dv'),
        'design_assets': _text_items(descriptive_rows, 'design_asset', 'da'),
        'ports': _text_items(descriptive_rows, 'port', 'pt'),
        'reported_results': reported, 'missing_information': [], 'provenance': provenance,
    }
    task['missing_information'] = missing_information(task)
    return task


def missing_information(task):
    missing = []
    family = (task['circuit_type'] or {}).get('family', 'other')
    present = {q['name'] for q in task['constraints'] + task['reported_results']['measured'] +
               task['reported_results']['simulated'] + task['reported_results']['unspecified'] +
               [o for o in task['objectives'] if 'name' in o] + [t for t in task['test_conditions'] if 'name' in t]}
    for qty in names.QUANTITY_CHECKLIST[family]:
        if names.canonical(qty) not in present:  # e.g. input_voltage is canonicalised to supply_voltage
            missing.append({'item': qty, 'status': 'not_stated',
                            'note': f'No supported statement of {qty} was extracted from the processed pages.'})
    if task['circuit_type'] is None:
        missing.append({'item': 'circuit_type', 'status': 'not_stated', 'note': 'Circuit type not extracted with evidence.'})
    if task['topology_ref'] is None:
        missing.append({'item': 'topology_ref', 'status': 'not_stated', 'note': 'No topology statement with evidence.'})
    if not any('name' in o for o in task['objectives']):
        missing.append({'item': 'design_objectives', 'status': 'reported_only_no_target',
                        'note': 'No numeric design target is stated as a requirement; values in reported_results are '
                                'outcomes, not targets.'})
    for field, label in [('test_conditions', 'test conditions'), ('design_variables', 'design variables'),
                         ('design_assets', 'PDK, device models or netlist')]:
        if not task[field]:
            missing.append({'item': field, 'status': 'not_stated', 'note': f'No {label} stated in the processed pages.'})
    return missing


def validate(task):
    import jsonschema
    schema = json.loads(SCHEMA_PATH.read_text(encoding='utf-8'))
    errors = sorted(e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(task))
    units = []
    for bucket in [task['objectives'], task['constraints'], task['test_conditions'],
                   *task['reported_results'].values()]:
        for q in bucket:
            if 'name' in q:
                try:
                    v, base = a.numeric_base(q['value'], q['unit'])
                    units.append({'id': q['id'], 'base_values': v, 'base_unit': base})
                except Exception as exc:
                    units.append({'id': q['id'], 'error': str(exc)})
    return {'schema_valid': not errors, 'schema_errors': errors, 'unit_normalization': units}
