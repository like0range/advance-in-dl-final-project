"""CPU tests for Stage N probe v3d (typography-tolerant quote anchoring on top of v3c)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import probe_numeric_v3d as p  # noqa: E402

PACK = {'paper_id': 'x', 'sources': [
    {'source_id': 't1', 'page': 9, 'kind': 'text',
     'text': 'The LDO occupies an active area of 0.185 mm 2 including an on-chip load capacitor ( C L ) of 100 pF.'},
    {'source_id': 't2', 'page': 9, 'kind': 'text',
     'text': 'The average TC is 58.7 ppm/ C ◦ and the standard deviation of TC is 42.8 ppm/ ◦ C, as shown.'},
    {'source_id': 't3', 'page': 9, 'kind': 'text',
     'text': 'The measured transmission from TX-to-ANT ( S 21) is -2 07 dB over the band.'}]}


def claim(name, value, unit, quote, role='reported_measurement'):
    return {'name': name, 'value': value, 'unit': unit, 'operator': '=', 'role': role, 'conditions': '', 'quote': quote}


def test_skeleton_anchor_replaces_quote_with_source_span():
    q = 'The LDO occupies an active area of 0.185 mm^2 including an on-chip load capacitor (C_L) of 100 pF.'
    rows, kept = p.inspect_claims(a, [claim('area', 0.185, 'mm^2', q, role='implementation')], PACK)
    assert len(kept) == 1, rows
    ev = kept[0]['evidence'][0]
    assert ev['source_id'] == 't1' and ev['quote'].startswith('The LDO occupies') and 'mm 2' in ev['quote']
    assert ev['model_quote'] == q and kept[0]['anchor'] == 'text_span'


def test_degree_symbol_and_adjacency_from_model_quote():
    q = 'The average TC is 58.7 ppm/°C and the standard deviation of TC is 42.8 ppm/°C'
    rows, kept = p.inspect_claims(a, [claim('temperature_coefficient', 58.7, 'ppm/°C', q)], PACK)
    assert len(kept) == 1, rows
    assert kept[0]['evidence'][0]['source_id'] == 't2'


def test_lost_decimal_point_is_still_rejected():
    q = 'The measured transmission from TX-to-ANT (S21) is -2.07 dB over the band.'
    rows, kept = p.inspect_claims(a, [claim('insertion_loss', -2.07, 'dB', q)], PACK)
    assert kept == [] and 'value_not_literal_in_quote' in rows[0]['flags']


def test_unrelated_quote_not_anchored():
    rows, kept = p.inspect_claims(a, [claim('area', 0.2, 'mm^2', 'The chip occupies 0.2 mm2 of silicon area.')], PACK)
    assert kept == [] and 'quote_not_found' in rows[0]['flags']


def test_short_skeleton_not_anchored():
    assert p.text_span_anchor('100 pF', PACK) is None


def test_v4_prompt_edits_only():
    import part_a_grounded_probe as v1
    from parta import probe_numeric_v4 as v4
    assert 'Be complete' in v4.INSTRUCTIONS and 'Prefer these names' in v4.INSTRUCTIONS
    assert 'There is no required list length.' not in v4.INSTRUCTIONS
    rest = v4.INSTRUCTIONS.replace(v4.COMPLETE, v4._OLD_LEN).replace('\n' + v4.NAMES, '')
    assert rest == v1.INSTRUCTIONS
    assert v4.inspect_claims is p.inspect_claims


def test_v3e_salvage_parser():
    from parta import probe_numeric_v3e as e
    c1 = '{"name": "area", "value": 0.185, "unit": "mm^2", "operator": "=", "role": "implementation", ' \
         '"conditions": "", "quote": "an active area of 0.185 mm 2"}'
    truncated = '```json\n{"claims": [' + c1 + ', {"name": "psrr", "value": -5'
    assert e.parse_claims_response(truncated) == [e.json.loads(c1)]
    assert e.parse_claims_response('```json\n{}\n```') == []
    broken = '{"claims": [' + c1 + ', {"name": "x" "value": 1, "quote": "q"}]}'  # missing comma in 2nd object
    assert e.parse_claims_response(broken) == [e.json.loads(c1)]
    good = '{"claims": [' + c1 + ']}'
    assert e.parse_claims_response(good) == [e.json.loads(c1)]
    try:
        e.parse_claims_response('no json here')
        raise AssertionError('should fail')
    except ValueError:
        pass
