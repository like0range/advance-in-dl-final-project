"""Run the unmodified original RoCktNet metadata extractor (pinned commit, vendor/) on the v2 corpus.

  python -m parta.run_original_v2 [--manifest data/manifest_v2.json] [--only ID ...]

Writes results/original_rocktnet_v2/<paper_id>/{analysis.json, run.log, provenance.json}; papers that
already have a provenance.json are skipped (resumable, never overwritten). Rule-based, CPU only.
The original 6-paper outputs in results/original_rocktnet/ are left untouched.
"""
from pathlib import Path
import argparse
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

OUT = ROOT / 'results/original_rocktnet_v2'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', default='data/manifest_v2.json')
    p.add_argument('--only', nargs='*')
    args = p.parse_args()
    bundled = ROOT / 'vendor/MetaDataExtraction'
    source = bundled if (bundled / 'cli.py').exists() else ROOT / 'vendor/RoCktNet/code/MetaDataExtraction'
    for paper in a.load_json(ROOT / args.manifest)['papers']:
        pid = paper['paper_id']
        if args.only and pid not in args.only:
            continue
        out = OUT / pid
        if (out / 'provenance.json').exists():
            print(pid, 'exists, skipped')
            continue
        start = time.perf_counter()
        r = subprocess.run([sys.executable, 'cli.py', 'analyze', str(ROOT / paper['pdf']), '--out', str(out)],
                           cwd=source, capture_output=True, text=True)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'run.log').write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
        row = {'paper_id': pid, 'split': paper['split'], 'status': 'ok' if r.returncode == 0 else 'failed',
               'seconds': round(time.perf_counter() - start, 3), 'upstream_commit': a.UPSTREAM_COMMIT,
               'pdf_sha256': paper['sha256']}
        if r.returncode == 0:
            ctx = a.load_json(out / 'analysis.json')['paper_circuit_context']
            row.update(circuit_type=ctx['circuit_type'], key_spec_count=len(ctx['key_specs']))
        a.save_json(out / 'provenance.json', row)
        print(pid, row['status'], row.get('key_spec_count'), flush=True)


if __name__ == '__main__':
    main()
