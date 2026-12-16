"""Team integration: route candidate block-diagram figures to Part B and build extended CIS records.

  python -m integration.link figures --run results/v2_dev_e1_7b --method structured
      -> integration/out/figures_for_part_b.json (figure crops Part B should parse)
  python -m integration.link cis --run results/v2_dev_e1_7b --method structured --graphs DIR [--sim FILE]
      -> integration/out/cis/<paper_id>.json, validated against schemas/cis_extended.schema.json
"""
from pathlib import Path
import argparse
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from integration import spec_check  # noqa: E402

OUT = ROOT / 'integration/out'
BLOCK_WORDS = re.compile(r'block diagram|architecture|system|overview|top[- ]level|functional', re.I)


def figures_for_part_b(run_dir, method):
    rows = []
    for task_path in sorted((ROOT / run_dir).glob(f'*/{method}/design_task.json')):
        task = a.load_json(task_path)
        pid = task['task_id']
        pack = a.load_json(ROOT / 'data/prepared_v2' / pid / 'structured.json')
        topo = (task.get('topology_ref') or {}).get('figure_source_id')
        for s in pack['sources']:
            if s['kind'] != 'figure' or not s.get('image_path'):
                continue
            reasons = []
            if BLOCK_WORDS.search(s['text'] or ''):
                reasons.append('caption_keyword')
            if s['source_id'] == topo:
                reasons.append('design_task_topology_figure')
            if reasons:
                rows.append({'paper_id': pid, 'figure_id': s['source_id'], 'ref_label': s.get('ref_label'),
                             'page': s['page'], 'caption': s['text'], 'image_path': s['image_path'], 'reasons': reasons})
    return rows


def _validator(name):
    import jsonschema
    from referencing import Registry, Resource
    schemas = {p.name: json.loads(p.read_text()) for p in (ROOT / 'schemas').glob('*.json')}
    registry = Registry().with_resources([(k, Resource.from_contents(v)) for k, v in schemas.items()])
    return jsonschema.Draft202012Validator(schemas[name], registry=registry)


def build_cis(task, graphs, sim=None, rocktnet_metadata=None):
    linked = [g for g in graphs if g['source_figure']['paper_id'] == task['task_id']]
    topo = task.get('topology_ref')
    if topo:
        match = [g for g in linked if g['source_figure']['figure_id'] == topo.get('figure_source_id')]
        topo['block_graph'] = {'figure_id': match[0]['source_figure']['figure_id']} if match else None
    record = {'schema_version': '1.0', 'paper_id': task['task_id'], 'rocktnet_metadata': rocktnet_metadata,
              'design_task': task, 'block_graphs': linked,
              'simulation': {'netlist_path': None, 'ngspice_status': 'not_run', 'missing_for_simulation': [],
                             'spec_checks': []}}
    if sim:
        record['simulation'].update(netlist_path=sim.get('netlist_path'), ngspice_status=sim.get('status', 'ok'),
                                    spec_checks=spec_check.check(task, sim.get('metrics', {})))
    errors = sorted(e.message for e in _validator('cis_extended.schema.json').iter_errors(record))
    return record, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['figures', 'cis'])
    parser.add_argument('--run', required=True)
    parser.add_argument('--method', default='structured')
    parser.add_argument('--graphs', help='folder of Part B block_graph JSON files')
    parser.add_argument('--sim', help='JSON {paper_id: {netlist_path, status, metrics}}')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.command == 'figures':
        rows = figures_for_part_b(args.run, args.method)
        a.save_json(OUT / 'figures_for_part_b.json', rows)
        print(len(rows), 'candidate figures ->', OUT / 'figures_for_part_b.json')
        return
    graphs = [a.load_json(p) for p in sorted(Path(args.graphs).glob('*.json'))] if args.graphs else []
    sims = a.load_json(Path(args.sim)) if args.sim else {}
    (OUT / 'cis').mkdir(exist_ok=True)
    bad = 0
    for task_path in sorted((ROOT / args.run).glob(f'*/{args.method}/design_task.json')):
        task = a.load_json(task_path)
        meta_path = ROOT / 'results/original_rocktnet' / task['task_id'] / 'analysis.json'
        meta = a.load_json(meta_path).get('paper_circuit_context') if meta_path.exists() else None
        record, errors = build_cis(task, graphs, sims.get(task['task_id']), meta)
        a.save_json(OUT / 'cis' / f"{task['task_id']}.json", record)
        bad += bool(errors)
        print(task['task_id'], 'valid' if not errors else errors[:3])
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
