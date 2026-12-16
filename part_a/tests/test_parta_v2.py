"""CPU tests for Part A v2 (no model, no gold). Run: python -m pytest -q tests/test_parta_v2.py"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import assemble, export_brief_v2, names, probe_descriptive as pd  # noqa: E402
from parta.prepare_v2 import ref_label  # noqa: E402

PACK = {'paper_id': 'demo', 'included_pages': 2, 'sources': [
    {'source_id': 's1', 'page': 1, 'kind': 'text', 'label': 'text', 'section': 'Abstract', 'ref_label': None,
     'text': 'This paper presents a two-stage operational amplifier with Miller compensation for low-power sensors.'},
    {'source_id': 's2', 'page': 2, 'kind': 'text', 'label': 'text', 'section': 'IV. Measurement Results',
     'ref_label': None, 'text': 'The amplifier draws 10 uW from a 1 V supply and its measured DC gain is 70 dB.'},
    {'source_id': 's3', 'page': 2, 'kind': 'figure', 'label': 'picture', 'section': 'II. Proposed Circuit',
     'ref_label': 'Fig. 2', 'text': 'Fig. 2. Schematic of the proposed two-stage amplifier.', 'image_path': None},
]}
PAPER = {'paper_id': 'demo', 'sha256': 'x' * 64}
PROV = {'pipeline_version': 'test', 'model_id': 'm', 'model_revision': 'r', 'method': 'structured',
        'config_sha256': 'c', 'generated_at': 't'}


def fact(name, value, unit, role, quote, source='s2', page=2):
    return {'id': 'f', 'category': 'reported_results', 'name': name, 'value': value, 'unit': unit, 'operator': '=',
            'role': role, 'conditions': '', 'status': 'supported',
            'evidence': [{'source_id': source, 'page': page, 'quote': quote}]}


def drow(field, value, quote, figure=''):
    ctx = pd.build_context(PACK, 'structured')
    return pd.check_items([{'field': field, 'value': value, 'figure': figure, 'quote': quote}], ctx, PACK)[0]


def test_ref_label():
    assert ref_label('Fig. 3. Measured gain') == 'Fig. 3'
    assert ref_label('FIGURE 12 Layout') == 'Fig. 12'
    assert ref_label('TABLE II. Comparison') == 'Table II'
    assert ref_label('The circuit') is None


def test_family_and_alias():
    assert names.family_of('A wide-input LDO regulator') == 'ldo'
    assert names.family_of('two-stage operational amplifier') == 'op_amp'
    assert names.family_of('52-73 GHz low-noise amplifier') == 'lna'
    assert names.canonical('technology') == 'process_node'
    assert names.canonical('GBW') == 'unity_gain_bandwidth'


def test_descriptive_quote_anchoring():
    ok = drow('circuit_type', 'two-stage operational amplifier', 'presents a two-stage operational amplifier')
    assert pd.supported(ok) and ok['evidence']['section'] == 'Abstract'
    bad = drow('circuit_type', 'folded cascode', 'presents a folded cascode amplifier')
    assert not pd.supported(bad) and 'quote_not_found' in bad['flags']
    fig = drow('topology', 'two-stage Miller', 'Schematic of the proposed two-stage amplifier', figure='Fig. 2')
    assert fig['figure_source_id'] == 's3'


def test_parse_items_rejects_bare_object():
    with pytest.raises(ValueError):
        pd.parse_items('{}')
    assert pd.parse_items('```json\n{"items": []}\n```') == []


def build_task():
    facts = [fact('dc_gain', 70, 'dB', 'reported_measurement', 'its measured DC gain is 70 dB'),
             fact('supply_voltage', 1, 'V', 'implementation', 'from a 1 V supply'),
             fact('power_consumption', 10, 'uW', 'reported_measurement', 'draws 10 uW')]
    rows = [drow('circuit_type', 'two-stage operational amplifier', 'presents a two-stage operational amplifier'),
            drow('topology', 'two-stage Miller-compensated', 'two-stage operational amplifier with Miller compensation'),
            drow('function', 'amplifier for low-power sensors', 'Miller compensation for low-power sensors')]
    return assemble.assemble(PAPER, PACK, facts, rows, PROV)


def test_measured_never_objective_and_buckets():
    task = build_task()
    assert task['objectives'] == []
    assert [q['name'] for q in task['constraints']] == ['supply_voltage']
    assert {q['name'] for q in task['reported_results']['measured']} == {'dc_gain', 'power_consumption'}
    ev = task['constraints'][0]['evidence'][0]
    assert ev['section'] == 'IV. Measurement Results'


def test_missing_information_and_schema():
    task = build_task()
    missing = {m['item']: m['status'] for m in task['missing_information']}
    assert missing['design_objectives'] == 'reported_only_no_target'
    assert missing['phase_margin'] == 'not_stated' and 'dc_gain' not in missing
    assert task['circuit_type']['family'] == 'op_amp'
    check = assemble.validate(task)
    assert check['schema_valid'], check['schema_errors']
    brief = export_brief_v2.render(task)
    assert 'Missing information' in brief and 'p. 2, IV. Measurement Results' in brief


def test_assembly_on_saved_v3b_dev_outputs():
    """Offline smoke: assemble existing v3b numeric candidates (no descriptive rows) for both dev papers."""
    for pid in ['ota_2508_05499', 'ldo_2507_20522']:
        pack_path = ROOT / 'data/prepared_v2' / pid / 'structured.json'
        cand = ROOT / 'results/pagewise_dev_v3b' / pid / 'structured/numeric_candidates.json'
        if not (pack_path.exists() and cand.exists()):
            pytest.skip('prepared_v2 or v3b outputs not present')
        paper = next(p for p in a.load_json(ROOT / 'data/manifest.json')['papers'] if p['paper_id'] == pid)
        task = assemble.assemble(paper, a.load_json(pack_path), a.load_json(cand)['facts'], [], PROV)
        check = assemble.validate(task)
        assert check['schema_valid'], check['schema_errors']
        assert task['objectives'] == [] or all(o.get('role', 'design_requirement') == 'design_requirement'
                                               for o in task['objectives'] if 'name' in o)


def test_descriptive_v2_anchor_tolerates_hyphenation():
    from parta import probe_descriptive_v2 as d2
    ctx = {'paper_id': 'demo', 'sources': [{'source_id': 's1', 'page': 1, 'kind': 'text',
                                            'text': 'A four-stage OTA for ultra-\nlow power sensing nodes.'}]}
    items = [{'field': 'function', 'value': 'OTA', 'figure': '', 'quote': 'A four-stage OTA for ultra-low power sensing'},
             {'field': 'function', 'value': 'x', 'figure': '', 'quote': 'a two-stage op amp'}]
    rows = d2.check_items(items, ctx, ctx)
    assert d2.supported(rows[0]) and not d2.supported(rows[1])


def test_descriptive_v3_word_order_anchor_on_interleaved_columns():
    from parta import probe_descriptive_v3 as d3
    text = ('  Abstract— A four-stage operational transconductance amplifier  N-1 compensation capacitors. While\n'
            '(OTA) for ultra-low-power applications  is introduced in  this   each capacitor in NMC is\n')
    ctx = {'paper_id': 'demo', 'sources': [{'source_id': 'p1', 'page': 1, 'kind': 'text', 'text': text}]}
    items = [{'field': 'circuit_type', 'value': 'OTA', 'figure': '',
              'quote': 'A four-stage operational transconductance amplifier (OTA) for ultra-low-power applications'},
             {'field': 'function', 'value': 'x', 'figure': '', 'quote': 'A two-stage amplifier for ultra-low-power radios'}]
    rows = d3.check_items(items, ctx, ctx)
    assert d3.supported(rows[0]) and 'anchored_word_order' in rows[0]['flags']
    assert not d3.supported(rows[1])
