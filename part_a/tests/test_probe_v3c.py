"""CPU tests for Stage N probe v3c (table-OCR anchoring and This-work column check)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import probe_numeric_v3c as p  # noqa: E402


def cell(x0, x1, t):
    return {'x0': x0, 'x1': x1, 'text': t}


ROWS = [[cell(0, 60, 'Parameter'), cell(100, 160, 'This work'), cell(200, 230, '[5]'), cell(300, 330, '[7]')],
        [cell(0, 90, 'Quiescent current (uA)'), cell(110, 130, '87'), cell(205, 225, '50'), cell(300, 320, '120')],
        [cell(0, 90, 'Process (nm)'), cell(110, 130, '65'), cell(205, 225, '180'), cell(300, 320, '28')]]
TEXT = 'TABLE I PERFORMANCE COMPARISON\n' + '\n'.join(' | '.join(c['text'] for c in r) for r in ROWS)
PACK = {'paper_id': 'x', 'sources': [
    {'source_id': 'd_t1_ocr', 'page': 9, 'kind': 'table_ocr', 'text': TEXT, 'ocr_rows': ROWS, 'ref_label': 'Table I'},
    {'source_id': 'd_txt', 'page': 9, 'kind': 'text', 'text': 'The LDO is fabricated in a 65-nm CMOS process.'}]}


def claim(name, value, unit, quote, role='reported_measurement'):
    return {'name': name, 'value': value, 'unit': unit, 'operator': '=', 'role': role, 'conditions': '', 'quote': quote}


def test_ocr_row_anchor_and_column():
    claims = [claim('quiescent_current', 87, 'uA', 'Quiescent current 87 µA'),       # model fixed the OCR text
              claim('quiescent_current', 50, 'uA', 'Quiescent current 50 µA'),       # a prior-work column
              claim('process_node', 65, 'nm', 'fabricated in a 65-nm CMOS process', 'implementation'),
              claim('quiescent_current', 99, 'uA', 'Quiescent current 99 µA')]       # value not in the table
    rows, kept = p.inspect_claims(a, claims, PACK)
    assert [(f['name'], f['value']) for f in kept] == [('quiescent_current', 87), ('process_node', 65)]
    q87 = kept[0]
    assert q87['anchor'] == 'ocr_row' and q87['evidence'][0]['source_id'] == 'd_t1_ocr'
    assert q87['evidence'][0]['model_quote'] == 'Quiescent current 87 µA'
    flags = {r['claim_index']: r['flags'] for r in rows}
    assert 'table_value_not_in_target_column' in flags[1]
    assert 'quote_not_found' in flags[3]


def test_comparison_table_without_this_work_header_is_unknown():
    rows = [r[:] for r in ROWS]
    rows[0] = [cell(0, 60, 'Parameter'), cell(100, 160, 'A'), cell(200, 230, '[5]'), cell(300, 330, '[7]')]
    text = 'TABLE I PERFORMANCE COMPARISON\n' + '\n'.join(' | '.join(c['text'] for c in r) for r in rows)
    pack = {'paper_id': 'x', 'sources': [{'source_id': 't', 'page': 9, 'kind': 'table_ocr', 'text': text,
                                          'ocr_rows': rows}]}
    r, kept = p.inspect_claims(a, [claim('quiescent_current', 87, 'uA', 'Quiescent current 87 µA')], pack)
    assert kept == [] and 'table_target_column_unknown' in r[0]['flags']


def test_ocr_rows_grouping():
    from parta.prepare_v3 import rows_from_ocr, row_text
    box = lambda x0, y0, x1, y1: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]  # noqa: E731
    res = [(box(100, 10, 150, 20), 'This work', 0.9), (box(0, 11, 60, 21), 'Parameter', 0.9),
           (box(110, 40, 130, 50), '87', 0.8), (box(0, 41, 90, 51), 'Iq (uA)', 0.7), (box(200, 40, 220, 50), 'x', 0.1)]
    rows = rows_from_ocr(res)
    assert [row_text(r) for r in rows] == ['Parameter | This work', 'Iq (uA) | 87']


def test_ocr_decimal_comma():
    from parta.prepare_v3 import fix_decimal_comma
    assert fix_decimal_comma('70,3 | 0,5 | 1,24') == '70.3 | 0.5 | 1.24'
    assert fix_decimal_comma('1,000 | 0,096 | 10,000 | 20,5') == '1,000 | 0.096 | 10,000 | 20.5'
