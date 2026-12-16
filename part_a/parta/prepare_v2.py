"""Evidence preparation v2: Docling sources with section headings, labels and figure/table numbers.

Same Docling settings as part_a.structured_evidence (OCR off, accurate TableFormer, CPU,
picture images at 2x). Additions per source:
  label     Docling item label (section_header, text, caption, list_item, table, picture, ...)
  section   most recent section heading before the item (None before the first heading)
  ref_label figure/table number parsed from the caption, e.g. "Fig. 3", "Table II"
The plain-text control is part_a.plain_evidence unchanged (no sections: it is the baseline).
Writes data/prepared_v2/<paper_id>/{plain,structured}.json; never touches data/prepared/.
"""
from pathlib import Path
import argparse
import re
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

OUT = ROOT / 'data/prepared_v2'
FIG = re.compile(r'^\s*(fig(?:ure)?\.?)\s*(\d+[a-z]?)', re.I)
TAB = re.compile(r'^\s*(table)\s+([ivxlc]+|\d+)\b', re.I)


def ref_label(caption):
    m = FIG.match(caption or '')
    if m:
        return f'Fig. {m.group(2)}'
    m = TAB.match(caption or '')
    if m:
        return f'Table {m.group(2).upper()}'
    return None


def structured_evidence_v2(pdf, destination, max_pages=12):
    a.configure_cache()
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (PdfPipelineOptions, TableFormerMode,
                                                    AcceleratorDevice, AcceleratorOptions)
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling_core.types.doc import PictureItem, TableItem, SectionHeaderItem
    import fitz
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    options = PdfPipelineOptions()
    options.do_ocr = False
    options.do_table_structure = True
    options.table_structure_options.mode = TableFormerMode.ACCURATE
    options.generate_page_images = True
    options.generate_picture_images = True
    options.images_scale = 2.0
    options.accelerator_options = AcceleratorOptions(num_threads=4, device=AcceleratorDevice.CPU)
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    with fitz.open(pdf) as original:
        total_pages = len(original)
    result = converter.convert(str(pdf), page_range=(1, min(max_pages, total_pages)))
    status = str(result.status)
    if not status.lower().endswith('success') or 'partial' in status.lower():
        raise RuntimeError('Docling did not fully convert this PDF: ' + status)
    document = result.document
    (destination / 'document.md').write_text(document.export_to_markdown(), encoding='utf-8')
    sources, figures, section, headings = [], [], None, []
    for item, _level in document.iterate_items():
        provenance = a._pages_and_boxes(item)
        if not provenance:
            continue
        label = str(getattr(item, 'label', '') or '').split('.')[-1].lower()
        page = provenance[0]['page']
        source_id = 'd_' + str(item.self_ref).strip('#/').replace('/', '_')
        if isinstance(item, SectionHeaderItem) or label in ('section_header', 'title'):
            text = getattr(item, 'text', '').strip()
            if text:
                section = text
                headings.append({'source_id': source_id, 'page': page, 'text': text})
        entry = {'source_id': source_id, 'page': page, 'kind': 'text', 'label': label,
                 'section': section, 'ref_label': None, 'provenance': provenance, 'image_path': None}
        if isinstance(item, TableItem):
            caption = a._caption(item, document)
            entry.update(kind='table', ref_label=ref_label(caption),
                         text=caption + '\n' + item.export_to_markdown(doc=document))
            cells_file = destination / (source_id + '_cells.json')
            a.save_json(cells_file, item.data.model_dump(mode='json'))
            entry['cells_path'] = str(cells_file.relative_to(ROOT))
            try:
                image = item.get_image(document)
                if image is not None:
                    image.save(destination / (source_id + '.png'))
            except (AttributeError, ValueError):
                pass
        elif isinstance(item, PictureItem):
            caption = a._caption(item, document)
            entry.update(kind='figure', text=caption, ref_label=ref_label(caption))
            image = item.get_image(document)
            if image is not None:
                image_path = destination / (source_id + '.png')
                image.save(image_path)
                entry['image_path'] = str(image_path.relative_to(ROOT))
                figures.append(entry)
        else:
            entry['text'] = getattr(item, 'text', '')
            if label == 'caption':
                entry['ref_label'] = ref_label(entry['text'])
        if entry['text'].strip() or entry['image_path']:
            sources.append(entry)
    return {'method': 'structured', 'prep_version': 'v2', 'docling_status': status, 'pdf_pages': total_pages,
            'included_pages': min(max_pages, total_pages), 'sources': sources, 'section_headings': headings,
            'tables_detected': sum(x['kind'] == 'table' for x in sources), 'figures_detected': len(figures)}


def papers_from(manifest):
    return a.load_json(ROOT / manifest)['papers']


def prepare(manifest, only=None, max_pages=12):
    rows = []
    for paper in papers_from(manifest):
        if only and paper['paper_id'] not in only:
            continue
        pdf = ROOT / paper['pdf']
        if a.digest(pdf) != paper['sha256']:
            raise ValueError('PDF differs from manifest hash: ' + paper['paper_id'])
        base = OUT / paper['paper_id']
        for method in ['plain', 'structured']:
            target = base / (method + '.json')
            if target.exists():
                print('Exists, kept:', target, flush=True)
                continue
            base.mkdir(parents=True, exist_ok=True)
            start = time.perf_counter()
            try:
                pack = (a.plain_evidence(pdf, max_pages) if method == 'plain'
                        else structured_evidence_v2(pdf, base / 'docling', max_pages))
                pack.update(paper_id=paper['paper_id'], pdf_sha256=paper['sha256'], max_pages=max_pages,
                            seconds=round(time.perf_counter() - start, 3), prepared_at=a.utcnow(),
                            manifest=manifest)
                a.save_json(target, pack)
                rows.append({'paper_id': paper['paper_id'], 'method': method, 'status': 'ok',
                             'sources': len(pack['sources']), 'seconds': pack['seconds']})
            except Exception as exc:
                a.save_json(base / (method + '_failure.json'),
                            {'error': str(exc), 'traceback': traceback.format_exc()})
                rows.append({'paper_id': paper['paper_id'], 'method': method, 'status': 'failed', 'error': str(exc)})
            print(rows[-1], flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--manifest', default='data/manifest.json')
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--max-pages', type=int, default=12, help='pages per paper (v3 corpus: 16)')
    args = parser.parse_args()
    rows = prepare(args.manifest, args.only, args.max_pages)
    if any(r['status'] != 'ok' for r in rows):
        sys.exit(1)


if __name__ == '__main__':
    main()
