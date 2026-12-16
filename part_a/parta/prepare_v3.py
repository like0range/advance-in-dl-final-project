"""Evidence preparation v3 = v2 + OCR text for table images (the course brief asks for text, tables AND figures).

Why: in IEEE JSSC / TCAS-I PDFs the comparison and performance tables (the "This work" column holds most headline
numbers) are embedded images. Docling then returns a caption with empty cells, or classifies the table as a
picture, so no table number can be quoted and the grounding check rejects every value read from it.

What: for every structured-v2 source that is a table (Docling TableItem) or a picture whose caption starts with
"TABLE", the saved crop is read with EasyOCR (English, CPU, weights in the project cache). OCR boxes are grouped
into rows by vertical position and each row is written as one line, cells separated by " | ". The rows become a
NEW source (kind 'table_ocr', source_id <original>_ocr) on the same page, with the caption, section and table
label of the original and image_path = the crop, so Stage N sees the table image and can quote a row; the
original source is unchanged. Tables whose Docling text already has cells are OCR'd too (cheap, harmless).
The plain-text control is copied unchanged from v2 (it stays the PyMuPDF baseline).

OCR decimal commas followed by 1-2 digits are read as decimal points (fix_decimal_comma).
Writes data/prepared_v3b/<paper_id>/{plain,structured}.json; reads data/prepared_v2 only; never overwrites.
"""
from pathlib import Path
import argparse
import re
import shutil
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

# data/prepared_v3 = first run, before the decimal-comma fix (kept, unused); data/prepared_v3b = current code.
SRC, OUT = ROOT / 'data/prepared_v2', ROOT / 'data/prepared_v3b'
WEIGHTS = '/projects/eecs/ack_ml/rocktnet_cache_vikram/easyocr'
MIN_CONF = 0.2
TABLE_CAPTION = re.compile(r'^\s*table\s+([ivxlc]+|\d+)\b', re.I)


def crop_path(pid, source):
    if source.get('image_path'):
        return ROOT / source['image_path']
    p = SRC / pid / 'docling' / (source['source_id'] + '.png')
    return p if p.exists() else None


DECIMAL_COMMA = re.compile(r'(?<=\d),(?=\d{1,2}(?!\d))|(?:(?<=^0)|(?<=[^\d.]0)),(?=\d)')


def fix_decimal_comma(text):
    """OCR often reads a decimal point as a comma ('70,3', '0,5', '0,096'). A comma followed by 1-2 digits, or
    right after a lone leading 0, is a decimal point; a thousands separator is followed by exactly 3 digits and
    never follows a lone 0, so '1,000' is left alone."""
    return DECIMAL_COMMA.sub('.', text)


def rows_from_ocr(results):
    """Group EasyOCR (box, text, conf) results into reading-order rows of cells [{x0, x1, text}]."""
    items = []
    for box, text, conf in results:
        if float(conf) < MIN_CONF or not str(text).strip():
            continue
        ys = [float(pt[1]) for pt in box]  # EasyOCR returns numpy ints, which JSON cannot serialise
        xs = [float(pt[0]) for pt in box]
        items.append({"y": sum(ys) / 4, "h": max(ys) - min(ys), "x": min(xs), "x1": max(xs),
                      "text": fix_decimal_comma(str(text).strip())})
    if not items:
        return []
    tol = 0.6 * statistics.median(i['h'] for i in items)
    rows, current = [], []
    for item in sorted(items, key=lambda i: i['y']):
        if current and item['y'] - statistics.mean(c['y'] for c in current) > tol:
            rows.append(current)
            current = []
        current.append(item)
    rows.append(current)
    return [[{"x0": round(c["x"], 1), "x1": round(c["x1"], 1), "text": c["text"]} for c in sorted(r, key=lambda c: c["x"])]
            for r in rows]


def row_text(cells):
    return " | ".join(c["text"] for c in cells)


def is_table(source):
    return source['kind'] == 'table' or (source['kind'] == 'figure' and TABLE_CAPTION.match(source.get('text') or ''))


def prepare(manifest, only=None, gpu=False):
    import easyocr
    reader = easyocr.Reader(['en'], gpu=gpu, model_storage_directory=WEIGHTS, download_enabled=False)
    rows_out = []
    for paper in a.load_json(ROOT / manifest)['papers']:
        pid = paper['paper_id']
        if only and pid not in only:
            continue
        dst = OUT / pid
        if (dst / 'structured.json').exists():
            print('Exists, kept:', dst, flush=True)
            continue
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / pid / 'plain.json', dst / 'plain.json')
        pack = a.load_json(SRC / pid / 'structured.json')
        start, added = time.perf_counter(), []
        for s in list(pack['sources']):
            if not is_table(s):
                continue
            img = crop_path(pid, s)
            if img is None:
                continue
            try:
                cells = rows_from_ocr(reader.readtext(str(img), detail=1, paragraph=False))
            except Exception as exc:  # one unreadable crop must not stop the whole corpus
                print('OCR failed, skipped:', img, repr(exc), flush=True)
                continue
            lines = [row_text(r) for r in cells]
            if not lines:
                continue
            caption = (s.get('text') or '').split('\n')[0].strip()
            added.append({'source_id': s['source_id'] + '_ocr', 'page': s['page'], 'kind': 'table_ocr',
                          'label': 'table_ocr', 'section': s.get('section'),
                          'ref_label': s.get('ref_label') or a_ref(caption), 'provenance': s.get('provenance'),
                          'image_path': str(img.relative_to(ROOT)),
                          'text': (caption + '\n' if caption else '') + '\n'.join(lines),
                          'ocr_rows': cells,
                          'ocr': {'engine': 'easyocr', 'lang': 'en', 'min_conf': MIN_CONF, 'rows': len(lines),
                                  'of_source': s['source_id'], 'crop': str(img.relative_to(ROOT))}})
        pack['sources'] += added
        pack.update(prep_version='v3', table_ocr_sources=len(added), table_ocr_seconds=round(time.perf_counter() - start, 2),
                    derived_from='data/prepared_v2/' + pid + '/structured.json', prepared_at_v3=a.utcnow())
        a.save_json(dst / 'structured.json', pack)
        rows_out.append({'paper_id': pid, 'table_ocr_sources': len(added),
                         'rows': sum(x['ocr']['rows'] for x in added)})
        print(rows_out[-1], flush=True)
    return rows_out


def a_ref(caption):
    m = TABLE_CAPTION.match(caption or '')
    return f'Table {m.group(1).upper()}' if m else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--manifest', default='data/manifest_v3.json')
    p.add_argument('--only', nargs='*')
    p.add_argument('--gpu', action='store_true')
    args = p.parse_args()
    prepare(args.manifest, args.only, args.gpu)


if __name__ == '__main__':
    main()
