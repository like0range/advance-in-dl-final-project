"""Load a Qwen2.5-VL checkpoint once and run greedy generation for both pipeline stages.

Message construction, processor pixel limits and decoding match run_pagewise_split.generate,
so 7B numeric-stage outputs are comparable with the earlier dev runs.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a as a  # noqa: E402

MODELS = {
    '7b': {'id': a.MODEL_ID, 'revision': a.MODEL_REVISION},
    # Pinned when the weights are downloaded (slurm/07_download_32b.sbatch writes models_pinned.json).
    '32b': {'id': 'Qwen/Qwen2.5-VL-32B-Instruct', 'revision': None},
}
MIN_PIXELS = 256 * 28 * 28
MAX_PIXELS = 512 * 28 * 28
INPUT_TOKEN_LIMIT = 24576


def model_spec(key):
    spec = dict(MODELS[key])
    pinned = a.ROOT / 'parta/models_pinned.json'
    if spec['revision'] is None and pinned.exists():
        spec['revision'] = a.load_json(pinned).get(key)
    if spec['revision'] is None:
        raise RuntimeError(f'No pinned revision for model {key}; download it first.')
    return spec


class Qwen:
    def __init__(self, key):
        a.configure_cache()
        import torch
        from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration, set_seed
        if not torch.cuda.is_available():
            raise RuntimeError('Generation needs a GPU job.')
        set_seed(42)
        self.torch = torch
        self.spec = model_spec(key)
        self.key = key
        start = time.perf_counter()
        self.processor = AutoProcessor.from_pretrained(self.spec['id'], revision=self.spec['revision'], use_fast=False,
                                                       min_pixels=MIN_PIXELS, max_pixels=MAX_PIXELS)
        self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            self.spec['id'], revision=self.spec['revision'], torch_dtype=torch.bfloat16,
            device_map='auto', attn_implementation='sdpa').eval()
        self.load_seconds = round(time.perf_counter() - start, 1)
        print('Loaded', self.spec['id'], 'in', self.load_seconds, 's', flush=True)

    def generate(self, system, content, max_new_tokens):
        """content: list of {'type': 'text'|'image', ...}. Returns (raw_text, metadata)."""
        from qwen_vl_utils import process_vision_info
        torch = self.torch
        messages = [{'role': 'system', 'content': system}, {'role': 'user', 'content': content}]
        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = self.processor(text=[text], images=image_inputs, videos=video_inputs, padding=True,
                                return_tensors='pt').to(self.model.device)
        n_in = int(inputs.input_ids.shape[-1])
        if n_in > INPUT_TOKEN_LIMIT:
            return None, {'input_tokens': n_in, 'error': 'input budget exceeded'}
        torch.cuda.reset_peak_memory_stats()
        start = time.perf_counter()
        with torch.inference_mode():
            generated = self.model.generate(**inputs, do_sample=False, max_new_tokens=max_new_tokens, use_cache=True)
        tail = generated[:, inputs.input_ids.shape[1]:]
        raw = self.processor.batch_decode(tail, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        meta = {'seconds': round(time.perf_counter() - start, 3), 'input_tokens': n_in,
                'output_tokens': int(tail.shape[-1]), 'generation_limit_reached': int(tail.shape[-1]) >= max_new_tokens,
                'peak_gpu_GiB': round(torch.cuda.max_memory_allocated() / 2**30, 3)}
        del inputs, generated, tail
        torch.cuda.empty_cache()
        return raw, meta
