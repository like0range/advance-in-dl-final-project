"""Table OCR v5 (POST-HOC, written after the frozen v4 held-out run): two fixes from the held-out error analysis.

Why (held-out error analysis of protocol v4, Dec 15; NOT a dev decision, results are reported as post-hoc):
  1. Split header. In amp_jssc2023_3225950, bgr_jssc2024_3294996 and bgr_tcsi2023_segmented the header
     "This work" is printed on two lines; EasyOCR returns "This" and "work" as cells of two consecutive rows, so
     table_ocr_v4.find_this_work (which only joins horizontally adjacent cells) found no own column and the
     comparison table was rejected. v5 also joins a header cell with the x-overlapping cell in the next row.
  2. Narrow crop. In dcdc_jssc2016_zhang the caption "Fig. 18. Performance summary ..." is left-aligned under a
     full-width table image; table_crops_v4 took the caption's column (left half), so the "This work" column
     (right side) was cut off. v5 widens a region to the x-extent of an embedded image that lies inside the
     region's vertical span and overlaps it horizontally by >= 30 % of the image width.
Everything else (caption search, OCR settings, digit repair, column bounds, own-summary rule, Stage T checks) is
table_ocr_v4 / table_crops_v4 unchanged. OCR rows of crops whose rectangle is unchanged are copied from
data/table_ocr_v4b (same engine and settings), only changed crops are re-OCR'd.
Writes data/table_ocr_v5/<paper_id>.json and crops under data/table_ocr_v5/crops/ (never overwrites).

  python -m parta.table_ocr_v5 [--only ID ...]
"""
from pathlib import Path
import argparse
import os
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import prepare_v3, table_ocr_v4 as t4, table_crops_v4 as c4  # noqa: E402

V4B = ROOT / 'data/table_ocr_v4b'
OUT = ROOT / 'data/table_ocr_v5'
VERSION = 'table_ocr_v5.0 (post-hoc)'


def _overlap_x(c, d):
    return min(c['x1'], d['x1']) - max(c['x0'], d['x0'])


def find_this_work_v5(rows):
    hit = _v4_find(rows)
    if hit:
        return hit
    for r in range(len(rows) - 1):
        for i, c in enumerate(rows[r]):
            if t4.THIS_WORK.search(c['text']):
                continue
            for d in rows[r + 1]:
                width = min(c['x1'] - c['x0'], d['x1'] - d['x0'])
                if width > 0 and _overlap_x(c, d) > 0.5 * width and t4.THIS_WORK.search(c['text'] + ' ' + d['text']):
                    # header row = r (its neighbours give the column bounds); data rows start after r + 1
                    return r, min(c['x0'], d['x0']), max(c['x1'], d['x1']), i
    return None


_v4_find = t4.find_this_work
_v4_col = t4.this_work_column


def this_work_column_v5(rows):
    t4.find_this_work = find_this_work_v5
    try:
        col = _v4_col(rows)
    finally:
        t4.find_this_work = _v4_find
    if col and col['rows'] and col['rows'][0]['row'] == col['header_row'] + 1:
        first = col['rows'][0]
        if re.search(r'\b(work|design|paper|chip)\b', first['cell'], re.I) and not t4.NUMBER.search(first['cell']):
            col['rows'] = col['rows'][1:]          # drop the "work" half of the split header
    return col


def analyse_v5(pack, ocr):
    t4.this_work_column = this_work_column_v5
    try:
        return t4.analyse(pack, ocr)
    finally:
        t4.this_work_column = _v4_col


def widen(rect, images):
    x0, y0, x1, y1 = rect
    for im in images:
        ih = im[3] - im[1]
        iw = im[2] - im[0]
        if iw <= 0 or ih <= 0:
            continue
        inside_y = (min(y1, im[3]) - max(y0, im[1])) / ih
        over_x = (min(x1, im[2]) - max(x0, im[0])) / iw
        if inside_y >= 0.8 and over_x >= 0.3 and (im[0] < x0 - 1 or im[2] > x1 + 1):
            x0, x1 = min(x0, im[0] - 4), max(x1, im[2] + 4)
    return (x0, y0, x1, y1)


