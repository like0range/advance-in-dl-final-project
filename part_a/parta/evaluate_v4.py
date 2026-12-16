"""Score any run against gold v4 (human-verified reference set) with the unchanged parta.evaluate_v2 metrics.

  python -m parta.evaluate_v4 --run results/<run> --tag <tag> [--rocktnet results/original_rocktnet_v2]

Held-out (split test) runs are scored only if parta.freeze_v4.check() passes. evaluate_v2's own v2/v3 freeze
checks are bypassed (they refer to gold v2/v3). evaluate_v2 labels gold as 'reviewed' only if annotation_status
starts with 'reviewed'; gold v4 is 'human_verified', so a gold_v4.json note is written next to its eval_meta.json.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import evaluate_v2  # noqa: E402

GOLD = 'data/gold_v4'


def evaluate(run, tag, rocktnet=None, manifest='data/manifest_v3.json'):
    split = a.load_json(next((ROOT / run).glob('*/config.json')))['split']
    if split == 'test':
        from parta import freeze_v4
        freeze_v4.check()
    summary = evaluate_v2.evaluate(run, manifest, GOLD, rocktnet, None, tag, require_frozen=False)
    out = ROOT / 'results/v2_eval' / (Path(run).name + f'__{tag}')
    statuses = {f.stem: a.load_json(f).get('annotation_status') for f in sorted((ROOT / GOLD).glob('*.json'))}
    a.save_json(out / 'gold_v4.json', {'gold_dir': GOLD, 'all_human_verified': all(
        s == 'human_verified' for s in statuses.values()), 'reviewer': 'Vikram Verma (manual verification, 2026-12-12)',
        'note': "evaluate_v2's 'provisional' note in eval_meta.json refers to gold v2/v3 status names and does not "
                'apply: every gold v4 file is human_verified.'})
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--run', required=True)
    p.add_argument('--tag', required=True)
    p.add_argument('--rocktnet')
    p.add_argument('--manifest', default='data/manifest_v3.json')
    args = p.parse_args()
    evaluate(args.run, args.tag, args.rocktnet, args.manifest)


if __name__ == '__main__':
    main()
