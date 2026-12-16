"""Table OCR v4.3: crop comparison / summary tables straight from the PDF page, then reuse table_ocr_v4.analyse.

Why (dev papers only, Dec 12): table_ocr_v4.2 used Docling picture crops. On the 11 dev papers it
  * missed real tables: Docling attached the "TABLE I ... COMPARISON" caption to the neighbouring plot, and in
    ldo_jssc2023_3279843 the table is vector-drawn (no image, and not in the PDF text layer), so no crop existed;
  * accepted plots: "Comparison graph of ...", noise-budget charts with "our LNA" in the legend.
v4.3 therefore:
  1. finds table captions in the PDF text layer (PyMuPDF): "TABLE <roman|digit>" (IEEE: caption ABOVE the
     table) and "Fig. N ... performance summary / comparison with ..." (caption BELOW, e.g. Zhang Fig. 18);
  2. crops the region between the caption and the nearest body-text block (a block with > 80 characters, a
     "Fig."/"TABLE" caption or a section heading) in the caption's column (full width if the caption is centred);
  3. renders it at 3x (216 dpi) and OCRs it with EasyOCR (same settings as v4.2);
  4. keeps Docling picture crops only when their caption is table-like AND not a plot / schematic.
Column choice and digit repair are unchanged (table_ocr_v4.analyse). The text-layer skip is NOT applied: on dev it
dropped the LDO comparison table because incidental numbers (1.2, 0.1) occur in the body text; Stage T's
duplicate check (same SI value and unit as an existing fact) removes real overlaps instead.
Writes data/table_ocr_v4b/<paper_id>.json and crops under data/table_ocr_v4b/crops/ (never overwrites).
"""
from pathlib import Path
import argparse
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import prepare_v3, table_ocr_v4 as t4  # noqa: E402

OUT = ROOT / 'data/table_ocr_v4b'
VERSION = 'table_ocr_v4.3'
ZOOM = 3.0
TABLE_TOP = re.compile(r'^\s*TABLE\s+([IVXLC]+|\d+)\b')                       # IEEE table caption (above table)
FIG_TABLE = re.compile(r'^\s*Fig(?:ure)?\.?\s*\d+[.:]?\s.*?(performance\s+summary|summary\s+of|comparison\s+'
                       r'(with|to|of\s+(the\s+)?(state|prior|recent|published))|specifications?\b)', re.I | re.S)
PLOT = re.compile(r'\b(graph|plot|curve|schematic|waveform|diagram|layout|micrograph|photo|response|spectrum|'
                  r'histogram|simulat\w*\s+result)', re.I)
HEADING = re.compile(r'^\s*([IVX]+\.|[A-H]\.)\s+[A-Z]')