def prepare(manifest, only=None):
    import fitz
    reader = None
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
        old = a.load_json(V4B / f'{pid}.json')
        old_rows = {t['source_id']: (t.get('crop_pt'), t['ocr_rows']) for t in old['tables']}
        pack = a.load_json(t4.SRC / pid / 'structured.json')
        doc = fitz.open(ROOT / paper['pdf'])
        sources, ocr, changed = [], {}, []
        for pno in range(len(doc)):
            page = doc[pno]
            images = [tuple(r) for img in page.get_images(full=True) for r in page.get_image_rects(img[0])]
            for k, (caption, rect) in enumerate(c4.find_regions(page)):
                sid = f'pdf_p{pno + 1}_t{k}'
                new_rect = widen(rect, images)
                crop_pt = [round(v, 1) for v in new_rect]
                ref = re.match(r'^\s*(TABLE\s+\S+|Fig(?:ure)?\.?\s*\d+)', caption)
                src = {'source_id': sid, 'page': pno + 1, 'kind': 'table', 'text': caption,
                       'ref_label': ref.group(1) if ref else None, 'section': None, 'crop_pt': crop_pt}
                prev = old_rows.get(sid)
                if prev and prev[0] == crop_pt:
                    src['image_path'] = f'data/table_ocr_v4b/crops/{pid}/{sid}.png'
                    ocr[sid] = prev[1]
                else:
                    img = OUT / 'crops' / pid / f'{sid}.png'
                    img.parent.mkdir(parents=True, exist_ok=True)
                    if not img.exists():
                        page.get_pixmap(matrix=fitz.Matrix(c4.ZOOM, c4.ZOOM), clip=fitz.Rect(*new_rect)).save(str(img))
                    src['image_path'] = str(img.relative_to(ROOT)).replace('\\', '/')
                    if reader is None:
                        import easyocr
                        reader = easyocr.Reader(['en'], gpu=False, model_storage_directory=os.environ.get('EASYOCR_WEIGHTS', prepare_v3.WEIGHTS),
                                                download_enabled=False)
                    ocr[sid] = prepare_v3.rows_from_ocr(reader.readtext(str(img), detail=1, paragraph=False))
                    changed.append({'source_id': sid, 'v4b_crop_pt': prev[0] if prev else None, 'v5_crop_pt': crop_pt})
                sources.append(src)
        for s in pack['sources']:
            if c4.docling_candidate(s) and not any(x['page'] == s['page'] and x['text'][:12] == s['text'][:12]
                                                   for x in sources):
                if s['source_id'] in old_rows:
                    ocr[s['source_id']] = old_rows[s['source_id']][1]
                    sources.append(dict(s))
        text_sources = [s for s in pack['sources'] if s['kind'] != 'figure']
        tables = analyse_v5({'sources': text_sources + sources}, ocr)
        for tab, s in zip(tables, [s for s in sources if s['source_id'] in ocr]):
            if 'crop_pt' in s:
                tab['crop_pt'] = s['crop_pt']
            if tab['status'] == 'skipped_in_text_layer':
                tab.update(status='accepted', note='most numbers also in text layer; duplicates dropped by Stage T')
        prev_status = {t['source_id']: t['status'] for t in old['tables']}
        a.save_json(dst, {'paper_id': pid, 'version': VERSION, 'pdf': paper['pdf'], 'pdf_sha256': paper.get('sha256'),
                          'evidence': f'data/prepared_v2/{pid}/structured.json',
                          'evidence_sha256': a.digest(t4.SRC / pid / 'structured.json'),
                          'ocr': {'engine': 'easyocr', 'lang': 'en', 'min_conf': prepare_v3.MIN_CONF, 'zoom': c4.ZOOM},
                          'recropped': changed, 'v4b_status': prev_status,
                          'seconds': round(time.perf_counter() - start, 1), 'prepared_at': a.utcnow(),
                          'tables': tables})
        diff = {t['source_id']: f"{prev_status.get(t['source_id'])}->{t['status']}" for t in tables
                if prev_status.get(t['source_id']) != t['status']}
        print(pid, {k: sum(t['status'] == k for t in tables) for k in ('accepted', 'rejected')}, diff or '',
              f'recropped={len(changed)}', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--manifest', default='data/manifest_v3.json')
    p.add_argument('--only', nargs='*')
    args = p.parse_args()
    prepare(args.manifest, args.only)


if __name__ == '__main__':
    main()
