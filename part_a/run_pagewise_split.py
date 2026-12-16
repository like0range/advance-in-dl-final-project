"""Resumable pagewise extraction for a chosen split, probe version and experiment name.

Generalises run_parta_pages.run_pages (which stays unchanged and dev-only):
  * any probe module exposing INSTRUCTIONS, parse_claims_response and inspect_claims;
  * results go to results/pagewise_<split>_<exp>/<paper_id>/ (never an existing run);
  * responses from results/grounded_probe_v1 are never reused;
  * --split test requires protocol_frozen.json (part_a.check_frozen) AND
    protocol_pagewise_frozen.json naming this probe, runner and experiment;
  * --reprocess-from re-checks saved dev raw responses with a new probe (CPU only).

Outputs are numeric drafts pending semantic review, not benchmark scores.
"""
from pathlib import Path
import argparse
import collections
import importlib
import json
import sys
import time

import part_a as a
from run_parta_pages import _aggregate, _hash

MAX_IMAGES = 2
MAX_NEW_TOKENS = 4096
INPUT_TOKEN_LIMIT = 24576
MAX_PIXELS = 512 * 28 * 28
MIN_PIXELS = 256 * 28 * 28
METHODS = ['plain', 'structured']
PAGEWISE_FREEZE = a.ROOT / 'protocol_pagewise_frozen.json'


def check_pagewise_frozen(probe, exp):
    a.check_frozen()  # gold, prompt, schema, manifest and part_a.py unchanged since freeze
    if not PAGEWISE_FREEZE.exists():
        raise RuntimeError('Held-out pagewise run needs protocol_pagewise_frozen.json (freeze_pagewise.py).')
    frozen = a.load_json(PAGEWISE_FREEZE)
    expected = {'probe_module': probe.__name__, 'probe_source_sha256': a.digest(Path(probe.__file__)),
                'instructions_sha256': _hash(probe.INSTRUCTIONS), 'runner_source_sha256': a.digest(Path(__file__)),
                'experiment': exp}
    for key, value in expected.items():
        if frozen.get(key) != value:
            raise RuntimeError(f'Pagewise freeze differs in {key}; preserve this run and refreeze deliberately.')
    for pid, digest in frozen['gold_sha256'].items():
        if a.digest(a.ROOT / 'data/gold' / (pid + '.json')) != digest:
            raise RuntimeError(pid + ' references changed after the pagewise freeze.')
    return frozen


def run(split, exp, probe_name, only=None, reprocess_from=None):
    probe = importlib.import_module(probe_name)
    for attr in ['INSTRUCTIONS', 'parse_claims_response', 'inspect_claims']:
        if not hasattr(probe, attr):
            raise RuntimeError(f'{probe_name} lacks {attr}')
    if split == 'test':
        if reprocess_from:
            raise ValueError('Reprocessing saved responses is a development-only tool.')
        check_pagewise_frozen(probe, exp)
    elif split != 'dev':
        raise ValueError('split must be dev or test')
    if reprocess_from:
        reprocess_from = (a.ROOT / reprocess_from).resolve()
        if not reprocess_from.is_dir():
            raise FileNotFoundError(reprocess_from)
    selected = a.papers(split, only)
    if not selected:
        raise ValueError('No papers selected for split ' + split)
    root = a.ROOT / 'results' / f'pagewise_{split}_{exp}'
    all_rows, pending = [], []
    plans = {}
    for paper in selected:
        pid = paper['paper_id']
        packs = {m: a.load_json(a.ROOT / 'data/prepared' / pid / (m + '.json')) for m in METHODS}
        pages = list(range(1, min(p['included_pages'] for p in packs.values()) + 1))
        base = root / pid
        config = {'split': split, 'experiment': exp, 'model_id': a.MODEL_ID, 'model_revision': a.MODEL_REVISION,
                  'probe_module': probe_name, 'prompt_sha256': _hash(probe.INSTRUCTIONS),
                  'probe_source_sha256': a.digest(Path(probe.__file__)),
                  'runner_source_sha256': a.digest(Path(__file__)),
                  'max_images': MAX_IMAGES, 'max_new_tokens': MAX_NEW_TOKENS, 'input_token_limit': INPUT_TOKEN_LIMIT,
                  'max_pixels': MAX_PIXELS, 'seed': 42, 'do_sample': False,
                  'reprocess_from': str(reprocess_from.relative_to(a.ROOT)) if reprocess_from else None,
                  'evidence_sha256': {m: a.digest(a.ROOT / 'data/prepared' / pid / (m + '.json')) for m in METHODS}}
        config_path = base / 'config.json'
        if config_path.exists() and a.load_json(config_path) != config:
            raise RuntimeError(f'{base} exists with different settings. Use a new --exp name.')
        base.mkdir(parents=True, exist_ok=True)
        a.save_json(config_path, config)
        plans[pid] = (pages, base)
        for page in pages:
            for method in METHODS:
                out = base / method / 'pages' / f'page_{page}'
                out.mkdir(parents=True, exist_ok=True)
                pack = {'paper_id': pid, 'sources': [s for s in packs[method]['sources'] if s['page'] == page]}
                if not pack['sources']:
                    raise ValueError(f'No {method} sources on {pid} page {page}')
                meta = {'method': method, 'page': page}
                state_path = out / 'state.json'
                if state_path.exists() and a.load_json(state_path)['status'] in ['finished', 'parse_failed']:
                    continue
                if reprocess_from:
                    src = reprocess_from / pid / method / 'pages' / f'page_{page}' / 'raw_response.txt'
                    if not src.exists():
                        raise FileNotFoundError(src)
                    raw = src.read_text(encoding='utf-8')
                    (out / 'raw_response.txt').write_text(raw, encoding='utf-8')
                    prior = src.parent / 'state.json'
                    meta.update(origin='reprocessed_saved_response', source_response_sha256=a.digest(src),
                                source_state=a.load_json(prior) if prior.exists() else None)
                    finish(probe, raw, pack, out, meta)
                elif (out / 'raw_response.txt').exists():
                    finish(probe, (out / 'raw_response.txt').read_text(encoding='utf-8'), pack, out,
                           dict(meta, origin='recovered_saved_response'))
                else:
                    pending.append((pid, method, page, pack, out))
    if pending:
        generate(probe, pending)
    for pid, (pages, base) in plans.items():
        all_rows.extend(_aggregate(a, probe, pid, METHODS, pages, base))
    a.save_json(root / 'run_summary.json', all_rows)
    return all_rows


