"""Record the pagewise probe version chosen for the held-out run (run once, by the reviewer).

Requires the main protocol to be frozen first (part_a.freeze_protocol), so the
gold references are already reviewed. Refuses to overwrite an existing freeze.
"""
from pathlib import Path
import argparse
import importlib

import part_a as a
import run_pagewise_split as runner
from run_parta_pages import _hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewer', required=True)
    parser.add_argument('--probe', required=True, help='probe module, e.g. part_a_grounded_probe_v2')
    parser.add_argument('--exp', required=True, help='experiment name the held-out run will use')
    args = parser.parse_args()
    if not args.reviewer.strip():
        raise ValueError('Reviewer name required.')
    protocol = a.check_frozen()
    if runner.PAGEWISE_FREEZE.exists():
        raise RuntimeError(f'{runner.PAGEWISE_FREEZE} already exists; preserve it and use a new experiment folder.')
    probe = importlib.import_module(args.probe)
    record = {'reviewer': args.reviewer, 'frozen_at': a.utcnow(), 'experiment': args.exp,
              'probe_module': args.probe, 'probe_source_sha256': a.digest(Path(probe.__file__)),
              'instructions_sha256': _hash(probe.INSTRUCTIONS),
              'runner_source_sha256': a.digest(Path(runner.__file__)),
              'gold_sha256': protocol['gold_sha256'], 'main_protocol_frozen_at': protocol['frozen_at'],
              'settings': {'max_images': runner.MAX_IMAGES, 'max_new_tokens': runner.MAX_NEW_TOKENS,
                           'input_token_limit': runner.INPUT_TOKEN_LIMIT, 'max_pixels': runner.MAX_PIXELS,
                           'seed': 42, 'do_sample': False, 'model_id': a.MODEL_ID,
                           'model_revision': a.MODEL_REVISION}}
    a.save_json(runner.PAGEWISE_FREEZE, record)
    print('Pagewise protocol frozen:', record['probe_module'], 'experiment', record['experiment'])


if __name__ == '__main__':
    main()
