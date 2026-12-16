"""Download the open-access (arXiv) PDFs of the Part A corpus and check every PDF against the manifest.

The manifest pins each paper's file path, size and SHA-256. arXiv papers are downloaded from their pinned version
URL; IEEE papers cannot be redistributed, so this script lists their DOI and the path where the PDF must be placed.
Existing files are never overwritten; a file whose hash differs from the manifest is reported as a mismatch.

  python -m parta.get_papers                        # all arXiv papers, then a status table
  python -m parta.get_papers --only ota_2508_05499  # selected papers
  python -m parta.get_papers --check                # no downloads, status only
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
UA = {'User-Agent': 'rocktnet-parta-corpus/1.0 (course project)'}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def status(paper):
    pdf = ROOT / paper['pdf']
    if not pdf.exists():
        return 'missing'
    return 'ok' if sha256(pdf) == paper['sha256'] else 'hash mismatch'


def download(paper):
    pdf = ROOT / paper['pdf']
    pdf.parent.mkdir(parents=True, exist_ok=True)
    tmp = pdf.with_suffix('.part')
    with urllib.request.urlopen(urllib.request.Request(paper['pdf_url'], headers=UA), timeout=120) as r:
        tmp.write_bytes(r.read())
    if sha256(tmp) != paper['sha256']:
        tmp.unlink()
        raise ValueError(f"{paper['paper_id']}: downloaded file does not match the manifest SHA-256")
    tmp.rename(pdf)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--manifest', default='data/manifest_v3.json')
    p.add_argument('--only', nargs='*', help='paper ids')
    p.add_argument('--check', action='store_true', help='report status only, download nothing')
    args = p.parse_args()
    papers = json.loads((ROOT / args.manifest).read_text(encoding='utf-8'))['papers']
    if args.only:
        papers = [x for x in papers if x['paper_id'] in set(args.only)]
    for paper in papers:
        if not args.check and paper.get('pdf_url') and status(paper) == 'missing':
            print('downloading', paper['paper_id'], flush=True)
            download(paper)
            time.sleep(3)  # polite to arXiv
    counts = {}
    for paper in papers:
        st = status(paper)
        counts[st] = counts.get(st, 0) + 1
        if st != 'ok':
            where = paper.get('pdf_url') or (('DOI ' + paper['doi_or_url']) if paper.get('doi_or_url')
                                             else f"{paper.get('venue', 'IEEE')} {paper.get('year', '')}: {paper.get('title', '')}")
            print(f"{st:14s} {paper['paper_id']:32s} -> {paper['pdf']}  ({where})")
    print('summary:', ', '.join(f'{k}: {v}' for k, v in sorted(counts.items())), f'(of {len(papers)})')


if __name__ == '__main__':
    main()
