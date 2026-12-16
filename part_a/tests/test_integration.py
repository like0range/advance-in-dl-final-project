"""CPU tests for the team-integration layer, using the course brief's own examples as fixtures."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from integration import link, spec_check  # noqa: E402
from tests.test_parta_v2 import build_task  # noqa: E402

GRAPH = json.loads((ROOT / 'integration/fixtures/brief_fig1a_block_graph.json').read_text())


def task_with_objective():
    task = build_task()
    obj = dict(task['reported_results']['measured'][0], id='q99', name='dc_gain', operator='>=', value=60,
               unit='dB', role='design_requirement')
    task['objectives'].insert(0, obj)
    return task


def test_spec_check_operators_and_statuses():
    task = task_with_objective()
    rows = spec_check.check(task, {'dc_gain': {'value': 65, 'unit': 'dB'},
                                   'power': {'value': 12, 'unit': 'uW'},
                                   'phase_margin': {'value': 55, 'unit': 'deg'}})
    by = {r['metric']: r for r in rows}
    assert by['dc_gain']['status'] == 'pass'
    assert by['power_consumption']['status'] == 'compared'
    assert abs(by['power_consumption']['relative_deviation'] - 0.2) < 1e-9
    assert by['phase_margin']['status'] == 'spec_not_stated'
    fail = spec_check.check(task, {'dc_gain': {'value': 55, 'unit': 'dB'}})
    assert fail[0]['status'] == 'fail'
    missing = spec_check.check(task, {})
    assert missing[0]['status'] == 'metric_not_simulated'


def test_build_cis_links_topology_figure_and_validates():
    task = build_task()
    task['topology_ref'].update(figure='Fig. 2', figure_source_id='s3')  # as Stage D records a cited figure
    record, errors = link.build_cis(copy.deepcopy(task), [GRAPH],
                                    {'status': 'ok', 'metrics': {'dc_gain': {'value': 70, 'unit': 'dB'}}})
    assert errors == []
    assert record['design_task']['topology_ref']['block_graph'] == {'figure_id': 's3'}
    assert len(record['block_graphs']) == 1
    assert record['simulation']['spec_checks'][0]['status'] == 'compared'


def test_block_graph_fixture_matches_schema():
    errors = sorted(e.message for e in link._validator('block_graph.schema.json').iter_errors(GRAPH))
    assert errors == []
