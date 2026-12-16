"""Development-only tracing inputs. Annotated targets are used for checks only."""

import sys, json, tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

sys.path[:0] = [str(Path("experiments") / m) for m in ("exp06b", "exp06c", "exp06e")]
from clean_labels import a, cv, recognize
from compare_labels import predict, norm
from symbols import summing


def label(name, im, b, words):
    inset, clean = recognize((name, im, None, None, tuple(b), None))
    return "+" if summing(im, b) else predict(norm(clean or inset), norm(inset), words)


def run(src, expected, checklabels):
    out = Path(tempfile.mkdtemp(prefix="exp07a-", dir="runs"))
    print(out, flush=True)
    seen = set()
    counts = {m: [0, 0, 0, 0, 0, 0] for m in expected}
    zipfile = out / "tracing.zip"
    with (
        ZipFile(cv.src) as original,
        ZipFile(zipfile, "w", compression=ZIP_DEFLATED) as z,
    ):
        manifest = []
        for i, split in enumerate(cv.plan(), 1):
            fold = src / str(i)
            if cv.read(fold / "fold.json")["splits"] != split:
                raise ValueError("Fold mismatch")
            words = set()
            for r in cv.read(cv.annotation(fold, "train"))["images"]:
                stem = Path(r["file_name"]).stem
                for b in json.loads(
                    original.read("Circuit_Development_Dataset/" + stem + ".json")
                )["blocks"]:
                    words.add(norm(str(b.get("label") or "")))
            words.discard("")
            cfg = cv.read(fold / "all_settings.json")
            d = cv.diagrams(fold, "test")
            combined = next(
                b for m, _, b in a.score(fold, "test", cfg) if m == "combined"
            )
            single = [
                b
                for b in cv.read(fold / "yolo11s_test.json")
                if b["score"] >= cfg["cutoffs"]["yolo11s"]
            ]
            ids = {}
            for key, (name, im, _) in d.items():
                if name in seen:
                    raise ValueError(name)
                seen.add(name)
                ids[key] = len(seen)
                manifest.append(
                    dict(image=name, image_id=ids[key], fold=i, local_id=key)
                )
                z.writestr(
                    "images/" + name,
                    original.read("Circuit_Development_Dataset/" + name),
                )
            for m, boxes in [("combined", combined), ("yolo11s", single)]:
                totals, _, exports = cv.ports.evaluate(
                    m, d, cfg["profile"], predictions=boxes
                )
                for j, k in enumerate(("tp", "fp", "fn")):
                    counts[m][j] += totals[k]
                for e in exports:
                    key = e["image_id"]
                    name, im, gt = d[key]
                    ranked = sorted(
                        [b for b in boxes if b["image_id"] == key],
                        key=lambda b: -b["score"],
                    )[:100]
                    for block, b in zip(e["blocks"], ranked, strict=True):
                        if tuple(block["bbox_xyxy"]) != tuple(
                            cv.xywh_to_xyxy(b["bbox"])
                        ):
                            raise ValueError(name)
                        text = label(name, im, block["bbox_xyxy"], words)
                        block.update(
                            label=text,
                            ocr_status="recognized" if text else "blank",
                            detector_score=b["score"],
                        )
                        counts[m][3] += len(block["ports"])
                    matches = a.o.match_boxes(ranked, gt)
                    lookup = {tuple(b["bbox_xyxy"]): b["label"] for b in e["blocks"]}
                    for j, (box, _) in matches.items():
                        target = norm(str(gt[j].get("label") or ""))
                        if target:
                            counts[m][4] += 1
                            counts[m][5] += int(lookup[tuple(box)] == target)
                    e.update(method=m, image_id=ids[key])
                    z.writestr(
                        f"predictions/{m}/{Path(name).stem}.json",
                        json.dumps(e, ensure_ascii=False, allow_nan=False),
                    )
            print("Finished fold", i, flush=True)
        z.writestr(
            "manifest.json",
            json.dumps(
                dict(
                    images=manifest,
                    methods=list(expected),
                    coordinates="original pixels, xyxy and xy",
                    combined_score="ordinal priority only, never threshold",
                    labels="normalized hybrid predictions",
                    split="development outer folds only",
                ),
                indent=2,
            ),
        )
    print("method: TP FP FN predicted_ports matched_labeled exact_labels", counts)
    for m, v in counts.items():
        if v[:3] != expected[m] or v[3] != v[0] + v[1]:
            raise ValueError("Port mismatch " + m)
    if checklabels and counts["combined"][4:] != [178, 92]:
        raise ValueError("Check OCR environment before handoff")
    with ZipFile(zipfile) as z:
        if len(seen) != 30 or len(z.namelist()) != 91 or z.testzip():
            raise ValueError("Archive check")
    zipfile.rename(out / "RoCktNet_development_tracing.zip")
    print("Verified", out / "RoCktNet_development_tracing.zip")


if __name__ == "__main__":
    run(
        Path("runs/exp04"),
        {"combined": [487, 208, 281], "yolo11s": [379, 249, 389]},
        True,
    )
