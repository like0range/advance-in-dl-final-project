"""Compare simulated metrics (e.g. from Yichang Wu's ngspice runs) with a Part A design task.

  * objectives (stated requirements): pass / fail using the objective's operator, after unit normalisation;
  * reported results (the paper's own numbers): relative deviation of the simulation from the paper;
  * a metric with no stated objective  -> 'spec_not_stated';
  * an objective with no simulated value -> 'metric_not_simulated'.
Simulation success is not treated as proof of a correct topology (course brief).
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import names  # noqa: E402


def _base(value, unit):
    values, base = a.numeric_base(value, unit)
    return values, base


def _compare(op, sim, spec):
    if op in ('=', '~'):
        return math.isclose(sim, spec[0], rel_tol=0.05)
    if op == '>=':
        return sim >= spec[0]
    if op == '>':
        return sim > spec[0]
    if op == '<=':
        return sim <= spec[0]
    if op == '<':
        return sim < spec[0]
    if op == 'range':
        return spec[0] <= sim <= spec[1]
    raise ValueError('unknown operator ' + op)


def check(task, simulated):
    """simulated: {metric_name: {'value': number, 'unit': str}} -> list of result rows."""
    sim = {names.canonical(k): v for k, v in simulated.items()}
    rows, used = [], set()
    for obj in [o for o in task['objectives'] if 'name' in o]:
        name = obj['name']
        row = {'metric': name, 'kind': 'objective', 'operator': obj['operator'], 'spec': obj['value'],
               'spec_unit': obj['unit'], 'objective_id': obj['id']}
        if name not in sim:
            rows.append(dict(row, status='metric_not_simulated'))
            continue
        used.add(name)
        try:
            sv, su = _base(sim[name]['value'], sim[name].get('unit'))
            ov, ou = _base(obj['value'], obj['unit'])
            if su != ou:
                rows.append(dict(row, status='unit_mismatch', simulated=sim[name]))
                continue
            rows.append(dict(row, simulated=sim[name], status='pass' if _compare(obj['operator'], sv[0], ov) else 'fail'))
        except Exception as exc:
            rows.append(dict(row, status='error', detail=str(exc)))
    reported = [q for bucket in task['reported_results'].values() for q in bucket]
    for name, value in sim.items():
        if name in used:
            continue
        paper = [q for q in reported if q['name'] == name and not isinstance(q['value'], list)]
        row = {'metric': name, 'kind': 'reported_comparison', 'simulated': value}
        if not paper:
            rows.append(dict(row, status='spec_not_stated'))
            continue
        try:
            sv, su = _base(value['value'], value.get('unit'))
            pv, pu = _base(paper[0]['value'], paper[0]['unit'])
            if su != pu:
                rows.append(dict(row, status='unit_mismatch', paper=paper[0]['id']))
                continue
            dev = (sv[0] - pv[0]) / abs(pv[0]) if pv[0] else None
            rows.append(dict(row, status='compared', paper_value=paper[0]['value'], paper_unit=paper[0]['unit'],
                             paper_role=paper[0]['role'], relative_deviation=dev, paper_item=paper[0]['id'],
                             note='Paper value is a reported result, not a stated requirement.'))
        except Exception as exc:
            rows.append(dict(row, status='error', detail=str(exc)))
    return rows
