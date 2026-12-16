"""Table OCR v4: find the "This work" column of image-only tables (CPU, no model).

Why: in the held-out error analysis of protocol v3 (Zhang JSSC 2016: 4 of 6 missed values) and in the dev audit,
headline numbers sit in comparison / summary tables that are embedded IMAGES, so no text quote exists and the
grounding check must reject them. The first attempt (evidence v3b, Dec 4) pasted OCR rows into every page's
evidence; it was neutral-to-negative on dev, mostly because the changed page context perturbed the model's other
answers. v4 is ADDITIVE: the frozen Stage N / D outputs are reused unchanged and only new, separately checked
table facts can be added (parta.stage_t).

What, per paper (structured v2 evidence pack, read only):
  * candidate crops: Docling tables, and pictures whose caption looks like a table (TABLE ..., "comparison",
    "performance summary", "summary of", "specifications").
  * EasyOCR rows/cells (parta.prepare_v3.rows_from_ocr, incl. the decimal-comma fix) + OCR digit repair
    (repair_digits: 17.SmW -> 17.5mW, 18Onm -> 180nm, O.1V -> 0.1V; every repair logged).
  * column choice:  'this_work'  = a header cell "This work / This design / This paper / Proposed / Ours";
                    'own_summary' = no such header, caption says it summarises THIS design and not a comparison,
                                    rows have <= 3 cells -> the rightmost cell is the value;
                    otherwise rejected (whose numbers they are cannot be told).
  * skipped when most numbers of the chosen column are already in the page's text layer (Stage N can read them).
Writes data/table_ocr_v4/<paper_id>.json (never overwrites an existing file).
"""
from pathlib import Path
import argparse
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402
from parta import prepare_v3  # noqa: E402  (rows_from_ocr, fix_decimal_comma, WEIGHTS, MIN_CONF)

SRC, OUT = ROOT / 'data/prepared_v2', ROOT / 'data/table_ocr_v4'
VERSION = 'table_ocr_v4.2'
TABLE_CAPTION = re.compile(r'^\s*table\s+([ivxlc]+|\d+)\b|compar|performance\s+summary|summary\s+of|'
                           r'specification|state[- ]of[- ]the[- ]art', re.I)
THIS_WORK = re.compile(r'\b(this\s*work|this\s*design|this\s*paper|this\s*chip|proposed|ours)\b', re.I)
COMPARISON = re.compile(r'compar|prior|state[- ]of[- ]the[- ]art|other|previous|published', re.I)
OWN_SUMMARY = re.compile(r'summary|specification|measured\s+(results|performance)|key\s+(results|parameters)', re.I)
NUMBER = re.compile(r'(?<![\w.])-?\d+(?:\.\d+)?')
SKIP_IF_IN_TEXT = 0.6

_REPAIRS = [
    (re.compile(r'(?<=\d)[OSI](?=[\d.,])'), None),            # 1O5 -> 105, 1S.2 -> 15.2
    (re.compile(r'(?<=\d[.,])[OSI]'), None),                    # 17.S -> 17.5, 4,S -> 4,5
    (re.compile(r'(?<=\d)O(?!hm)'), None),                      # 18Onm -> 180nm (not 10Ohm)
    (re.compile(r'(?<![A-Za-z\d])O(?=[.,]\d)'), None),          # O.1V -> 0.1V
    (re.compile(r'(?<![A-Za-z\d])[lI](?=\d)|(?<=\d)[lI](?=\d)'), None),  # l0 -> 10, 1l5 -> 115
]
_DIGIT = {'O': '0', 'S': '5', 'I': '1', 'l': '1'}


def repair_digits(text):
    """Fix OCR letter/digit confusions inside numbers only. Returns (text, [repairs])."""
    log = []
    for pattern, _ in _REPAIRS:
        def sub(m):
            log.append(m.group(0))
            return _DIGIT[m.group(0)]
        text = pattern.sub(sub, text)
    fixed = prepare_v3.fix_decimal_comma(text)
    if fixed != text:
        log.append(',->.')
    return fixed, log


def _cells_text(cells):
    return ' '.join(c['text'] for c in cells)


def find_this_work(rows):
    """Return (row_index, x0, x1) of a 'This work' header cell (also split over two adjacent cells)."""
    for r, cells in enumerate(rows):
        for i, c in enumerate(cells):
            if THIS_WORK.search(c['text']):
                return r, c['x0'], c['x1'], i
            if (i + 1 < len(cells) and not THIS_WORK.search(cells[i + 1]['text'])
                    and THIS_WORK.search(c['text'] + ' ' + cells[i + 1]['text'])):
                return r, c['x0'], cells[i + 1]['x1'], i
    return None


def column_bounds(header, idx, x0, x1):
    left = (header[idx - 1]['x1'] + x0) / 2 if idx > 0 else x0 - (x1 - x0)
    nxt = [c for c in header if c['x0'] >= x1 - 1e-6 and c is not header[idx]]
    right = (x1 + min(c['x0'] for c in nxt)) / 2 if nxt else float('inf')
    return left, right


