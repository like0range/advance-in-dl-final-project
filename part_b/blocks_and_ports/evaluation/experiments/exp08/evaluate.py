"""Locked original split, cached detections. Run at project root."""

import sys, json, csv, hashlib, subprocess, os, math
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, "experiments/exp07a")
from export_tracing import a, cv, label, norm
from consensus import choose, recipes


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def save(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def dump(p, obj):
    p.write_text(json.dumps(obj, indent=2, allow_nan=False))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(out):
    valid = Path("data/RoCktNet_Validation_Results.zip")
    test = Path("data/RoCktNet_PartB_Graph_Handoff_Final.zip")
    folder = out / "split"
    folder.mkdir()
    (folder / "data").symlink_to(
        (cv.B / "circuit_detector_data").resolve(), target_is_directory=True
    )
    train, val = [cv.diagrams(folder, s) for s in ["train", "val"]]
    stems = {Path(n).stem: k for k, (n, _, _) in val.items()}
    vocab = {
        norm(str(b.get("label") or "")) for _, _, gt in train.values() for b in gt
    } - {""}
    profile = max(
        cv.ports.PROFILES,
        key=lambda p: tuple(
            cv.ports.evaluate("manual_boxes", val, p)[0][k] for k in ("f1", "precision")
        ),
    )
    cuts = {}
    with ZipFile(valid) as z:
        for m in cv.models:
            (path,) = [
                p
                for p in z.namelist()
                if p.startswith(m + "_") and p.endswith("predictions.json")
            ]
            rows = json.loads(z.read(path))
            for r in rows:
                r["image_id"] = stems[r["image_id"]]
            cuts[m] = cv.cutoff(m, rows, val, profile)
    files = [valid, test, cv.src] + [
        p
        for p in Path("experiments").glob("exp*/*.py")
        if p.parent.name.startswith(("exp04", "exp05", "exp06", "exp07", "exp08"))
    ]
    dump(
        out / "freeze.json",
        dict(
            cutoffs=cuts,
            profile=profile,
            recipe=recipes["combined"],
            ocr="EXP07A train vocabulary",
            tesseract=subprocess.check_output(
                [os.environ["TESSERACT_BIN"], "--version"], text=True
            ).splitlines()[0],
            sha256={str(p): digest(p) for p in sorted(files)},
        ),
    )
    print("Frozen", cuts, profile)
    d = cv.diagrams(folder, "test")
    sets = [{v[0] for v in group.values()} for group in (train, val, d)]
    check(
        list(map(len, sets)) == [25, 5, 5]
        and len(set.union(*sets)) == 35
        and sum(len(t[2]) for t in d.values()) == 37,
        "Split mismatch",
    )
    raw = {m: [] for m in cv.models}
    with ZipFile(test) as z:
        for m in raw:
            for key, (name, im, _) in d.items():
                obj = json.loads(
                    z.read(
                        "graph_handoff_1945861/predictions/"
                        + m
                        + "/"
                        + Path(name).stem
                        + ".json"
                    )
                )
                check(
                    obj["image_id"] == key
                    and obj["image"] == name
                    and obj["method"] == m,
                    name,
                )
                for b in obj["blocks"]:
                    x, y, r, s = b["bbox_xyxy"]
                    score = float(b["detector_score"])
                    check(
                        (r > x and s > y or (r >= x and s >= y and score < cuts[m]))
                        and all(map(math.isfinite, [x, y, r, s, score])),
                        name,
                    )
                    raw[m].append(
                        dict(
                            image_id=key,
                            category_id=1,
                            bbox=[x, y, r - x, s - y],
                            score=score,
                        )
                    )
    g = {m: [r for r in raw[m] if r["score"] >= cuts[m]] for m in raw}
    scenes = {k: cv.ports.prepare_image(im, False) for k, (_, im, _) in d.items()}

    def contact(r):
        return (
            len(
                cv.ports.detect_ports(
                    scenes[r["image_id"]], cv.xywh_to_xyxy(r["bbox"]), profile
                )
            )
            >= 2
        )

    for m in ("vote4", "combined"):
        g[m] = choose(g, contact, **recipes[m])
    ap = []
    ports = []
    details = []
    ocr = []
    labels = []
    for m, boxes in g.items():
        ap.append(
            dict(
                method=m,
                ranking="native_cached" if m in raw else "ordinal_fusion",
                **cv.score_predictions(
                    cv.annotation(folder, "test"), raw.get(m, boxes)
                ),
            )
        )
        totals, per, ex = cv.ports.evaluate(m, d, profile, predictions=boxes)
        ports.append(dict(totals, method=m))
        details.extend(dict(r, method=m) for r in per)
        print(m, totals)
        if m not in ("combined", "yolo11s"):
            continue
        base = out / m / "inputs"
        root = base / "graph_handoff_1945861 2"
        dest = root / "predictions_filtered/yolov6"
        dest.mkdir(parents=True)
        (root / "images").mkdir()
        dump(
            base / "test_scope.json",
            dict(included_image_ids=[Path(v[0]).stem for v in d.values()]),
        )
        with ZipFile(cv.src) as z:
            for e in ex:
                k = e["image_id"]
                name, im, gt = d[k]
                (root / "images" / name).write_bytes(
                    z.read("Circuit_Development_Dataset/" + name)
                )
                ranked = sorted(
                    [b for b in boxes if b["image_id"] == k], key=lambda b: -b["score"]
                )[:100]
                lookup = {}
                for block, b in zip(e["blocks"], ranked, strict=True):
                    xy = tuple(block["bbox_xyxy"])
                    check(xy == tuple(cv.xywh_to_xyxy(b["bbox"])), name)
                    text = label(name, im, xy, vocab)
                    inset = norm(
                        a.read_crop(((name, im, None, None, xy, None), (6, 0.06)))
                    )
                    lookup[xy] = (inset, text)
                    block.update(
                        label=text,
                        detector_score=b["score"],
                        ocr_status="recognized" if text else "blank",
                    )
                dump(dest / (Path(name).stem + ".json"), dict(e, method=m))
                matches = a.o.match_boxes(ranked, gt)
                for j, b in enumerate(gt):
                    target = norm(str(b.get("label") or ""))
                    if not target:
                        continue
                    inset, hybrid = (
                        lookup[tuple(matches[j][0])] if j in matches else ("", "")
                    )
                    labels.append(
                        dict(
                            method=m,
                            image=name,
                            block=b["id"],
                            matched=int(j in matches),
                            target=target,
                            inset=inset,
                            hybrid=hybrid,
                        )
                    )
        subset = [r for r in labels if r["method"] == m]
        n = len(subset)
        matched = sum(r["matched"] for r in subset)
        for variant in ("inset", "hybrid"):
            exact = sum(r[variant] == r["target"] for r in subset)
            ocr.append(
                dict(
                    method=m,
                    variant=variant,
                    labeled=n,
                    matched=matched,
                    exact=exact,
                    accuracy=exact / matched if matched else None,
                    recovery=exact / n,
                )
            )
        check(n == 34, "Expected 34 labeled blocks")
    for file, rows in [
        ("ap", ap),
        ("ports", ports),
        ("port_images", details),
        ("ocr", ocr),
        ("labels", labels),
    ]:
        save(out / (file + ".csv"), rows)
    print(ocr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
