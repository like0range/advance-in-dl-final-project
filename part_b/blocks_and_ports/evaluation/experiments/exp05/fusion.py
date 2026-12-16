"""EXP05A. Run from the project root after EXP04 reporting."""

import sys, csv, statistics, tempfile
from pathlib import Path

sys.path.insert(0, str(Path("experiments/exp04").resolve()))
import cv

O, Y, F, V = "opencv", "yolo11s", "faster_rcnn", "yolov6"


def variants(g):
    def pair(a, b, *support):
        return cv.combine({m: g[m] for m in (a, b, *support)}, a, b)

    yield "exp01", pair(O, V, Y, F)
    yield "cv_y11", pair(O, Y)
    yield "cv_frcnn", pair(O, F)
    yield "y11_frcnn", pair(Y, F)
    yield "frcnn_y11", pair(F, Y)
    yield "cv_y11_no6", pair(O, Y, F)
    yield "cv_y11_all", pair(O, Y, F, V)
    yield "cv_frcnn_all", pair(O, F, Y, V)
    for name, order in [("vote3", [O, Y, F]), ("vote4", [O, Y, F, V])]:
        # Two distinct detectors must agree. Prefer the first source in order.
        chosen = []
        for m in order:
            for r in sorted(g[m], key=lambda b: -b["score"]):
                if any(cv.overlap(r, b) >= 0.5 for b in chosen):
                    continue
                if any(cv.overlap(r, b) >= 0.5 for n in order if n != m for b in g[n]):
                    chosen.append(r)
        yield name, [dict(r, score=1 - i / len(chosen)) for i, r in enumerate(chosen)]


def summary(rows):
    return dict(
        **cv.ports.metrics(*(sum(int(r[k]) for r in rows) for k in ("tp", "fp", "fn"))),
        macro_f1=statistics.mean(float(r["f1"]) for r in rows),
    )


def main(src):
    with (src / "all_images.csv").open() as f:
        old = {
            (r["method"], r["fold"], r["image"]): tuple(
                int(r[k]) for k in ("tp", "fp", "fn")
            )
            for r in csv.DictReader(f)
        }
    out = Path(tempfile.mkdtemp(prefix="exp05a-", dir="runs"))
    print(out, flush=True)
    details = []
    folds = []
    for i, split in enumerate(cv.plan(), 1):
        fold = src / str(i)
        if cv.read(fold / "fold.json")["splits"] != split:
            raise ValueError("Fold mismatch")
        cfg = cv.read(fold / "all_settings.json")
        d = cv.diagrams(fold, "test")
        g = {
            m: [
                b
                for b in cv.read(fold / f"{m}_test.json")
                if b["score"] >= cfg["cutoffs"][m]
            ]
            for m in cv.models
        }
        for m, boxes in [*g.items(), *variants(g), ("manual_boxes", None)]:
            _, rows, _ = cv.ports.evaluate(m, d, cfg["profile"], predictions=boxes)
            if len(rows) != 6:
                raise ValueError("Incomplete fold")
            for r in rows:
                if m in (*cv.models, "exp01") and old[m, str(i), r["image"]] != tuple(
                    r[k] for k in ("tp", "fp", "fn")
                ):
                    raise ValueError(f"EXP04 mismatch {i} {m} {r['image']}")
                details.append(dict(fold=i, **r))
            folds.append(dict(fold=i, method=m, **summary(rows)))
        print("Verified fold", i, flush=True)
    report = []
    for m in sorted({r["method"] for r in details}):
        subset = [r for r in details if r["method"] == m]
        row = dict(method=m, **summary(subset))
        if len({r["image"] for r in subset}) != 30 or row["tp"] + row["fn"] != 768:
            raise ValueError(m)
        report.append(row)
    report.sort(key=lambda r: -r["f1"])
    for name, rows in [("images", details), ("folds", folds), ("summary", report)]:
        cv.write_csv(out / f"{name}.csv", rows)
    print("method             P      R   micro   macro (%)")
    for r in report:
        print(
            f"{r['method']:16}",
            *(f"{100 * r[k]:6.2f}" for k in ("precision", "recall", "f1", "macro_f1")),
        )


if __name__ == "__main__":
    main(Path("runs/exp04"))
