"""Recover existing page-probe JSON arrays without running inference.

Original responses/summaries are preserved. New recovery results go to a
separate directory. Also patches the probe parser for future calls.
"""
from pathlib import Path
import argparse
import ast
import collections
import importlib.util
import json
import re
import shutil

HELPER = '''
def parse_claims_response(text):
    import json
    import re
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\\s*', '', text)
        text = re.sub(r'\\s*```\\s*$', '', text)
    data = json.loads(text)
    claims = data if isinstance(data, list) else data.get('claims') if isinstance(data, dict) else None
    if not isinstance(claims, list):
        raise ValueError('Expected a claims object or a bare list of claim objects')
    if not all(isinstance(item, dict) and 'name' in item and 'value' in item and 'quote' in item for item in claims):
        raise ValueError('List contains objects that are not extraction claims')
    return claims
'''


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--project',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();root=args.project.resolve()
    a=load_module('recovery_parta',root/'part_a.py')
    probe_path=root/'part_a_grounded_probe.py'
    source=probe_path.read_text(encoding='utf-8')
    output=root/'results/probe_parser_recovery_v1/ota_2508_05499/page_3'
    output.mkdir(parents=True,exist_ok=True)
    if 'def parse_claims_response(' not in source:
        old="obj=a.parse_model_json(raw)\n                claims=obj.get('claims')\n                if not isinstance(claims,list):raise ValueError('Expected a claims list')"
        if source.count(old)!=1:
            raise RuntimeError('Unexpected probe source. Nothing was changed.')
        updated=source.replace(old,'claims=parse_claims_response(raw)',1)
        updated=updated.replace('\nINSTRUCTIONS = ',HELPER+'\nINSTRUCTIONS = ',1)
        ast.parse(updated)
        shutil.copy2(probe_path,output/'probe_before_parser_patch.py')
        probe_path.write_text(updated,encoding='utf-8')
    probe=load_module('recovery_probe',probe_path)
    for method in ['plain','structured']:
        previous=root/'results/grounded_probe_v1/ota_2508_05499/page_3'/method
        response=previous/'raw_response.txt'
        claims=probe.parse_claims_response(response.read_text(encoding='utf-8'))
        pack=a.load_json(root/'data/prepared/ota_2508_05499'/f'{method}.json')
        pack['sources']=[s for s in pack['sources'] if s['page']==3]
        checked,anchored=probe.inspect_claims(a,claims,pack)
        dest=output/method
        a.save_json(dest/'all_claims_with_checks.json',checked)
        task={'schema_version':'1.0','circuit_id':'ota_2508_05499','facts':anchored,'missing_inputs':[]}
        a.save_json(dest/'anchored_numeric_candidates.json',task)
        summary={'method':method,'page':3,'raw_claims':len(claims),
                 'mechanically_anchored_candidates':len(anchored),
                 'flagged_claims':sum(bool(r['flags']) for r in checked),
                 'flags':dict(collections.Counter(f for r in checked for f in r['flags'])),
                 'original_summary':a.load_json(previous/'summary.json'),
                 'raw_response_sha256':a.digest(response),
                 'note':'Recovered/rechecked saved output only; no model call. Raw response and original summary preserved. Mechanical counts are not semantic precision or recall.'}
        a.save_json(dest/'summary.json',summary)
        print(method,':',len(claims),'raw claims;',len(anchored),'mechanically anchored;',summary['flagged_claims'],'flagged')
        for fact in anchored:
            print(' ',fact['name'],fact['value'],fact['unit'],fact['role'],fact['conditions'])
    print('Original probe files preserved. Recovery files:',output)


if __name__=='__main__':
    main()
