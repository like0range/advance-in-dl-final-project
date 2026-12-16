"""Mechanical sanity checks of data/gold_v3 (structure only; not a semantic review)."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import part_a as a
from parta import names
man = {p['paper_id']: p for p in a.load_json(ROOT / 'data/manifest_v3.json')['papers']}
bad = 0
for path in sorted((ROOT / 'data/gold_v3').glob('*.json')):
    g = json.loads(path.read_text(encoding='utf-8'))
    pid = g['paper_id']; issues = []
    if pid not in man: issues.append('not in manifest')
    for k in ['circuit_type', 'function', 'topology', 'quantities', 'checklist', 'scope_names']:
        if k not in g: issues.append('missing ' + k)
    for q in g.get('quantities', []):
        if q['operator'] not in q.get('accepted_operators', [q['operator']]): issues.append(q['gold_id'] + ' operator')
        for pat in q.get('condition_patterns', []):
            try: re.compile(pat)
            except re.error as e: issues.append(f"{q['gold_id']} regex {e}")
        if isinstance(q['value'], (int, float, list)):
            try: a.numeric_base(q['value'], q.get('unit'))
            except Exception as e: issues.append(f"{q['gold_id']} unit {q.get('unit')!r}: {e}")
        else: issues.append(f"{q['gold_id']} non-numeric value {q['value']!r}")
        if not q.get('acceptable_pages'): issues.append(q['gold_id'] + ' no pages')
        if names.canonical(q['name']) != q['name']: issues.append(f"{q['gold_id']} name {q['name']}->{names.canonical(q['name'])}")
    fam = names.QUANTITY_CHECKLIST.get(g['family'] if g['family'] != 'op_amp' else 'op_amp', [])
    for item in fam:
        if item not in g['checklist']: issues.append('checklist lacks ' + item)
    n = len(g.get('quantities', []))
    print(f"{pid:18s} {g['family']:8s} q={n:2d} tc={len(g.get('test_conditions',[]))} "
          f"dv={len(g.get('design_variables',[]))} ob={len(g.get('stated_objectives',[]))} issues={len(issues)}")
    for i in issues: print('    ', i)
    bad += bool(issues)
print('files with issues:', bad)
missing = sorted(set(man) - {p.stem for p in (ROOT / "data/gold_v3").glob("*.json")})
fam_bad = [pid for pid in man if (ROOT / "data/gold_v3" / f"{pid}.json").exists() and
           json.loads((ROOT / "data/gold_v3" / f"{pid}.json").read_text(encoding="utf-8"))["family"] not in names.QUANTITY_CHECKLIST]
print("manifest papers without gold:", missing)
print("unknown families:", fam_bad)
