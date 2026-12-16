"""Development-only numeric extraction probe. Preserves raw claims and all rejections.

Uses a single page, two matched input conditions, and no gold annotations.
Mechanical anchoring is not semantic validation. This is not a final benchmark.
"""
from pathlib import Path
import collections
import json
import math
import re
import time

def parse_claims_response(text):
    import json
    import re
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```\s*$', '', text)
    data = json.loads(text)
    claims = data if isinstance(data, list) else data.get('claims') if isinstance(data, dict) else None
    if not isinstance(claims, list):
        raise ValueError('Expected a claims object or a bare list of claim objects')
    if not all(isinstance(item, dict) and 'name' in item and 'value' in item and 'quote' in item for item in claims):
        raise ValueError('List contains objects that are not extraction claims')
    return claims

INSTRUCTIONS = '''Extract explicitly stated NUMERICAL facts about the main proposed
circuit from this ONE PAGE. Return a JSON object with a claims list. Each claim
has exactly these keys: name, value, unit, operator, role, conditions, quote.
Value must be a number or a list of two numerical bounds. Unit is a separate
string. Operator is =, ~, >, <, >=, <=, or range. Conditions is a string.
Quote must be a verbatim continuous passage copied from the supplied page text
or table, including the actual quantity. Do not invent a quote or source ID.
Return an empty claims list if this page has no relevant supported quantities.

Role must be one of implementation, design_requirement, reported_measurement,
reported_simulation, reported_result_unspecified, test_definition.
Implementation covers process node, circuit supply setting, physical area and
component sizes/counts. Measured performance MUST use reported_measurement;
simulation results MUST use reported_simulation. Preserve frequency, load,
gain mode, temperature, test configuration and sample averaging in conditions.
A measurement is not a target. A comparison-table entry belongs to this circuit
only when it is in the This Work column. Ignore other works and references.

Names must describe the physical quantity, in snake_case. DC gain is dc_gain;
gain-bandwidth product is unity_gain_bandwidth; current is in A or its multiples;
voltage overshoot/undershoot is in V; slew_rate is in V/time. A transistor bias
current is bias_current, not automatically total quiescent_current. A ratio of
figures of merit is a fom_improvement_ratio, not power_added_efficiency.
Use process_node for numerical technology feature size. Use area for die area.

Do not emit fields marked unknown or not specified. Do not invent ports,
conditions or metrics. Do not repeat claims. There is no required list length.
The images may clarify context; this diagnostic requires text/table quotes for
every numerical claim. Visual-only findings remain outside this probe.

FICTIONAL example only: A fictitious circuit uses a 2 V supply. Its measured DC
gain is 12 dB with a 5 pF load.
Example output:
{"claims":[{"name":"supply_voltage","value":2,"unit":"V","operator":"=","role":"implementation","conditions":"","quote":"A fictitious circuit uses a 2 V supply."},{"name":"dc_gain","value":12,"unit":"dB","operator":"=","role":"reported_measurement","conditions":"5 pF load","quote":"Its measured DC gain is 12 dB with a 5 pF load."}]}
END EXAMPLE. Use only the actual page supplied next, not the fictional example.
Return the populated data object, never a schema or template description.'''

DIMENSIONS = {'process_node':'m','supply_voltage':'V','output_voltage':'V',
              'bias_current':'A','load_current':'A','quiescent_current':'A',
              'power_consumption':'W','load_capacitance':'F','area':'m^2',
              'unity_gain_bandwidth':'Hz','operating_frequency':'Hz',
              'settling_time':'s','slew_rate':'V/s','overshoot':'V','undershoot':'V',
              'dc_gain':'dB','gain':'dB','psrr':'dB','noise_figure':'dB'}
PERFORMANCE = {'power_consumption','dc_gain','gain','unity_gain_bandwidth','phase_margin',
               'noise_figure','psrr','settling_time','slew_rate','overshoot','undershoot',
               'power_added_efficiency','fom_improvement_ratio'}


def inspect_claims(a, claims, page_pack):
    inspected, anchored, seen = [], [], set()
    for index, claim in enumerate(claims):
        row = {'claim_index':index,'claim':claim,'flags':[]}
        if not isinstance(claim,dict):
            row['flags'].append('not_an_object');inspected.append(row);continue
        required={'name','value','unit','operator','role','conditions','quote'}
        if set(claim)!=required:
            row['flags'].append('incorrect_fields')
        quote=str(claim.get('quote',''))
        nq=a.normalized_text(quote)
        # Exact normalized text lookup binds the known page and source. It does
        # not infer a source from the reference labels or repair factual values.
        hits=[s for s in page_pack['sources'] if len(nq)>=12 and nq in a.normalized_text(s['text'])]
        if len(hits)!=1:
            row['flags'].append('quote_not_found' if not hits else 'ambiguous_quote_source')
        name=a.canonical_name(claim.get('name',''))
        value=claim.get('value')
        values=value if isinstance(value,list) else [value]
        if not values or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in values):
            row['flags'].append('non_numeric_value')
        else:
            literal_numbers=[]
            for s in re.findall(r'(?<![\w.])[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',a.normalized_text(quote)):
                try:literal_numbers.append(float(s))
                except ValueError:pass
            if not all(any(math.isclose(v,n,rel_tol=1e-8,abs_tol=1e-12) for n in literal_numbers) for v in values):
                row['flags'].append('value_not_literal_in_quote')
            if name in DIMENSIONS:
                try:
                    _,actual=a.numeric_base(value,claim.get('unit'))
                    _,expected=a.numeric_base(1,DIMENSIONS[name])
                    if actual!=expected:row['flags'].append('dimension_mismatch')
                except Exception:row['flags'].append('invalid_unit')
        if name in PERFORMANCE and claim.get('role')=='implementation':
            row['flags'].append('performance_role_requires_review')
        key=json.dumps({k:claim.get(k) for k in ['name','value','unit','operator','role','conditions']},sort_keys=True)
        if key in seen:row['flags'].append('duplicate')
        seen.add(key)
        if not row['flags']:
            source=hits[0]
            role=claim['role']
            category=('reported_results' if role.startswith('reported_') else 'objectives' if role=='design_requirement'
                      else 'test_definitions' if role=='test_definition' else 'technology' if name=='process_node'
                      else 'supply' if name=='supply_voltage' else 'load' if name.startswith('load_') else 'design_assets')
            fact={'id':f'f{len(anchored)+1}','category':category,'name':name,'value':value,
                  'unit':claim.get('unit'),'operator':claim.get('operator'),'role':role,
                  'conditions':claim.get('conditions'),'status':'supported',
                  'evidence':[{'source_id':source['source_id'],'page':source['page'],'quote':quote}]}
            task={'schema_version':'1.0','circuit_id':page_pack['paper_id'],'facts':[fact],'missing_inputs':[]}
            check=a.validate_task(task,page_pack)
            if not check['schema_valid']:row['flags'].append('schema_invalid')
            else:anchored.append(fact)
        inspected.append(row)
    return inspected, anchored


def run_probe(a, paper_id='ota_2508_05499', page=3):
    a.configure_cache()
    import torch
    from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration,set_seed
    from qwen_vl_utils import process_vision_info
    if not torch.cuda.is_available():raise RuntimeError('Run this probe on the allocated A100.')
    set_seed(42)
    dest=a.ROOT/'results/grounded_probe_v1'/paper_id/f'page_{page}'
    if any(dest.glob('*/summary.json')):
        raise RuntimeError('Probe results already exist. Preserve them and choose a new probe version before rerunning.')
    packs={}
    for method in ['plain','structured']:
        original=a.load_json(a.ROOT/'data/prepared'/paper_id/(method+'.json'))
        pack={'paper_id':paper_id,'sources':[s for s in original['sources'] if s['page']==page]}
        if not pack['sources']:raise ValueError(f'No evidence on page {page} for {method}')
        packs[method]=pack
    processor=AutoProcessor.from_pretrained(a.MODEL_ID,revision=a.MODEL_REVISION,use_fast=False,min_pixels=256*28*28,max_pixels=512*28*28)
    print('Loading cached Qwen model for one-page diagnostic...',flush=True)
    model=Qwen2_5_VLForConditionalGeneration.from_pretrained(a.MODEL_ID,revision=a.MODEL_REVISION,torch_dtype=torch.bfloat16,device_map='auto',attn_implementation='sdpa')
    model.eval();summaries=[]
    try:
        for method,pack in packs.items():
            out=dest/method;out.mkdir(parents=True,exist_ok=True)
            content=[{'type':'text','text':f'Actual circuit ID: {paper_id}\nPDF page: {page}\nPAGE EVIDENCE\n'+a.render_evidence(pack)}]
            images=a.choose_images(pack,2) if method=='structured' else []
            for s in images:content.append({'type':'image','image':str(a.ROOT/s['image_path'])})
            messages=[{'role':'system','content':INSTRUCTIONS},{'role':'user','content':content}]
            rendered=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
            image_inputs,video_inputs=process_vision_info(messages)
            inputs=processor(text=[rendered],images=image_inputs,videos=video_inputs,padding=True,return_tensors='pt').to(model.device)
            if inputs.input_ids.shape[-1]>24576:raise RuntimeError('Page exceeds diagnostic input budget.')
            start=time.perf_counter()
            print('Extracting',method,'page',page,flush=True)
            with torch.inference_mode():generated=model.generate(**inputs,do_sample=False,max_new_tokens=4096,use_cache=True)
            tail=generated[:,inputs.input_ids.shape[1]:]
            raw=processor.batch_decode(tail,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
            (out/'raw_response.txt').write_text(raw,encoding='utf-8')
            try:
                claims=parse_claims_response(raw)
                inspected,anchored=inspect_claims(a,claims,pack)
                a.save_json(out/'all_claims_with_checks.json',inspected)
                task={'schema_version':'1.0','circuit_id':paper_id,'facts':anchored,'missing_inputs':[]}
                a.save_json(out/'anchored_numeric_candidates.json',task)
                summary={'method':method,'page':page,'raw_claims':len(claims),
                         'mechanically_anchored_candidates':len(anchored),
                         'flagged_claims':sum(bool(r['flags']) for r in inspected),
                         'flags':dict(collections.Counter(f for r in inspected for f in r['flags'])),
                         'seconds':round(time.perf_counter()-start,3),
                         'input_tokens':int(inputs.input_ids.shape[-1]),'output_tokens':int(tail.shape[-1]),
                         'generation_limit_reached':int(tail.shape[-1])>=4096,
                         'note':'Development-only page probe. Anchoring and dimensions are necessary checks, not semantic accuracy. All raw/flagged claims are preserved; filtered counts are not precision or F1.'}
            except Exception as error:
                summary={'method':method,'page':page,'error':str(error),'seconds':round(time.perf_counter()-start,3)}
            a.save_json(out/'summary.json',summary);summaries.append(summary)
            print(json.dumps(summary,indent=2),flush=True)
            del inputs,generated,tail
            torch.cuda.empty_cache()
    finally:
        del model,processor
        torch.cuda.empty_cache()
    return summaries