def this_work_column(rows):
    hit = find_this_work(rows)
    if not hit:
        return None
    r, x0, x1, idx = hit
    header = rows[r]
    left, right = column_bounds(header, idx, x0, x1)
    label_edge = min(c['x0'] for c in header)  # label column usually has no header cell
    out = []
    for k, cells in enumerate(rows[r + 1:], start=r + 1):
        val = [c for c in cells if left <= (c['x0'] + c['x1']) / 2 <= right]
        if not val:
            continue
        lab = [c for c in cells if (c['x0'] + c['x1']) / 2 < min(label_edge, left) and c not in val]
        if not lab and cells and cells[0] not in val:
            lab = [cells[0]]
        out.append({'row': k, 'label': _cells_text(lab), 'cell': _cells_text(val)})
    return {'mode': 'this_work', 'header_row': r, 'column': [round(left, 1), round(right, 1) if right != float('inf') else None], 'rows': out}


def own_summary_column(rows, caption):
    if COMPARISON.search(caption or '') or not OWN_SUMMARY.search(caption or ''):
        return None
    multi = [c for c in rows if len(c) > 3]
    if len(multi) > len(rows) / 3:
        return None
    out = [{'row': k, 'label': _cells_text(c[:-1]), 'cell': c[-1]['text']}
           for k, c in enumerate(rows) if len(c) >= 2 and NUMBER.search(c[-1]['text'])]
    return {'mode': 'own_summary', 'rows': out} if out else None


def share_in_text(column_rows, page_text):
    nums = [n for r in column_rows for n in NUMBER.findall(r['cell'])]
    if not nums:
        return 0.0
    norm = a.normalized_text(page_text)
    return sum(bool(re.search(r'(?<![\d.])' + re.escape(n) + r'(?!\d)', norm)) for n in nums) / len(nums)


def is_candidate(source):
    if not source.get('image_path'):
        return False
    return source['kind'] == 'table' or (source['kind'] == 'figure' and TABLE_CAPTION.search(source.get('text') or ''))


def analyse(pack, ocr_rows_by_source):
    """Pure function (tested): decide, per OCR'd crop, which column (if any) holds this work's values."""
    tables = []
    by_page = {}
    for s in pack['sources']:
        if s['kind'] != 'figure':
            by_page.setdefault(s['page'], []).append(s.get('text') or '')
    for s in pack['sources']:
        if s['source_id'] not in ocr_rows_by_source:
            continue
        raw_rows = ocr_rows_by_source[s['source_id']]
        rows, repairs = [], []
        for cells in raw_rows:
            new = []
            for c in cells:
                t, log = repair_digits(c['text'])
                repairs += [{'from': c['text'], 'to': t, 'fixes': log}] if log else []
                new.append(dict(c, text=t))
            rows.append(new)
        caption = (s.get('text') or '').split('\n')[0].strip()
        col = this_work_column(rows) or own_summary_column(rows, caption)
        entry = {'source_id': s['source_id'], 'page': s['page'], 'ref_label': s.get('ref_label'),
                 'section': s.get('section'), 'caption': caption, 'image_path': s['image_path'],
                 'ocr_rows': rows, 'ocr_repairs': repairs}
        if not col:
            entry.update(status='rejected', reason='no This-work column and not an own-design summary')
        elif not col['rows']:
            entry.update(status='rejected', reason='This-work column has no data cells', **col)
        else:
            share = share_in_text(col['rows'], ' '.join(by_page.get(s['page'], [])))
            entry.update(col, text_layer_share=round(share, 3))
            entry['status'] = 'skipped_in_text_layer' if share >= SKIP_IF_IN_TEXT else 'accepted'
        tables.append(entry)
    return tables


def prepare(manifest, only=None, gpu=False):
    import easyocr
    reader = easyocr.Reader(['en'], gpu=gpu, model_storage_directory=prepare_v3.WEIGHTS, download_enabled=False)
    OUT.mkdir(parents=True, exist_ok=True)
    for paper in a.load_json(ROOT / manifest)['papers']:
        pid = paper['paper_id']
        if only and pid not in only:
            continue
        dst = OUT / f'{pid}.json'
        if dst.exists():
            print('Exists, kept:', dst, flush=True)
            continue
        pack = a.load_json(SRC / pid / 'structured.json')
        start, ocr = time.perf_counter(), {}
        for s in pack['sources']:
            if not is_candidate(s):
                continue
            try:
                ocr[s['source_id']] = prepare_v3.rows_from_ocr(reader.readtext(str(ROOT / s['image_path']),
                                                                                detail=1, paragraph=False))
            except Exception as exc:
                print('OCR failed, skipped:', s['source_id'], repr(exc), flush=True)
        tables = analyse(pack, ocr)
        a.save_json(dst, {'paper_id': pid, 'version': VERSION, 'evidence': f'data/prepared_v2/{pid}/structured.json',
                          'evidence_sha256': a.digest(SRC / pid / 'structured.json'),
                          'ocr': {'engine': 'easyocr', 'lang': 'en', 'min_conf': prepare_v3.MIN_CONF},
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
