"""Render a v2 design task as a Markdown design brief that an LLM design agent can read directly."""


def _cite(item):
    parts = []
    for e in item['evidence']:
        where = f"p. {e['page']}"
        if e.get('section'):
            where += f", {e['section'][:50]}"
        if e.get('ref_label'):
            where += f", {e['ref_label']}"
        parts.append(f"{where} [{e['source_id']}]")
    return '; '.join(parts)


def _qty(q):
    value = f"{q['value'][0]} to {q['value'][1]}" if isinstance(q['value'], list) else q['value']
    op = '' if q['operator'] in ('=', 'range') else q['operator'] + ' '
    line = f"- **{q['name']}** {op}{value} {q['unit'] or ''}".rstrip()
    if q.get('conditions'):
        line += f" (conditions: {q['conditions']})"
    if q.get('statistics'):
        line += f" (statistics: {q['statistics']})"
    if q['status'] != 'supported':
        line += f" **[{q['status']}: {', '.join(q.get('review_flags', []))}]**"
    return line + f"  \n  Evidence: {_cite(q)}"


def _text(t):
    flag = '' if t['status'] == 'supported' else f" **[{t['status']}]**"
    return f"- {t['value']}{flag}  \n  Evidence: {_cite(t)}"


def render(task):
    ct = task['circuit_type']
    lines = [f"# Design brief: {task['task_id']}", '',
             'Extracted from the source paper. Every item cites its page, section and figure/table where available. '
             'Items not stated in the paper are listed under "Missing information" and must not be assumed.', '',
             f"- Circuit type: {ct['value'] + ' (' + ct['family'] + ')' if ct else 'not stated'}",
             f"- Function: {task['function']['value'] if task['function'] else 'not stated'}"]
    topo = task['topology_ref']
    lines.append(f"- Topology: {topo['value'] + (' (' + topo['figure'] + ')' if topo.get('figure') else '') if topo else 'not stated'}")
    lines.append('')
    sections = [('Design objectives (stated requirements)', task['objectives']),
                ('Fixed constraints / implementation', task['constraints']),
                ('Test conditions', task['test_conditions']),
                ('Design variables', task['design_variables']),
                ('Design assets', task['design_assets']), ('Ports', task['ports']),
                ('Reported results: measured', task['reported_results']['measured']),
                ('Reported results: simulated', task['reported_results']['simulated']),
                ('Reported results: role unspecified', task['reported_results']['unspecified'])]
    for title, items in sections:
        lines.extend([f'## {title}', ''])
        lines.extend((_qty(i) if 'name' in i else _text(i)) for i in items) if items else lines.append('- none stated')
        lines.append('')
    lines.extend(['## Missing information', ''])
    lines.extend(f"- {m['item']}: {m['status'].replace('_', ' ')}. {m['note']}" for m in task['missing_information'])
    if not task['missing_information']:
        lines.append('- none recorded')
    p = task['provenance']
    lines.extend(['', '## Provenance', '',
                  f"Pipeline {p['pipeline_version']}, model {p['model_id']} @ {p['model_revision']}, evidence: {p['method']}. "
                  'Reported results are outcomes of the published design, not targets, unless listed as objectives.', ''])
    return '\n'.join(lines)