def _blocks(page):
    out = []
    for b in page.get_text('blocks'):
        x0, y0, x1, y1, text = b[:5]
        if b[6] == 0 and text.strip():
            out.append({'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 'text': ' '.join(text.split())})
    return sorted(out, key=lambda b: (b['y0'], b['x0']))


def _is_body(b):
    return len(b['text']) > 80 or b['text'].startswith(('Fig.', 'FIG.', 'TABLE')) or bool(HEADING.match(b['text']))


def _xrange(cap, width):
    cx = (cap['x0'] + cap['x1']) / 2
    if abs(cx - width / 2) < 0.08 * width and (cap['x1'] - cap['x0']) < 0.45 * width and cap['x0'] > 0.3 * width:
        return 0.04 * width, 0.96 * width                       # short centred caption: full-width table
    if abs(cx - width / 2) < 0.08 * width:
        return 0.04 * width, 0.96 * width
    return (0.03 * width, 0.5 * width) if cx < width / 2 else (0.5 * width, 0.97 * width)


def _overlap(b, x0, x1):
    return min(b['x1'], x1) - max(b['x0'], x0) > 0.3 * (b['x1'] - b['x0'])


def find_regions(page):
    """Pure geometry (tested with fake blocks): [(caption_text, (x0, y0, x1, y1))] for table captions on a page."""
    blocks = _blocks(page) if not isinstance(page, list) else page
    width = max((b['x1'] for b in blocks), default=612) * 1.04 if isinstance(page, list) else page.rect.width
    height = max((b['y1'] for b in blocks), default=792) * 1.04 if isinstance(page, list) else page.rect.height
    regions = []
    for i, b in enumerate(blocks):
        if TABLE_TOP.match(b['text']):
            cap = dict(b)
            nxt = blocks[i + 1] if i + 1 < len(blocks) else None   # IEEE splits "TABLE I" / "TITLE IN CAPS"
            if nxt and nxt['y0'] - b['y1'] < 12 and nxt['text'].upper() == nxt['text'] and len(nxt['text']) < 160:
                cap = {'x0': min(b['x0'], nxt['x0']), 'x1': max(b['x1'], nxt['x1']), 'y0': b['y0'],
                       'y1': nxt['y1'], 'text': b['text'] + ' ' + nxt['text']}
            x0, x1 = _xrange(cap, width)
            below = [o for o in blocks if o['y0'] > cap['y1'] + 2 and _overlap(o, x0, x1) and _is_body(o)]
            y1 = min((o['y0'] for o in below), default=height - 0.05 * height) - 2
            if y1 - cap['y1'] > 40:
                regions.append((cap['text'], (x0, cap['y1'] + 1, x1, y1)))
        elif FIG_TABLE.match(b['text']) and not PLOT.search(b['text']):
            x0, x1 = _xrange(b, width)
            above = [o for o in blocks if o['y1'] < b['y0'] - 2 and _overlap(o, x0, x1) and _is_body(o)]
            y0 = max((o['y1'] for o in above), default=0.05 * height) + 2
            if b['y0'] - y0 > 40:
                regions.append((b['text'], (x0, y0, x1, b['y0'] - 1)))
    return regions


def docling_candidate(source):
    if not source.get('image_path') or source['kind'] not in ('table', 'figure'):
        return False
    cap = (source.get('text') or '').split('\n')[0]
    return bool(FIG_TABLE.match(cap)) and not PLOT.search(cap)


def prepare(manifest, only=None, gpu=False):
    import easyocr
    import fitz
    reader = easyocr.Reader(['en'], gpu=gpu, model_storage_directory=prepare_v3.WEIGHTS, download_enabled=False)
    (OUT / 'crops').mkdir(parents=True, exist_ok=True)
    for paper in a.load_json(ROOT / manifest)['papers']:
        pid = paper['paper_id']
        if only and pid not in only:
            continue
        dst = OUT / f'{pid}.json'
        if dst.exists():
            print('Exists, kept:', dst, flush=True)
            continue
        start = time.perf_counter()
        pack = a.load_json(t4.SRC / pid / 'structured.json')
        doc = fitz.open(ROOT / paper['pdf'])
        sources, ocr = [], {}
        for pno in range(len(doc)):
            page = doc[pno]
            for k, (caption, rect) in enumerate(find_regions(page)):
                sid = f'pdf_p{pno + 1}_t{k}'
                img = OUT / 'crops' / pid / f'{sid}.png'
                img.parent.mkdir(parents=True, exist_ok=True)
                if not img.exists():
                    page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), clip=fitz.Rect(*rect)).save(str(img))
                ref = re.match(r'^\s*(TABLE\s+\S+|Fig(?:ure)?\.?\s*\d+)', caption)
                sources.append({'source_id': sid, 'page': pno + 1, 'kind': 'table', 'text': caption,
                                'image_path': str(img.relative_to(ROOT)).replace('\\', '/'),
                                'ref_label': ref.group(1) if ref else None, 'section': None,
                                'crop_pt': [round(v, 1) for v in rect]})
        for s in pack['sources']:
            if docling_candidate(s) and not any(x['page'] == s['page'] and x['text'][:12] == s['text'][:12]
                                                for x in sources):
                sources.append(dict(s))
        for s in sources:
            try:
                ocr[s['source_id']] = prepare_v3.rows_from_ocr(reader.readtext(str(ROOT / s['image_path']),
                                                                                detail=1, paragraph=False))
            except Exception as exc:
                print('OCR failed, skipped:', s['source_id'], repr(exc), flush=True)
        text_sources = [s for s in pack['sources'] if s['kind'] != 'figure']
        tables = t4.analyse({'sources': text_sources + sources}, ocr)
        for tab, s in zip(tables, [s for s in sources if s['source_id'] in ocr]):
            if 'crop_pt' in s:
                tab['crop_pt'] = s['crop_pt']
            if tab['status'] == 'skipped_in_text_layer':   # v4.3: Stage T's SI dedup handles overlap instead
                tab.update(status='accepted', note='most numbers also in text layer; duplicates dropped by Stage T')
        a.save_json(dst, {'paper_id': pid, 'version': VERSION, 'pdf': paper['pdf'], 'pdf_sha256': paper.get('sha256'),
                          'evidence': f'data/prepared_v2/{pid}/structured.json',
                          'evidence_sha256': a.digest(t4.SRC / pid / 'structured.json'),
                          'ocr': {'engine': 'easyocr', 'lang': 'en', 'min_conf': prepare_v3.MIN_CONF, 'zoom': ZOOM},
                          'seconds': round(time.perf_counter() - start, 1), 'prepared_at': a.utcnow(),
                          'tables': tables})
        print(pid, {k: sum(t['status'] == k for t in tables) for k in ('accepted', 'skipped_in_text_layer', 'rejected')},
              flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--manifest', default='data/manifest_v3.json')
    p.add_argument('--only', nargs='*')
    p.add_argument('--gpu', action='store_true')
    args = p.parse_args()
    prepare(args.manifest, args.only, args.gpu)


if __name__ == '__main__':
    main()
