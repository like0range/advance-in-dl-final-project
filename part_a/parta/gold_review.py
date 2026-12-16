"""Helpers for the human review of the gold v3 reference set (drafted by the assistant from the PDFs).

  python -m parta.gold_review sheet [--split dev|test|all]
      writes data/gold_v3_review/<paper_id>.md (readable: every gold item with value, unit, role, pages and the
      evidence quote to check against the PDF) and data/gold_v3_review/review_sheet.csv (one row per item with
      empty 'decision' (accept / edit / delete) and 'correction' columns). Refuses if the folder exists.
  python -m parta.gold_review mark --reviewer NAME --paper ID [ID ...]
      run by the REVIEWER after checking (and, where needed, editing) a gold file: sets annotation_status to
      'reviewed_by_<NAME>' and reviewed_at. The draft is first copied to data/gold_v3_prereview/ (never
      overwritten). freeze_v3 only accepts reviewed files. Never writes gold values.
"""
from pathlib import Path
import argparse
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

GOLD, OUT, BACKUP = ROOT / 'data/gold_v3', ROOT / 'data/gold_v3_review', ROOT / 'data/gold_v3_prereview'
MANIFEST = ROOT / 'data/manifest_v3.json'


def _fmt(v):
    return ', '.join(map(str, v)) if isinstance(v, list) else str(v)


def sheet(split='all'):
    if OUT.exists():
        raise FileExistsError(f'{OUT} exists')
    papers = [p for p in a.load_json(MANIFEST)['papers'] if split == 'all' or p['split'] == split]
    OUT.mkdir(parents=True)
    rows = []
    for p in papers:
        pid = p['paper_id']
        g = a.load_json(GOLD / f'{pid}.json')
        md = [f"# Gold review: {pid} ({p['split']})", '',
              f"PDF: `{p['pdf']}`  ", f"Status: {g.get('annotation_status')}  ", f"Family: {g.get('family')}", '',
              'Check each item against the PDF page(s). Edit the JSON file in data/gold_v3/ where needed, then run '
              f'`python -m parta.gold_review mark --reviewer NAME --paper {pid}`.', '']
        for field in ('circuit_type', 'function', 'topology'):
            val = g.get(field)
            text = val.get('value') if isinstance(val, dict) else val
            md.append(f'- **{field}**: {text}')
            rows.append(dict(paper_id=pid, gold_id=field, field=field, name='', value=text, unit='', role='',
                             pages='', evidence_quote='', note='', decision='', correction=''))
        md += ['', '## Quantities', '', '| id | name | value | unit | role | op | pages | evidence quote | note |',
               '|---|---|---|---|---|---|---|---|---|']
        for q in g.get('quantities', []):
            md.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} |'.format(
                q['gold_id'].rsplit('_', 1)[-1], q['name'], _fmt(q['value']), q.get('unit', ''), q.get('role', ''),
                q.get('operator', ''), _fmt(q.get('acceptable_pages', [])),
                re.sub(r'\s+', ' ', q.get('evidence_quote', '')).replace('|', '/'),
                re.sub(r'\s+', ' ', q.get('note', '')).replace('|', '/')))
            rows.append(dict(paper_id=pid, gold_id=q['gold_id'], field='quantity', name=q['name'],
                             value=_fmt(q['value']), unit=q.get('unit', ''), role=q.get('role', ''),
                             pages=_fmt(q.get('acceptable_pages', [])), evidence_quote=q.get('evidence_quote', ''),
                             note=q.get('note', ''), decision='', correction=''))
        for field in ('test_conditions', 'design_variables', 'stated_objectives'):
            md += ['', f'## {field}', '']
            for item in g.get(field, []):
                text = item.get('value') if isinstance(item, dict) else item
                md.append(f"- {text} (pages {_fmt(item.get('acceptable_pages', [])) if isinstance(item, dict) else ''})")
                rows.append(dict(paper_id=pid, gold_id=item.get('gold_id', '') if isinstance(item, dict) else '',
                                 field=field, name='', value=text, unit='', role='',
                                 pages=_fmt(item.get('acceptable_pages', [])) if isinstance(item, dict) else '',
                                 evidence_quote='', note='', decision='', correction=''))
        md += ['', '## Checklist (stated / not_stated)', '']
        md += [f'- {k}: {v}' for k, v in (g.get('checklist') or {}).items()]
        notes = g.get('annotator_notes')
        md += ['', '## Annotator notes', '', notes if isinstance(notes, str) else '\n'.join(f'- {n}' for n in notes or [])]
        (OUT / f'{pid}.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    a.write_csv(OUT / 'review_sheet.csv', rows)
    print('wrote', OUT, '|', len(papers), 'papers,', len(rows), 'items')


def mark(reviewer, paper_ids):
    reviewer = re.sub(r'[^A-Za-z0-9_.-]+', '_', str(reviewer).strip())
    if not reviewer:
        raise ValueError('A reviewer name is required.')
    BACKUP.mkdir(parents=True, exist_ok=True)
    for pid in paper_ids:
        path = GOLD / f'{pid}.json'
        g = a.load_json(path)
        backup = BACKUP / f'{pid}.json'
        if not backup.exists():
            shutil.copy2(path, backup)
        g['annotation_status'] = f'reviewed_by_{reviewer}'
        g['reviewed_at'] = a.utcnow()
        a.save_json(path, g)
        print('marked reviewed:', pid)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['sheet', 'mark'])
    p.add_argument('--split', default='all', choices=['dev', 'test', 'all'])
    p.add_argument('--reviewer')
    p.add_argument('--paper', nargs='*', default=[])
    args = p.parse_args()
    if args.command == 'sheet':
        sheet(args.split)
    else:
        mark(args.reviewer, args.paper)


if __name__ == '__main__':
    main()
