"""Resumable page-based DEVELOPMENT extraction, with matched input conditions.

Outputs are numeric drafts pending semantic/completeness review, not final task
records or benchmark scores. Raw claims and rejected candidates are retained.
"""
from pathlib import Path
import collections
import hashlib
import json
import time


def _hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def _aggregate(a, probe, paper_id, methods, pages, base):
    rows=[]
    for method in methods:
        unique={}; raw_count=flagged_count=anchored_count=failed_pages=0
        flags=collections.Counter()
        for page in pages:
            out=base/method/'pages'/f'page_{page}'
            state=a.load_json(out/'state.json')
            if state['status']!='finished':
                failed_pages+=1
                continue
            checked=a.load_json(out/'all_claims_with_checks.json')
            task=a.load_json(out/'anchored_numeric_candidates.json')
            raw_count+=len(checked)
            flagged_count+=sum(bool(r['flags']) for r in checked)
            flags.update(f for r in checked for f in r['flags'])
            anchored_count+=len(task['facts'])
            for fact in task['facts']:
                key=_hash({k:fact[k] for k in ['name','value','unit','operator','role','conditions']})
                if key not in unique:
                    unique[key]=dict(fact,evidence=list(fact['evidence']))
                else:
                    for evidence in fact['evidence']:
                        if evidence not in unique[key]['evidence']:
                            unique[key]['evidence'].append(evidence)
        facts=list(unique.values())
        for index,fact in enumerate(facts,1):fact['id']=f'f{index}'
        task={'schema_version':'1.0','circuit_id':paper_id,'facts':facts,'missing_inputs':[]}
        a.save_json(base/method/'numeric_candidates.json',task)
        summary={'paper_id':paper_id,'method':method,'requested_pages':list(pages),
                 'failed_pages':failed_pages,'raw_claims':raw_count,'flagged_claims':flagged_count,
                 'anchored_before_merge':anchored_count,'exact_duplicate_merges':anchored_count-len(facts),
                 'unique_anchored_candidates':len(facts),'flags':dict(flags),
                 'review_status':'Mechanical checks only. Semantic accuracy and missing-input completeness require review. Counts are not precision, recall or F1.'}
        a.save_json(base/method/'summary.json',summary)
        lines=[f'# Numerical draft: {paper_id} ({method})','',
               '**Pending semantic and completeness review. This is not a complete design task.**','',
               'Only mechanically anchored candidates are listed below. All raw and flagged claims remain in the per-page files. The missing_inputs list has not been assessed by this numeric stage.','']
        for fact in facts:
            ev=fact['evidence'][0]
            lines.extend([f"- **{fact['name']}**: {fact['operator']} {fact['value']} {fact['unit']}. "
                          f"Role: {fact['role']}. Conditions: {fact['conditions'] or 'not captured'}. "
                          f"Source: PDF page {ev['page']}, `{ev['source_id']}`.",
                          '  Evidence: '+ev['quote'],''])
        (base/method/'numerical_draft.md').write_text('\n'.join(lines),encoding='utf-8')
        rows.append(summary)
        print(json.dumps(summary,indent=2),flush=True)
    a.save_json(base/'comparison_summary.json',rows)
    return rows


