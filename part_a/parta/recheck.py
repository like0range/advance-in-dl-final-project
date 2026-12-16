"""Re-run the deterministic checks (Stage N checks, Stage D checks, Stage C) on the SAVED model responses of an
existing run with another Stage N probe. No model is loaded: Runner.q raises if anything would need inference.

  python -m parta.recheck --src results/v2_dev_e5_7b --exp e5d --n-probe v3d

Valid only for probes whose prompt and evidence are identical to the source run (v3d = v3c prompt, so a v3c run's
responses are exactly what v3d would get; decoding is greedy). Copies only raw_response.txt files (and state.json
of steps that never produced a response) into results/v2_<split>_<exp>_<model>/, writes REUSED_FROM.json, then
calls parta.run.run with the source run's settings and the new probe. The source run is read only; the
destination must not exist.
"""
from pathlib import Path
import argparse
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import run, probe_numeric_v3d, probe_numeric_v3e  # noqa: E402

EXTRA_PROBES = {'v3d': (probe_numeric_v3d, ['parta/probe_numeric_v3c.py', 'parta/probe_numeric_v3d.py',
                                            'parta/recheck.py']),
                'v3e': (probe_numeric_v3e, ['parta/probe_numeric_v3c.py', 'parta/probe_numeric_v3d.py',
                                            'parta/probe_numeric_v3e.py', 'parta/recheck.py'])}
SAME_PROMPT = {'v3d': {'v3b', 'v3c'}, 'v3e': {'v3b', 'v3c'}}  # all use the v1 prompt


def _no_model(self):
    raise RuntimeError('recheck must not run inference: a saved response is missing')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--src', required=True)
    p.add_argument('--exp', required=True)
    p.add_argument('--n-probe', required=True, choices=sorted(EXTRA_PROBES))
    args = p.parse_args()
    src = ROOT / args.src
    cfgs = sorted(src.glob('*/config.json'))
    if not cfgs:
        raise SystemExit(f'no run found in {src}')
    cfg = a.load_json(cfgs[0])
    old_probe = cfg.get('stage_n_probe', 'v3b')
    if old_probe not in SAME_PROMPT[args.n_probe]:
        raise SystemExit(f'{args.n_probe} does not share the prompt of {old_probe}; responses cannot be reused')
    model_key = src.name.rsplit('_', 1)[1]
    dst = ROOT / 'results' / f"v2_{cfg['split']}_{args.exp}_{model_key}"
    if dst.exists():
        raise FileExistsError(f'{dst} exists')
    copied = 0
    for path in sorted(src.rglob('*')):
        if path.is_dir() or path.name not in ('raw_response.txt', 'state.json'):
            continue
        if path.name == 'state.json' and (path.parent / 'raw_response.txt').exists():
            continue  # a step with a response is re-checked from that response
        if path.name == 'state.json' and path.parent.name not in ('descriptive',) and 'pages' not in path.parts:
            continue
        target = dst / path.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += path.name == 'raw_response.txt'
    a.save_json(dst / 'REUSED_FROM.json', {'source_run': args.src, 'raw_responses_copied': copied,
                                           'source_stage_n_probe': old_probe, 'new_stage_n_probe': args.n_probe,
                                           'created_at': a.utcnow(),
                                           'note': 'model responses reused; only deterministic checks re-run'})
    module, files = EXTRA_PROBES[args.n_probe]
    run.N_PROBES[args.n_probe] = module
    run.N_PROBE_FILES[args.n_probe] = files
    run.Runner.q = property(_no_model)
    papers = sorted({c.parent.name for c in cfgs})
    run.run(cfg['manifest'], cfg['split'], args.exp, model_key, cfg['methods'], only=papers,
            d_probe=cfg.get('stage_d_probe', 'v1'), stage_c=cfg.get('stage_c', 'v1'),
            evidence=cfg.get('evidence', 'v2'), n_probe=args.n_probe)


if __name__ == '__main__':
    main()
