"""Additional generic review warnings; never edits predictions or computes accuracy."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import re
import unicodedata

NUMBER=re.compile(r'(?<![\w.])[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')


def review_flags(fact):
    flags=[]
    quotes=[unicodedata.normalize('NFKC',str(e.get('quote',''))) for e in fact.get('evidence',[])]
    value=fact.get('value')
    for quote in quotes:
        numbers=list(NUMBER.finditer(quote))
        if len(numbers)>=4:
            remainder=quote[numbers[0].start():]
            long_words=[w for w in re.findall(r'[A-Za-z]+',remainder) if len(w)>2]
            if len(long_words)<=1:
                flags.append('comparison_row_target_column_unverified')
        if isinstance(value,(int,float)) and not isinstance(value,bool):
            literal=re.escape(f'{value:g}')
            pattern=rf'(?:\bin|\bequation|\beq\.?|\bfig\.?|\btable)\s*\(\s*{literal}\s*\)'
            if re.search(pattern,quote,re.I):
                unit=str(fact.get('unit') or '')
                associated=re.search(rf'(?<![\d.]){literal}\s*{re.escape(unit)}(?![A-Za-z])',quote) if unit else None
                if not associated:flags.append('reference_number_used_as_quantity_review')
        condition=str(fact.get('conditions','')).strip()
        if re.fullmatch(r'[+-]?\d+(?:\.\d+)?\s*%',condition) and ('σ' in quote or '𝜎' in quote):
            flags.append('unlabeled_statistical_variability_in_conditions')
        if fact.get('role')=='design_requirement':
            if re.search(r'implemented|accommodates|achieves',quote,re.I) and not re.search(r'must|required|target|specification',quote,re.I):
                flags.append('reported_capability_labeled_requirement_review')
    if isinstance(value,list) and len(value)==2 and fact.get('operator')!='range':
        flags.append('interval_operator_needs_review')
    return sorted(set(flags))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--project',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();root=args.project.resolve()
    base=root/'results/pagewise_development_v1';dest=root/'results/pagewise_guard_review_v1'
    dest.mkdir(parents=True,exist_ok=True)
    rows=[];summary=[];hashes={}
    for path in sorted(base.glob('*/*/numeric_candidates.json')):
        task=json.loads(path.read_text());pid=path.parent.parent.name;method=path.parent.name
        hashes[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
        flagged=0
        for f in task['facts']:
            flags=review_flags(f);flagged+=bool(flags)
            rows.append({'paper_id':pid,'method':method,'fact_id':f['id'],'name':f['name'],
                         'value':json.dumps(f['value']),'unit':f.get('unit'),
                         'review_warnings':'; '.join(flags),'human_verdict':'','human_notes':''})
        summary.append({'paper_id':pid,'method':method,'retained_candidates':len(task['facts']),
                        'candidates_with_additional_warnings':flagged,
                        'candidates_without_additional_warnings':len(task['facts'])-flagged})
    if not rows:raise SystemExit('No pagewise results found in the specified project.')
    for filename,records in [('candidate_review.csv',rows),('summary.csv',summary)]:
        with (dest/filename).open('w',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    (dest/'provenance.json').write_text(json.dumps({'input_sha256':hashes,
        'policy':'Review warnings only. Raw predictions unchanged. Unflagged does not mean correct. No precision, recall or F1 inferred from these counts.'},indent=2))
    print(json.dumps(summary,indent=2))
    print('Additional review files saved in:',dest)
    print('These are review warnings, not automatic factual verdicts or accuracy scores.')


if __name__=='__main__':main()
