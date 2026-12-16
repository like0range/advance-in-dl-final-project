"""CPU tests for parta.evaluate_v2 scoring rules on a synthetic task and gold record."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parta import evaluate_v2 as ev  # noqa: E402
from tests.test_parta_v2 import build_task  # noqa: E402


def q(gid, name, value, unit, role, pages=(2,), ops=('=', '~')):
    return {'gold_id': gid, 'name': name, 'value': value, 'unit': unit, 'operator': '=',
            'accepted_operators': list(ops), 'role': role, 'condition_patterns': [],
            'acceptable_pages': list(pages), 'relative_tolerance': 0.01}


GOLD = ev.canonical_gold({
    'paper_id': 'x', 'family': 'op_amp', 'annotation_status': 'draft_assistant_pending_user_review',
    'scope_names': ['dc_gain', 'supply_voltage', 'power_consumption', 'phase_margin'],
    'quantities': [q('g1', 'dc_gain', 70, 'dB', 'reported_measurement'),
                   q('g2', 'supply_voltage', 1000, 'mV', 'implementation'),
                   q('g3', 'power', 10, 'uW', 'reported_simulation'),
                   q('g4', 'phase_margin', 60, 'deg', 'reported_measurement')],
    'circuit_type': {'family': 'op_amp', 'value': 'two-stage op-amp'},
    'function': {'value': 'amplifier', 'keywords': ['low power', 'sensor|sensing']},
    'topology': {'value': 'two-stage Miller', 'keywords': ['two stage', 'miller']},
    'test_conditions': [], 'design_variables': [{'gold_id': 'v1', 'value': 'Cc', 'keywords': ['compensation']}],
    'stated_objectives': [],
    'checklist': {'dc_gain': 'stated', 'phase_margin': 'stated', 'slew_rate': 'not_stated',
                  'design_objectives': 'not_stated', 'design_variables': 'stated'}})


def test_numeric_strict_and_role_lenient():
    audit = []
    scores, counts = ev.score_numeric(build_task(), GOLD, 'x', 'plain', audit)
    assert scores['numeric']['tp'] == 2  # dc_gain, supply (1 V == 1000 mV)
    assert scores['numeric']['fn'] == 2 and scores['numeric']['fp'] == 1
    assert scores['numeric_role_lenient']['tp'] == 3  # power matches once role is ignored
    reasons = {r['gold_id']: r['result'] for r in audit}
    assert reasons == {'g1': 'match', 'g2': 'match', 'g3': 'role', 'g4': 'no_prediction_with_name'}


def test_text_missing_and_lenient():
    sheet = []
    s = ev.score_text(build_task(), GOLD, 'x', 'plain', sheet, {})
    assert s['circuit_family']['tp'] == 1
    assert s['topology']['tp'] == 1 and s['function']['tp'] == 1
    assert s['design_variables']['fn'] == 1
    rows = []
    m = ev.score_missing(build_task(), GOLD, 'x', 'plain', rows)
    out = {r['item']: r['outcome'] for r in rows}
    assert out == {'dc_gain': 'correct', 'phase_margin': 'false_missing', 'slew_rate': 'correct',
                   'design_objectives': 'correct', 'design_variables': 'false_missing'}
    assert abs(m['missing_info']['recall'] - 0.6) < 1e-9
    pool = ev.pool_from_task(build_task())
    assert [ev.value_found(g, pool) for g in GOLD['quantities']] == [True, True, True, False]
    rk = ev.pool_from_strings(['65nm', '1.0V', '70 dB', '2310.18998v', '10µW'])
    assert [ev.value_found(g, rk) for g in GOLD['quantities']] == [True, True, True, False]


def test_review_override_flips_decision():
    over = {('x', 'plain', 'function', build_task()['function']['id']): False}
    s = ev.score_text(build_task(), GOLD, 'x', 'plain', [], over)
    assert s['function']['tp'] == 0


def test_keyword_boundaries():
    assert not ev.kw_in('50', 'unity gain bandwidth = 350 ghz')
    assert not ev.kw_in('50', 'load of 500 ohm')
    assert not ev.kw_in('1.5', 'from 0.3 to 1.55 ghz')
    assert ev.kw_in('50', 'close to 50 ohm')
    assert ev.kw_in('1.5 ghz', 'between 0.3 and 1.5 ghz')
    assert ev.kw_in('regulat', 'load regulation')
    assert not ev.kw_in('psrr', 'xpsrr')
    assert ev.kw_match('power cell for 14 dbm p1db and 50 ohm load', ['14 dbm', '50'])
    assert not ev.kw_match('unity_gain_bandwidth = 350 GHz', ['14 dbm', '50'])
