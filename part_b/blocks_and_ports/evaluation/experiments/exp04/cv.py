"""Paper-level outer evaluation, with inner-only detector and threshold selection."""

import argparse
import json
import math
import random
import re
import statistics
import sys
import unicodedata
from pathlib import Path
from zipfile import ZipFile

import cv2
from methods import PROFILES, detect, score_predictions, triangle
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
B = ROOT.parent
sys.path[:0] = [str(B), str(ROOT / "tools")]
import evaluate_block_ports as ports
from evaluate_block_ocr import xywh_to_xyxy
from experiment_io import write_csv, write_json
from export_circuit_yolo_coco import export_circuit_yolo_coco
from fuse import combine, overlap

cv2.setNumThreads(1)
src = B / "Circuit_Development_Dataset.zip"
models = ["opencv", "yolov6", "yolo11s", "faster_rcnn"]


def read(path):
    return json.loads(path.read_text())


def plan():
    parts = read(B / "configs/circuit_dataset_split.json")["splits"]
    entries = parts["train"] + parts["validation"]
    allrows = entries + parts["test"]

    def title(r):
        return tuple(
            re.findall(
                r"\w+", unicodedata.normalize("NFKC", r["paper_title"]).casefold()
            )
        )

    if (
        len(entries) != 30
        or len(allrows) != 35
        or len({title(r) for r in allrows}) != 35
        or len({r["image"] for r in allrows}) != 35
    ):
        raise ValueError(
            "Expected 35 unique papers and images, including 30 development papers"
        )
    items = sorted(entries, key=title)
    random.Random(42).shuffle(items)
    for k in range(5):
        ordered = items[6 * k :] + items[: 6 * k]
        pool = ordered[6:]
        random.Random(100 + k).shuffle(pool)
        yield dict(train=pool[5:], validation=pool[:5], test=ordered[:6])


def prepare(run):
    run.mkdir(parents=True, exist_ok=False)
    table = []
    for k, split in enumerate(plan(), 1):
        fold = run / str(k)
        fold.mkdir()
        manifest = fold / "fold.json"
        write_json(
            manifest, dict(dataset_root="Circuit_Development_Dataset", splits=split)
        )
        export_circuit_yolo_coco(src, manifest, fold / "data")
        for role, entries in split.items():
            for r in entries:
                table.append(
                    dict(
                        fold=k,
                        role={"validation": "inner", "test": "outer"}.get(role, role),
                        **r,
                    )
                )
    write_csv(run / "papers.csv", table)


def annotation(fold, s):
    return fold / "data/annotations" / f"instances_{s}.json"


def diagrams(fold, s):
    result = {}
    with ZipFile(src) as z:
        for r in read(annotation(fold, s))["images"]:
            p = fold / "data/images" / r["file_name"]
            blocks = json.loads(
                z.read("Circuit_Development_Dataset/" + p.stem + ".json")
            )["blocks"]
            result[r["id"]] = (p.name, Image.open(p).convert("L"), blocks)
    return result


def cvboxes(fold):
    best = None
    for s in ["val", "test"]:
        entries = read(annotation(fold, s))["images"]
        images = {
            r["id"]: cv2.imread(str(fold / "data/images" / r["file_name"]), 0)
            for r in entries
        }
        for profile in PROFILES if s == "val" else [best[1]]:
            rows = [
                dict(image_id=i, category_id=1, bbox=b, score=c)
                for i, img in images.items()
                for c, b in detect(img, profile)
            ]
            if s == "val":
                a = score_predictions(annotation(fold, s), rows)
                key = (a["ap50"], a["ap50_95"])
                if best is None or key > best[0]:
                    best = (key, profile, rows)
        write_json(fold / f"opencv_{s}.json", best[2] if s == "val" else rows)
    write_json(fold / "opencv_profile.json", best[1])


def cutoff(m, rows, d, profile):
    scores = []
    for c in [0, 0.01, 0.025, 0.05, 0.075] + [j / 100 for j in range(10, 100, 5)]:
        pred = [b for b in rows if b["score"] >= c]
        total = ports.evaluate(m, d, profile, predictions=pred)[0]
        scores.append((total["f1"], total["recall"], -c))
    return -max(scores)[2]