def run_pages(a, paper_id='ota_2508_05499', pages=None):
    import importlib
    import part_a_grounded_probe as probe
    probe=importlib.reload(probe)
    if not hasattr(probe,'parse_claims_response'):
        raise RuntimeError('Run recover_parta_probe.py first, then reload the probe module or restart its import.')
    paper=next((p for p in a.papers('dev') if p['paper_id']==paper_id),None)
    if paper is None:raise ValueError('This runner is restricted to the two development papers.')
    packs={m:a.load_json(a.ROOT/'data/prepared'/paper_id/(m+'.json')) for m in ['plain','structured']}
    count=min(p['included_pages'] for p in packs.values())
    pages=list(range(1,count+1)) if pages is None else list(pages)
    if not pages or any(p<1 or p>count for p in pages):raise ValueError('Invalid PDF page selection')
    methods=['plain','structured']
    base=a.ROOT/'results/pagewise_development_v1'/paper_id
    config={'model_id':a.MODEL_ID,'model_revision':a.MODEL_REVISION,'prompt_sha256':_hash(probe.INSTRUCTIONS),
            'probe_source_sha256':a.digest(Path(probe.__file__)),
            'runner_source_sha256':a.digest(__file__),'max_images':2,'max_new_tokens':4096,
            'input_token_limit':24576,'max_pixels':512*28*28,'seed':42,'do_sample':False,
            'evidence_sha256':{m:a.digest(a.ROOT/'data/prepared'/paper_id/(m+'.json')) for m in methods}}
    config_path=base/'config.json'
    if config_path.exists() and a.load_json(config_path)!=config:
        raise RuntimeError('Existing pagewise run has different settings. Preserve it and use a new experiment version.')
    a.save_json(config_path,config)
    pending=[]

    def finish(raw,pack,out,metadata):
        try:
            claims=probe.parse_claims_response(raw)
            inspected,anchored=probe.inspect_claims(a,claims,pack)
            a.save_json(out/'all_claims_with_checks.json',inspected)
            a.save_json(out/'anchored_numeric_candidates.json',{'schema_version':'1.0','circuit_id':paper_id,'facts':anchored,'missing_inputs':[]})
            state={**metadata,'status':'finished','raw_claims':len(claims),'anchored_candidates':len(anchored),
                   'flags':dict(collections.Counter(f for r in inspected for f in r['flags']))}
        except Exception as error:
            state={**metadata,'status':'parse_failed','error':str(error)}
        a.save_json(out/'state.json',state)
        print(paper_id,metadata['method'],'page',metadata['page'],state['status'],
              'claims',state.get('raw_claims'),'anchored',state.get('anchored_candidates'),flush=True)

    for page in pages:
        for method in methods:
            out=base/method/'pages'/f'page_{page}'
            out.mkdir(parents=True,exist_ok=True)
            pack={'paper_id':paper_id,'sources':[s for s in packs[method]['sources'] if s['page']==page]}
            if not pack['sources']:raise ValueError(f'No {method} sources on page {page}')
            metadata={'method':method,'page':page}
            state_path=out/'state.json'
            if state_path.exists() and a.load_json(state_path)['status'] in ['finished','parse_failed']:
                print('Reusing saved attempt:',method,'page',page,flush=True)
                continue
            previous=a.ROOT/'results/grounded_probe_v1'/paper_id/f'page_{page}'/method
            reuse=previous/'raw_response.txt'
            if reuse.exists():
                raw=reuse.read_text(encoding='utf-8')
                (out/'raw_response.txt').write_text(raw,encoding='utf-8')
                metadata.update(origin='reused_saved_one_page_probe',original_response_sha256=a.digest(reuse))
                if (previous/'summary.json').exists():
                    metadata['original_summary']=a.load_json(previous/'summary.json')
                finish(raw,pack,out,metadata)
            elif (out/'raw_response.txt').exists():
                finish((out/'raw_response.txt').read_text(encoding='utf-8'),pack,out,
                       dict(metadata,origin='recovered_saved_response'))
            else:pending.append((method,page,pack,out))

    if pending:
        a.configure_cache()
        import torch
        from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration,set_seed
        from qwen_vl_utils import process_vision_info
        if not torch.cuda.is_available():raise RuntimeError('Continue in an allocated A100 session. Saved pages are preserved.')
        set_seed(42)
        processor=AutoProcessor.from_pretrained(a.MODEL_ID,revision=a.MODEL_REVISION,use_fast=False,min_pixels=256*28*28,max_pixels=512*28*28)
        print('Loading cached model once for',len(pending),'remaining page/method attempts.',flush=True)
        model=Qwen2_5_VLForConditionalGeneration.from_pretrained(a.MODEL_ID,revision=a.MODEL_REVISION,torch_dtype=torch.bfloat16,device_map='auto',attn_implementation='sdpa')
        model.eval()
        try:
            for method,page,pack,out in pending:
                metadata={'method':method,'page':page,'origin':'new_inference','started_at':a.utcnow(),'status':'running'}
                a.save_json(out/'state.json',metadata)
                content=[{'type':'text','text':f'Actual circuit ID: {paper_id}\nPDF page: {page}\nPAGE EVIDENCE\n'+a.render_evidence(pack)}]
                images=a.choose_images(pack,2) if method=='structured' else []
                for s in images:content.append({'type':'image','image':str(a.ROOT/s['image_path'])})
                messages=[{'role':'system','content':probe.INSTRUCTIONS},{'role':'user','content':content}]
                text=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
                image_inputs,video_inputs=process_vision_info(messages)
                inputs=processor(text=[text],images=image_inputs,videos=video_inputs,padding=True,return_tensors='pt').to(model.device)
                if inputs.input_ids.shape[-1]>24576:raise RuntimeError('Page exceeds the fixed input budget.')
                start=time.perf_counter()
                print('Extracting',paper_id,method,'page',page,flush=True)
                with torch.inference_mode():generated=model.generate(**inputs,do_sample=False,max_new_tokens=4096,use_cache=True)
                tail=generated[:,inputs.input_ids.shape[1]:]
                raw=processor.batch_decode(tail,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
                (out/'raw_response.txt').write_text(raw,encoding='utf-8')
                metadata.update(seconds=round(time.perf_counter()-start,3),input_tokens=int(inputs.input_ids.shape[-1]),
                                output_tokens=int(tail.shape[-1]),generation_limit_reached=int(tail.shape[-1])>=4096,
                                finished_at=a.utcnow(),image_source_ids=[s['source_id'] for s in images])
                finish(raw,pack,out,metadata)
                del inputs,generated,tail
                torch.cuda.empty_cache()
        finally:
            del model,processor
            torch.cuda.empty_cache()
    return _aggregate(a,probe,paper_id,methods,pages,base)
