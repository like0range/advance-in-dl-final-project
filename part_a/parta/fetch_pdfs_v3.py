"""Get the PDFs of data/manifest_v3.json for a fresh checkout, and verify every PDF by SHA-256.

arXiv papers are downloaded from their pinned `pdf_url` (3 s between requests). IEEE papers cannot be downloaded:
obtain them through a library subscription (DOI in `doi_or_url`) and put them at the manifest's `pdf` path.
Existing files are never overwritten; a file whose hash differs from the manifest is reported, not replaced.

    python -m parta.fetch_pdfs_v3 --check     # only verify what is present (no network)
    python -m parta.fetch_pdfs_v3             # download missing arXiv PDFs, then verify
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = {'User-Agent': 'rocktnet-parta-corpus/1.0 (course project)'}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', default='data/manifest_v3.json')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    papers = json.loads((ROOT / args.manifest).read_text(encoding='utf-8'))['papers']
    ok, bad, missing = [], [], []
    for p in papers:
        path = ROOT / p['pdf']
        if not path.exists() and not args.check and p.get('source') == 'arxiv' and p.get('pdf_url'):
            path.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(urllib.request.Request(p['pdf_url'], headers=UA), timeout=120) as r:
                data = r.read()
            tmp = path.with_suffix('.part')
            tmp.write_bytes(data)
            tmp.rename(path)
            time.sleep(3)
        if not path.exists():
            missing.append((p['paper_id'], p.get('source'), p.get('doi_or_url') or p.get('pdf_url')))
        elif sha(path) != p['sha256']:
            bad.append(p['paper_id'])
        else:
            ok.append(p['paper_id'])
    print(f'verified {len(ok)}/{len(papers)}; hash mismatch {len(bad)}; missing {len(missing)}')
    for b in bad:
        print('HASH MISMATCH', b)
    for m in missing:
        print('MISSING', *m)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
