"""Local model backend for Stage T: a llama.cpp server (OpenAI-compatible /v1/chat/completions), greedy decoding.

Used when the Explorer GPU partition was unavailable (outage Dec 12-16, 2026). Same messages as parta.qwen.Qwen
(system = instructions, user = [text, image]); same model family (Qwen2.5-VL-7B / -32B Instruct) but GGUF-quantised
weights, so outputs are NOT byte-identical to the bf16 Transformers runs. Every run records the runtime, the GGUF
file and its size in config.json (llama_local.describe()).

  llama-server -m <gguf> --mmproj <mmproj gguf> -c 8192 -ngl 99 --temp 0 --port 8080
"""
from pathlib import Path
import base64
import json
import os
import time
import urllib.request

URL = os.environ.get('LLAMA_URL', 'http://127.0.0.1:8080')


def _image_url(path):
    data = base64.b64encode(Path(path).read_bytes()).decode()
    return f'data:image/png;base64,{data}'


def describe():
    with urllib.request.urlopen(URL + '/props', timeout=30) as r:
        props = json.load(r)
    gguf = os.environ.get('LLAMA_GGUF', '')
    return {'runtime': 'llama.cpp server ' + str(props.get('build_info', '')), 'url': URL,
            'model_path': props.get('model_path'), 'gguf_env': gguf,
            'gguf_bytes': Path(gguf).stat().st_size if gguf and Path(gguf).exists() else None,
            'n_ctx': (props.get('default_generation_settings') or {}).get('n_ctx'),
            'decoding': 'greedy (temperature 0, top_k 1)'}


class LlamaLocal:
    def __init__(self, key):
        self.key = key

    def generate(self, system, content, max_new_tokens):
        user = []
        for c in content:
            if c['type'] == 'text':
                user.append({'type': 'text', 'text': c['text']})
            elif c['type'] == 'image':
                user.append({'type': 'image_url', 'image_url': {'url': _image_url(c['image'])}})
        body = {'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
                'max_tokens': max_new_tokens, 'temperature': 0, 'top_k': 1, 'seed': 0, 'cache_prompt': False}
        req = urllib.request.Request(URL + '/v1/chat/completions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=3600) as r:
                out = json.load(r)
        except Exception as exc:
            return None, {'error': repr(exc), 'backend': 'llamacpp'}
        usage = out.get('usage', {})
        n_out = usage.get('completion_tokens', 0)
        return out['choices'][0]['message']['content'], {
            'seconds': round(time.perf_counter() - start, 3), 'input_tokens': usage.get('prompt_tokens'),
            'output_tokens': n_out, 'generation_limit_reached': n_out >= max_new_tokens, 'backend': 'llamacpp'}
