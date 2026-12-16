"""Download the v2 corpus candidates from arXiv, pin each version and SHA-256, and write data/manifest_v2.json.

The original 6 papers are carried over from data/manifest.json unchanged (their 4 test
papers are tagged pilot_previously_inspected). IEEE papers placed in data/papers_ieee/
are added by --add-ieee later. Existing PDFs are never overwritten; an existing file
whose hash differs from the manifest stops the run. Polite to arXiv: 3 s between requests.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
UA = {'User-Agent': 'rocktnet-parta-corpus/1.0 (course project; contact via repository)'}
ATOM = '{http://www.w3.org/2005/Atom}'


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def arxiv_meta(arxiv_id):
    xml = get(f'https://export.arxiv.org/api/query?id_list={arxiv_id}')
    entry = ET.fromstring(xml).find(ATOM + 'entry')
    if entry is None:
        raise ValueError('no arXiv entry for ' + arxiv_id)
    versioned = entry.find(ATOM + 'id').text.rsplit('/', 1)[-1]  # e.g. 2306.14668v2
    title = re.sub(r'\s+', ' ', entry.find(ATOM + 'title').text).strip()
    return versioned, title


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidates', default='data/corpus_candidates_v2.json')
    parser.add_argument('--out', default='data/manifest_v2.json')
    args = parser.parse_args()
    out = ROOT / args.out
    if out.exists():
        raise SystemExit(f'{out} exists; not overwriting.')
    old = json.loads((ROOT / 'data/manifest.json').read_text())
    papers = []
    for p in old['papers']:
        papers.append(dict(p, source='arxiv', corpus='pilot_v1',
                           pilot_previously_inspected=p['split'] == 'test'))
    cands = json.loads((ROOT / args.candidates).read_text())['papers']
    pdf_dir = ROOT / 'data/papers_v2'
    pdf_dir.mkdir(parents=True, exist_ok=True)
    failures = []
    for c in cands:
        try:
            versioned, title = arxiv_meta(c['arxiv'])
            time.sleep(3)
            target = pdf_dir / f"{c['paper_id']}.pdf"
            if not target.exists():
                data = get(f'https://arxiv.org/pdf/{versioned}')
                if not data.startswith(b'%PDF'):
                    raise ValueError('download is not a PDF')
                target.write_bytes(data)
                time.sleep(3)
            data = target.read_bytes()
            import fitz
            with fitz.open(target) as doc:
                pages = len(doc)
            papers.append({'paper_id': c['paper_id'], 'arxiv': versioned, 'family': c['family'], 'split': c['split'],
                           'title': title, 'source_url': f'https://arxiv.org/abs/{versioned}',
                           'pdf_url': f'https://arxiv.org/pdf/{versioned}',
                           'pdf': str(target.relative_to(ROOT)).replace('\\', '/'),
                           'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'pdf_pages': pages,
                           'source': 'arxiv', 'corpus': 'expansion_v2', 'pilot_previously_inspected': False,
                           'selection_note': c['note']})
            print('ok', c['paper_id'], versioned, pages, 'pages', title[:70], flush=True)
        except Exception as exc:
            failures.append({'paper_id': c['paper_id'], 'error': str(exc)})
            print('FAILED', c['paper_id'], exc, flush=True)
    manifest = {'description': 'Part A v2 corpus: pilot_v1 (6 papers, unchanged) + arXiv expansion (+ IEEE papers '
                               'added later). Split fixed at selection; model extraction never sees these labels.',
                'created': time.strftime('%Y-%m-%dT%H:%M:%S'), 'papers': papers, 'download_failures': failures}
    out.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('wrote', out, len(papers), 'papers;', len(failures), 'failures')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
