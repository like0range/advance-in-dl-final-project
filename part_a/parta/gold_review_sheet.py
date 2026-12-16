"""Render data/gold_v2/*.json as one Markdown review document (data/gold_v2/REVIEW_gold_v2.md).

Read-only over the gold files. To approve a file after checking it, edit that JSON: correct anything wrong and
set "annotation_status": "reviewed_by_<name>" (the freeze requires every held-out file to start with 'reviewed').
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

out = ['# Gold v2 review (assistant drafts, from PDF text of pages 1-12)', '',
       'For each paper: check every row against the PDF, fix the JSON, then set `annotation_status` to '
       '`reviewed_by_<you>`. Dev papers may stay draft; held-out papers must be reviewed before the freeze.', '']
man = {p['paper_id']: p for p in a.load_json(ROOT / 'data/manifest_v2.json')['papers']}
for path in sorted((ROOT / 'data/gold_v2').glob('*.json')):
    g = json.loads(path.read_text(encoding='utf-8'))
    p = man.get(g['paper_id'], {})
    out += [f"## {g['paper_id']} ({p.get('split', '?')}) — {p.get('title', '')}", '',
            f"status `{g.get('annotation_status')}` | family **{g['family']}** | circuit: {g['circuit_type']['value']}",
            f"- function: {g['function']['value']}  _(keywords: {', '.join(g['function']['keywords'])})_",
            f"- topology: {g['topology']['value']} [{g['topology'].get('figure')}]  _(keywords: "
            f"{', '.join(g['topology']['keywords'])})_", '',
            '| id | name | op | value | unit | role | pages | conditions | quote |', '|---|---|---|---|---|---|---|---|---|']
    for q in g['quantities']:
        out.append(f"| {q['gold_id'].split('_')[-1]} | {q['name']} | {q['operator']} | {q['value']} | {q.get('unit')} | "
                   f"{q['role']} | {q.get('acceptable_pages')} | {' / '.join(q.get('condition_patterns', []))} | "
                   f"{str(q.get('evidence_quote', '')).replace('|', '/')[:90]} |")
    for key, label in [('test_conditions', 'Test conditions'), ('design_variables', 'Design variables'),
                       ('stated_objectives', 'Stated objectives')]:
        items = g.get(key, [])
        out.append(f"\n**{label}:** " + ('; '.join(i['value'] for i in items) if items else '_none_'))
    out.append('\n**Checklist not stated:** ' + ', '.join(k for k, v in g['checklist'].items() if v != 'stated'))
    if g.get('annotator_notes'):
        out.append(f"\n> Notes: {g['annotator_notes']}")
    out.append('')
(ROOT / 'data/gold_v2/REVIEW_gold_v2.md').write_text('\n'.join(out), encoding='utf-8')
print('wrote data/gold_v2/REVIEW_gold_v2.md', len(out), 'lines')
