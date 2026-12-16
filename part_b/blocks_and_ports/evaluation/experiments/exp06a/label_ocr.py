"""Frozen Combined detector. Select OCR settings on inner manual crops."""

import csv, sys, tempfile, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

sys.path.insert(0, str(Path("experiments/exp05b").resolve()))
from consensus import cv, score
import evaluate_block_ocr as o


def crops(d, boxes=None):
    for i, (name, im, gt) in d.items():
        matches = (
            {j: (b["bbox_xyxy"], 1.0) for j, b in enumerate(gt)}
            if boxes is None
            else o.match_boxes([b for b in boxes if b["image_id"] == i], gt)
        )
        for j, b in enumerate(gt):
            label = str(b.get("label") or "")
            if o.normalize(label):
                box, iou = matches.get(j, (None, 0.0))
                yield name, im, b["id"], label, tuple(box) if box else None, iou


IMAGES = {}


@lru_cache(maxsize=5000)
def recognize(name, box, psm):
    return o.recognize(IMAGES[name], box, psm)


def read_crop(args):
    row, (psm, trim) = args
    name, im, _, _, box, _ = row
    if box is None:
        return ""
    a, b, c, d = box
    dx = (c - a) * trim
    dy = (d - b) * trim
    IMAGES[name] = im
    return recognize(name, (a + dx, b + dy, c - dx, d - dy), psm)


def metrics(rows):
    matched = sum(r["matched"] for r in rows)
    exact = sum(r["correct"] for r in rows)
    return dict(
        labeled=len(rows),
        matched=matched,
        exact=exact,
        accuracy=exact / matched if matched else None,
        recovery=exact / len(rows),
    )


def main(src, ref):
    print(
        subprocess.check_output(
            [str(o.TESSERACT), "--version"], text=True
        ).splitlines()[0]
    )
    with ref.open() as f:
        old = {
            (r["fold"], r["image"]): r
            for r in csv.DictReader(f)
            if r["method"] == "combined"
        }
    out = Path(tempfile.mkdtemp(prefix="exp06a-", dir="runs"))
    print(out)
    inner = []
    details = []
    folds = []
    seen = set()
    with ThreadPoolExecutor(2) as pool:
        for i, split in enumerate(cv.plan(), 1):
            fold = src / str(i)
            if cv.read(fold / "fold.json")["splits"] != split:
                raise ValueError("Fold mismatch")
            val = list(crops(cv.diagrams(fold, "val")))
            options = {}
            for trim in (0, 0.06):
                for psm in (6, 7, 11):
                    key = (psm, trim)
                    texts = pool.map(read_crop, ((r, key) for r in val))
                    options[key] = sum(
                        o.normalize(t) == o.normalize(r[3]) for r, t in zip(val, texts)
                    )
                    inner.append(
                        dict(
                            fold=i,
                            psm=psm,
                            trim=trim,
                            exact=options[key],
                            labeled=len(val),
                        )
                    )
            picks = {
                m: max((k for k in options if k[1] == trim), key=options.get)
                for m, trim in [("original", 0), ("inset", 0.06)]
            }
            picks["adaptive"] = max(options, key=options.get)
            print("Fold", i, picks, flush=True)
            cfg = cv.read(fold / "all_settings.json")
            rows, boxes = next(
                (r, b) for m, r, b in score(fold, "test", cfg) if m == "combined"
            )
            for r in rows:
                if any(
                    int(old[str(i), r["image"]][k]) != r[k] for k in ("tp", "fp", "fn")
                ):
                    raise ValueError("Combined mismatch")
            d = cv.diagrams(fold, "test")
            seen.update(r[0] for r in d.values())
            for source, preds in [("manual", None), ("combined", boxes)]:
                samples = list(crops(d, preds))
                for method, key in picks.items():
                    results = []
                    for row, t in zip(
                        samples, pool.map(read_crop, ((r, key) for r in samples))
                    ):
                        name, _, bid, label, b, iou = row
                        results.append(
                            dict(
                                fold=i,
                                source=source,
                                method=method,
                                image=name,
                                block_id=bid,
                                reference=label,
                                text=t,
                                matched=b is not None,
                                iou=iou,
                                correct=o.normalize(t) == o.normalize(label),
                            )
                        )
                    details.extend(results)
                    folds.append(
                        dict(
                            fold=i,
                            source=source,
                            method=method,
                            psm=key[0],
                            trim=key[1],
                            **metrics(results),
                        )
                    )
    if len(seen) != 30:
        raise ValueError("Incorrect coverage")
    report = []
    for source in ["manual", "combined"]:
        for m in picks:
            row = dict(
                source=source,
                method=m,
                **metrics(
                    [r for r in details if r["source"] == source and r["method"] == m]
                ),
            )
            report.append(row)
            print(row)
    for k, v in [
        ("labels", details),
        ("inner", inner),
        ("folds", folds),
        ("summary", report),
    ]:
        cv.write_csv(out / f"{k}.csv", v)


if __name__ == "__main__":
    main(Path("runs/exp04"), Path("runs/exp05b-ows4fa7j/images.csv"))