def variants(sel, d, profile):
    fusion = combine(sel, "opencv", "yolov6")
    scenes = {
        i: ports.prepare_image(im, profile["markers"]) for i, (_, im, _) in d.items()
    }

    def retain(r):
        im = d[r["image_id"]][1]
        return max(r["bbox"][2:]) / max(im.size) >= 0.1 or not triangle(
            im, xywh_to_xyxy(r["bbox"])
        )

    def count(r):
        return len(
            ports.detect_ports(scenes[r["image_id"]], xywh_to_xyxy(r["bbox"]), profile)
        )

    base = [r for r in fusion if retain(r)]
    refined = []
    for r in base:
        alt = max(sel["yolov6"], key=lambda b: overlap(r, b), default=None)
        if (
            r["source"] == "opencv"
            and alt
            and overlap(r, alt) >= 0.8
            and count(alt) > count(r)
        ):
            r = dict(r, bbox=alt["bbox"], refined_by="yolov6")
        refined.append(r)
    return dict(exp01=fusion, exp02=base, exp03=refined)


def evaluate(fold, full):
    if read(fold / "fold.json")["splits"] != list(plan())[int(fold.name) - 1]:
        raise ValueError("Fold mismatch")
    inner = diagrams(fold, "val")
    profile = max(
        ports.PROFILES,
        key=lambda p: tuple(
            ports.evaluate("manual_boxes", inner, p)[0][k] for k in ["f1", "precision"]
        ),
    )
    cuts = {}
    for m in models if full else ["opencv"]:
        rows = read(fold / f"{m}_val.json")
        cuts[m] = cutoff(m, rows, inner, profile)
    tag = "all" if full else "cpu"
    write_json(fold / f"{tag}_settings.json", dict(profile=profile, cutoffs=cuts))
    outer = diagrams(fold, "test")
    groups = {}
    aps = []
    for m, c in cuts.items():
        rows = read(fold / f"{m}_test.json")
        if any(
            r["image_id"] not in outer or not math.isfinite(r["score"]) for r in rows
        ):
            raise ValueError(m)
        aps.append(
            dict(
                fold=fold.name,
                method=m,
                **score_predictions(annotation(fold, "test"), rows),
            )
        )
        groups[m] = [r for r in rows if r["score"] >= c]
    if full:
        groups.update(variants(groups, outer, profile))
    details = []
    for m, rows in groups.items():
        total, per, exports = ports.evaluate(m, outer, profile, predictions=rows)
        details.extend(dict(fold=fold.name, **r) for r in per)
        write_json(fold / f"{tag}_{m}_ports.json", exports)
    return details, aps


def report(run, full):
    details = []
    aps = []
    for i in range(1, 6):
        fold = run / str(i)
        if not full:
            cvboxes(fold)
        rows, ap = evaluate(fold, full)
        details.extend(rows)
        aps.extend(ap)
    summary = []
    folds = []
    for method in sorted({r["method"] for r in details}):
        rows = [r for r in details if r["method"] == method]
        assert len(rows) == len({r["image"] for r in rows}) == 30
        tp, fp, fn = [sum(r[k] for r in rows) for k in ("tp", "fp", "fn")]
        assert tp + fn == 768
        for fold_id in range(1, 6):
            subset = [r for r in rows if int(r["fold"]) == fold_id]
            assert len(subset) == 6
            folds.append(
                dict(
                    method=method,
                    fold=fold_id,
                    **ports.metrics(
                        *(sum(r[k] for r in subset) for k in ["tp", "fp", "fn"])
                    ),
                    macro_f1=statistics.mean(r["f1"] for r in subset),
                )
            )
        summary.append(
            dict(
                method=method,
                **ports.metrics(tp, fp, fn),
                macro_f1=statistics.mean(r["f1"] for r in rows),
            )
        )
    prefix = "all" if full else "cpu"
    for name, results in [
        ("folds", folds),
        ("summary", summary),
        ("images", details),
        ("ap", aps),
    ]:
        write_csv(run / f"{prefix}_{name}.csv", results)
    print(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["prepare", "cpu", "report"])
    p.add_argument("run", type=Path)
    args = p.parse_args()
    if args.action == "prepare":
        prepare(args.run)
    else:
        report(args.run, args.action == "report")
