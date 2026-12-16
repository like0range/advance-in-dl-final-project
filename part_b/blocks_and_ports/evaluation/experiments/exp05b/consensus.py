"""Development-only consensus experiments with fixed outer folds."""

import csv
import sys
import tempfile
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path("experiments/exp05").resolve()))
from fusion import cv, summary, O, Y, F, V

# First entry wins exact inner ties.
recipes = {
    "vote4": {},
    "vote3": dict(order=(O, Y, F)),
    "frcnn_first": dict(order=(F, O, Y, V)),
    "y11_first": dict(order=(Y, O, F, V)),
    "weighted": dict(blend=True),
    "selective6": dict(strict=True),
    "iou40": dict(threshold=0.4),
    "iou60": dict(threshold=0.6),
    "wire6": dict(wire=True),
    "combined": dict(strict=True, wire=True, blend=True),
}


def choose(
    g, contact, order=(O, Y, F, V), threshold=0.5, strict=False, wire=False, blend=False
):
    chosen = []
    for m in order:
        for r in sorted(g[m], key=lambda x: -x["score"]):
            if any(cv.overlap(r, b) >= 0.5 for b in chosen):
                continue
            group = {m: r}
            for other in order:
                if other == m:
                    continue
                best = max(g[other], key=lambda b: cv.overlap(r, b), default=None)
                if best and cv.overlap(r, best) >= threshold:
                    group[other] = best
            if len(group) < 2:
                continue
            b = dict(r, source=m, support=list(group))
            if V in group and len(group) == 2:
                other = next(k for k in group if k != V)
                if strict and cv.overlap(group[V], group[other]) < 0.7:
                    continue
                if wire and not contact(r):
                    continue
            if blend:
                b["bbox"] = np.average(
                    [x["bbox"] for x in group.values()],
                    axis=0,
                    weights=[max(1e-6, x["score"]) for x in group.values()],
                ).tolist()
                if any(cv.overlap(b, x) >= 0.5 for x in chosen):
                    continue
            chosen.append(b)
    return [dict(r, score=1 - i / len(chosen)) for i, r in enumerate(chosen)]


def score(fold, split, cfg):
    d = cv.diagrams(fold, split)
    profile = cfg["profile"]
    g = {
        m: [
            r
            for r in cv.read(fold / f"{m}_{split}.json")
            if r["score"] >= cfg["cutoffs"][m]
        ]
        for m in cv.models
    }
    scenes = {i: cv.ports.prepare_image(im, False) for i, (_, im, _) in d.items()}

    def contact(r):
        return (
            len(
                cv.ports.detect_ports(
                    scenes[r["image_id"]], cv.xywh_to_xyxy(r["bbox"]), profile
                )
            )
            >= 2
        )

    for name, args in recipes.items():
        boxes = choose(g, contact, **args)
        _, rows, _ = cv.ports.evaluate(name, d, profile, predictions=boxes)
        yield name, rows, boxes


def paired(groups):
    rng = np.random.default_rng(7268)
    ids = rng.integers(0, 30, (20000, 30))

    def boot(rows):
        a = np.array([[r[k] for k in ("tp", "fp", "fn")] for r in rows])
        t, p, n = a[ids].sum(axis=1).T
        return 200 * t / (2 * t + p + n)

    samples = {m: boot(rows) for m, rows in groups.items()}
    for m, b in [
        ("vote4", "vote3"),
        ("inner_pick", "vote4"),
        ("combined", "vote4"),
        ("vote4", "yolo11s"),
        ("vote4", "exp01"),
    ]:
        lo, hi = np.percentile(samples[m] - samples[b], [2.5, 97.5])
        delta = 100 * (summary(groups[m])["f1"] - summary(groups[b])["f1"])
        dif = np.array([r["f1"] for r in groups[m]]) - np.array(
            [r["f1"] for r in groups[b]]
        )
        yield dict(
            method=m,
            reference=b,
            delta_pp=delta,
            low=lo,
            high=hi,
            wins=sum(dif > 0),
            ties=sum(dif == 0),
            losses=sum(dif < 0),
        )


def main(src, reference):
    out = Path(tempfile.mkdtemp(prefix="exp05b-", dir="runs"))
    print(out, flush=True)
    with reference.open() as stream:
        old = {(r["fold"], r["image"], r["method"]): r for r in csv.DictReader(stream)}
    details = []
    folds = []
    inner = []
    for i, split in enumerate(cv.plan(), 1):
        fold = src / str(i)
        if cv.read(fold / "fold.json")["splits"] != split:
            raise ValueError("Split mismatch")
        cfg = cv.read(fold / "all_settings.json")
        scores = {m: summary(rows) for m, rows, _ in score(fold, "val", cfg)}
        pick = max(scores, key=lambda m: (scores[m]["f1"], scores[m]["macro_f1"]))
        inner.extend(
            dict(fold=i, method=m, selected=m == pick, **s) for m, s in scores.items()
        )
        outer = {}
        for m, rows, boxes in score(fold, "test", cfg):
            outer[m] = rows
            if m == pick:
                outer["inner_pick"] = [dict(r, method="inner_pick") for r in rows]
                cv.write_json(
                    out / f"fold{i}_selected.json", dict(method=m, boxes=boxes)
                )
            if m in ("vote3", "vote4"):
                for r in rows:
                    ref = old[str(i), r["image"], m]
                    if any(int(ref[k]) != r[k] for k in ("tp", "fp", "fn")):
                        raise ValueError(f"Baseline mismatch {i} {m} {r['image']}")
        for m in ("yolo11s", "exp01"):
            outer[m] = []
            for r in outer["vote4"]:
                ref = old[str(i), r["image"], m]
                outer[m].append(
                    dict(
                        method=m,
                        image=r["image"],
                        **cv.ports.metrics(*(int(ref[k]) for k in ("tp", "fp", "fn"))),
                    )
                )
        for m, rows in outer.items():
            if len(rows) != 6:
                raise ValueError("Expected six outer diagrams")
            details.extend(dict(fold=i, **r) for r in rows)
            folds.append(dict(fold=i, method=m, **summary(rows)))
        print("Verified fold", i, "inner choice", pick, flush=True)
    groups = {
        m: sorted([r for r in details if r["method"] == m], key=lambda r: r["image"])
        for m in [*recipes, "inner_pick", "exp01", "yolo11s"]
    }
    report = []
    for m, rows in groups.items():
        s = summary(rows)
        if (
            len(rows) != 30
            or len({r["image"] for r in rows}) != 30
            or s["tp"] + s["fn"] != 768
        ):
            raise ValueError(m)
        if [r["image"] for r in rows] != [r["image"] for r in groups["vote4"]]:
            raise ValueError("Pair mismatch")
        report.append(dict(method=m, **s))
    pairs = list(paired(groups))
    for name, rows in [
        ("images", details),
        ("folds", folds),
        ("inner", inner),
        ("paired", pairs),
        ("summary", report),
    ]:
        cv.write_csv(out / f"{name}.csv", rows)
    print("Method            P     R    micro macro (%)")
    for r in report:
        print(
            f"{r['method']:15}",
            *(f"{100 * r[k]:5.2f}" for k in ("precision", "recall", "f1", "macro_f1")),
        )
    for p in pairs:
        print(
            f"{p['method']} - {p['reference']} {p['delta_pp']:+.2f} pp [{p['low']:.2f}, {p['high']:.2f}]"
        )


if __name__ == "__main__":
    main(Path("runs/exp04"), Path("runs/exp05a-aoop3wdq/images.csv"))