def finish(probe, raw, pack, out, meta):
    try:
        claims = probe.parse_claims_response(raw)
        inspected, anchored = probe.inspect_claims(a, claims, pack)
        a.save_json(out / 'all_claims_with_checks.json', inspected)
        a.save_json(out / 'anchored_numeric_candidates.json',
                    {'schema_version': '1.0', 'circuit_id': pack['paper_id'], 'facts': anchored, 'missing_inputs': []})
        state = {**meta, 'status': 'finished', 'raw_claims': len(claims), 'anchored_candidates': len(anchored),
                 'flags': dict(collections.Counter(f for r in inspected for f in r['flags']))}
    except Exception as error:
        state = {**meta, 'status': 'parse_failed', 'error': str(error)}
    a.save_json(out / 'state.json', state)
    print(pack['paper_id'], meta['method'], 'page', meta['page'], state['status'],
          'claims', state.get('raw_claims'), 'anchored', state.get('anchored_candidates'), flush=True)


def generate(probe, pending):
    a.configure_cache()
    import torch
    from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration, set_seed
    from qwen_vl_utils import process_vision_info
    if not torch.cuda.is_available():
        raise RuntimeError('Pending pages need a GPU job. Saved pages are preserved.')
    set_seed(42)
    processor = AutoProcessor.from_pretrained(a.MODEL_ID, revision=a.MODEL_REVISION, use_fast=False,
                                              min_pixels=MIN_PIXELS, max_pixels=MAX_PIXELS)
    print('Loading cached model for', len(pending), 'page/method attempts.', flush=True)
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        a.MODEL_ID, revision=a.MODEL_REVISION, torch_dtype=torch.bfloat16,
        device_map='auto', attn_implementation='sdpa').eval()
    try:
        for pid, method, page, pack, out in pending:
            meta = {'method': method, 'page': page, 'origin': 'new_inference', 'started_at': a.utcnow(),
                    'status': 'running'}
            a.save_json(out / 'state.json', meta)
            content = [{'type': 'text', 'text': f'Actual circuit ID: {pid}\nPDF page: {page}\nPAGE EVIDENCE\n'
                        + a.render_evidence(pack)}]
            images = a.choose_images(pack, MAX_IMAGES) if method == 'structured' else []
            for s in images:
                content.append({'type': 'image', 'image': str(a.ROOT / s['image_path'])})
            messages = [{'role': 'system', 'content': probe.INSTRUCTIONS}, {'role': 'user', 'content': content}]
            text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            image_inputs, video_inputs = process_vision_info(messages)
            inputs = processor(text=[text], images=image_inputs, videos=video_inputs, padding=True,
                               return_tensors='pt').to(model.device)
            if inputs.input_ids.shape[-1] > INPUT_TOKEN_LIMIT:
                a.save_json(out / 'state.json', dict(meta, status='parse_failed', error='input budget exceeded',
                                                     input_tokens=int(inputs.input_ids.shape[-1])))
                continue
            start = time.perf_counter()
            torch.cuda.reset_peak_memory_stats()
            print('Extracting', pid, method, 'page', page, flush=True)
            with torch.inference_mode():
                generated = model.generate(**inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS, use_cache=True)
            tail = generated[:, inputs.input_ids.shape[1]:]
            raw = processor.batch_decode(tail, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
            (out / 'raw_response.txt').write_text(raw, encoding='utf-8')
            meta.update(seconds=round(time.perf_counter() - start, 3), input_tokens=int(inputs.input_ids.shape[-1]),
                        output_tokens=int(tail.shape[-1]), generation_limit_reached=int(tail.shape[-1]) >= MAX_NEW_TOKENS,
                        peak_gpu_GiB=round(torch.cuda.max_memory_allocated() / 2**30, 3),
                        finished_at=a.utcnow(), image_source_ids=[s['source_id'] for s in images])
            finish(probe, raw, pack, out, meta)
            del inputs, generated, tail
            torch.cuda.empty_cache()
    finally:
        del model, processor
        torch.cuda.empty_cache()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--split', required=True, choices=['dev', 'test'])
    parser.add_argument('--exp', required=True, help='new experiment name, e.g. condaenv_check or v2')
    parser.add_argument('--probe', default='part_a_grounded_probe')
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--reprocess-from', help='dev only: results/... folder whose raw responses are re-checked')
    args = parser.parse_args()
    run(args.split, args.exp, args.probe, args.only, args.reprocess_from)


if __name__ == '__main__':
    sys.exit(main())
