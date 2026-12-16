"""Compare fixed OCR preprocessing on development images only."""

import csv, sys, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path("experiments/exp06a").resolve()))
import label_ocr as a

cv = a.cv


def clean(im, box):
    x, y, u, v = box
    crop = np.array(
        im.crop(
            (
                max(0, int(x)),
                max(0, int(y)),
                min(im.width, int(np.ceil(u))),
                min(im.height, int(np.ceil(v))),
            )
        )
    )
    if min(crop.shape) < 4:
        return None
    h, w = crop.shape
    mask = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    n, ids, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    keep = np.zeros(n, bool)
    for i, (x, y, b, d, area) in enumerate(stats[1:], 1):
        if area < 2 or b >= 0.82 * w or d >= 0.91 * h:
            continue
        if (x == 0 or y == 0 or x + b == w or y + d == h) and (
            b > 0.35 * w or d > 0.35 * h or min(b, d) <= 2
        ):
            continue
        if b > 0.45 * w and d < 0.08 * h:
            continue
        keep[i] = True
    good = keep[ids]
    yy, xx = np.where(good)
    if len(xx) < 5:
        return None
    region = cv2.dilate(good.astype("uint8"), np.ones((3, 3), np.uint8))
    gray = np.where(region, crop, 255).astype("uint8")
    return Image.fromarray(gray[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1])


def recognize(row):
    if row[4] is None:
        return ("", "")
    baseline = a.read_crop((row, (6, 0.06)))
    img = clean(row[1], row[4])
    text = a.o.recognize(img, (0, 0, *img.size), 6) if img is not None else ""
    return baseline, text


def picture(im):
    import io, base64

    if im is None:
        return "—"
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return (
        '<img src="data:image/png;base64,'
        + base64.b64encode(buf.getvalue()).decode()
        + '">'
    )


def main(src, ref):
    from html import escape

    with ref.open() as stream:
        baseline = {
            (r["source"], r["image"], r["block_id"]): r
            for r in csv.DictReader(stream)
            if r["method"] == "inset"
        }
    out = Path(tempfile.mkdtemp(prefix="exp06b-", dir="runs"))
    print(out, flush=True)
    page = [
        '<meta charset="utf-8"><style>body{font:15px system-ui;margin:3%}img{max-width:230px;max-height:130px}td,th{padding:10px;border-bottom:1px solid #ddd}th{position:sticky;top:0;background:#12435a;color:white}</style><h1>Development label review</h1><p>Check whether the reference is printed, symbolic, or absent. A dash indicates an unavailable crop.</p><table><tr><th>Image and reference<th>Source<th>Original<th>Cleaned<th>Inset OCR<th>Clean OCR</tr>'
    ]
    details = []
    folds = []
    with ThreadPoolExecutor(2) as pool:
        for i, split in enumerate(cv.plan(), 1):
            fold = src / str(i)
            if cv.read(fold / "fold.json")["splits"] != split:
                raise ValueError("Fold mismatch")
            cfg = cv.read(fold / "all_settings.json")
            boxes = next(b for m, _, b in a.score(fold, "test", cfg) if m == "combined")
            d = cv.diagrams(fold, "test")
            for source, preds in [("manual", None), ("combined", boxes)]:
                samples = list(a.crops(d, preds))
                rows = []
                for row, (base, text) in zip(samples, pool.map(recognize, samples)):
                    name, im, bid, label, box, _ = row
                    old = baseline[source, name, str(bid)]
                    if (
                        old["reference"] != label
                        or old["matched"] != str(box is not None)
                        or a.o.normalize(base) != a.o.normalize(old["text"])
                    ):
                        raise ValueError(f"Inset mismatch {name} {bid}")
                    page.append(
                        "<tr>"
                        + "".join(
                            "<td>" + s
                            for s in [
                                escape(f"{name} / {bid} / {label}"),
                                source,
                                picture(im.crop(box) if box else None),
                                picture(clean(im, box) if box else None),
                                escape(base),
                                escape(text),
                            ]
                        )
                        + "</tr>"
                    )
                    for method, value in [
                        ("inset", base),
                        ("clean", text),
                        ("fallback", text or base),
                    ]:
                        rows.append(
                            dict(
                                fold=i,
                                source=source,
                                image=name,
                                block_id=bid,
                                reference=label,
                                method=method,
                                text=value,
                                matched=box is not None,
                                correct=a.o.normalize(value) == a.o.normalize(label),
                            )
                        )
                details.extend(rows)
                for m in ("inset", "clean", "fallback"):
                    folds.append(
                        dict(
                            fold=i,
                            source=source,
                            method=m,
                            **a.metrics([r for r in rows if r["method"] == m]),
                        )
                    )
            print("Verified fold", i, flush=True)
    report = []
    for source in ("manual", "combined"):
        for m in ("inset", "clean", "fallback"):
            rows = [r for r in details if r["source"] == source and r["method"] == m]
            if len(rows) != 220 or len({r["image"] for r in rows}) != 30:
                raise ValueError("Coverage")
            report.append(dict(source=source, method=m, **a.metrics(rows)))
            print(report[-1])
    for k, v in [("labels", details), ("folds", folds), ("summary", report)]:
        cv.write_csv(out / f"{k}.csv", v)
    (out / "review.html").write_text("".join(page) + "</table>", encoding="utf8")


if __name__ == "__main__":
    main(Path("runs/exp04"), Path("runs/exp06a-81w5i1_m/labels.csv"))
