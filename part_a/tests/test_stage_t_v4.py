"""CPU tests for table OCR v4 (digit repair, This-work column) and Stage T checks."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parta import table_ocr_v4 as t  # noqa: E402
from parta import stage_t as st  # noqa: E402
from parta import run_v4  # noqa: E402


def c(x0, x1, text):
    return {'x0': x0, 'x1': x1, 'text': text}


def test_repair_digits():
    assert t.repair_digits('17.SmW')[0] == '17.5mW'
    assert t.repair_digits('4,SnF')[0] == '4.5nF'
    assert t.repair_digits('18Onm')[0] == '180nm'
    assert t.repair_digits('O.1V-2.18V')[0] == '0.1V-2.18V'
    assert t.repair_digits('10Ohm')[0] == '10Ohm'
    assert t.repair_digits('MOS')[0] == 'MOS'          # letters outside numbers untouched
    assert t.repair_digits('Imw')[0] == 'Imw'           # no digit next to it: left alone
    assert t.repair_digits('1,000')[0] == '1,000'       # thousands separator kept
    assert t.repair_digits('65%') == ('65%', [])


# Zhang JSSC 2016 Fig. 18 as EasyOCR reads it (x positions illustrative, layout as in the real OCR rows)
ZHANG = [[c(190, 282, '[4] VLSI 10'), c(300, 470, '[8] ISSCC 14 [9] ISSCC 13'), c(490, 560, '[10] ISSCC 13'),
          c(580, 650, '[15] JSSC 14'), c(670, 740, 'This Work')],
         [c(10, 120, 'Technology'), c(200, 250, '45nm'), c(310, 360, '0.25um'), c(400, 450, '18Onm'),
          c(500, 540, '65nm'), c(590, 630, '22nm'), c(685, 725, '40nm')],
         [c(10, 150, 'Quoted efficiency'), c(210, 240, '90%'), c(310, 340, '60%'), c(400, 430, '72%'),
          c(505, 535, '73%'), c(595, 625, '70%'), c(690, 720, '65%')],
         [c(10, 100, 'Pour @ n'), c(205, 245, 'Imw'), c(310, 360, '0.27mW'), c(400, 450, '122mw'),
          c(500, 545, '6.4mW'), c(680, 730, '17.SmW')]]


def test_this_work_column_zhang():
    col = t.this_work_column(ZHANG)
    assert col['mode'] == 'this_work'
    cells = {r['label']: r['cell'] for r in col['rows']}
    assert cells['Technology'] == '40nm' and cells['Quoted efficiency'] == '65%'
    assert cells['Pour @ n'] == '17.SmW'     # repair happens in analyse(), not here


def test_analyse_repairs_and_skips_text_layer():
    pack = {'sources': [{'source_id': 'd_tables_0', 'page': 9, 'kind': 'table', 'text': 'Fig. 18. Performance summary',
                         'image_path': 'x.png', 'section': 'V', 'ref_label': 'Fig. 18'},
                        {'source_id': 'd_texts_1', 'page': 9, 'kind': 'text', 'text': 'The area is 0.829 mm2.'}]}
    tab = t.analyse(pack, {'d_tables_0': ZHANG})[0]
    assert tab['status'] == 'accepted'
    assert {r['cell'] for r in tab['rows']} >= {'40nm', '65%', '17.5mW'}
    pack['sources'][1]['text'] = 'fabricated in 40nm, efficiency 65%, 17.5mW'
    assert t.analyse(pack, {'d_tables_0': ZHANG})[0]['status'] == 'skipped_in_text_layer'


def test_comparison_without_this_work_rejected():
    rows = [[c(0, 50, 'Ref'), c(100, 150, '[3]'), c(200, 250, '[4]')], [c(0, 50, 'Power'), c(100, 150, '2 mW'),
                                                                         c(200, 250, '3 mW')]]
    pack = {'sources': [{'source_id': 's', 'page': 2, 'kind': 'table', 'text': 'TABLE II Comparison with prior art',
                         'image_path': 'x.png'}]}
    assert t.analyse(pack, {'s': rows})[0]['status'] == 'rejected'


def test_own_summary_two_columns():
    rows = [[c(0, 80, 'Supply'), c(120, 160, '1.2 V')], [c(0, 80, 'Power'), c(120, 160, '35 uW')]]
    col = t.own_summary_column(rows, 'TABLE I Performance summary of the proposed LDO')
    assert col and [r['cell'] for r in col['rows']] == ['1.2 V', '35 uW']
    assert t.own_summary_column(rows, 'TABLE I Comparison with prior work') is None


TABLE = {'source_id': 'd_tables_0', 'page': 9, 'ref_label': 'Fig. 18', 'caption': 'Performance summary',
         'image_path': 'x.png', 'rows': [{'row': 1, 'label': 'Technology', 'cell': '40nm'},
                                         {'row': 2, 'label': 'Quoted efficiency', 'cell': '65%'},
                                         {'row': 3, 'label': 'Pout @ n', 'cell': '17.5mW'},
                                         {'row': 4, 'label': 'Conv. ratio', 'cell': '4.1'}]}


def claim(row, name, value, unit, role='reported_measurement'):
    return {'row': row, 'name': name, 'value': value, 'unit': unit, 'operator': '=', 'role': role, 'conditions': ''}


def test_stage_t_checks():
    ok, why = st.check(claim(2, 'efficiency', 65, '%'), TABLE)
    assert why == 'kept' and ok['evidence'][0]['quote'] == 'Quoted efficiency | 65%'
    assert st.check(claim(3, 'output_power', 17.5, 'mW'), TABLE)[1] == 'kept'
    assert st.check(claim(1, 'process_node', 40, 'nm', 'implementation'), TABLE)[1] == 'kept'
    assert st.check(claim(2, 'efficiency', 60, '%'), TABLE)[1] == 'value_not_in_this_work_cell'  # other column
    assert st.check(claim(9, 'efficiency', 65, '%'), TABLE)[1] == 'row_not_listed'
    assert st.check(claim(3, 'output_power', 17.5, 'uW'), TABLE)[1] == 'unit_not_in_row'
    assert st.check(claim(2, 'efficiency', 65, ''), TABLE)[1] == 'unitless_value_for_dimensional_name'
    assert st.check(claim(4, 'conversion_ratio', 4.1, ''), TABLE)[1] == 'kept'
    req, why = st.check(claim(2, 'efficiency', 65, '%', 'design_requirement'), TABLE)
    assert why == 'kept' and req['role'] == 'reported_result_unspecified'
    assert st.check(claim(2, 'efficiency', 65, '%', 'bogus'), TABLE)[1] == 'role_invalid'


def test_parse_and_render():
    assert st.parse('```json\n[{"row": 2, "name": "efficiency"}]\n```')[0]['row'] == 2
    assert '[2] Quoted efficiency | 65%' in st.render(TABLE)


def test_duplicate():
    base = [{'value': 4.5, 'unit': 'nF'}, {'value': 87, 'unit': '%'}]
    assert run_v4.duplicate({'value': 4500, 'unit': 'pF'}, base)
    assert not run_v4.duplicate({'value': 65, 'unit': '%'}, base)


def test_number_in_numeric_equal():
    assert st.number_in(0.047, '0.0470')
    assert st.number_in(12, '12')
    assert not st.number_in(0.47, '0.0470')
    assert st.number_in(-48, '-48')
