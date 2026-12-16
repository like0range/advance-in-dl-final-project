"""Paired OCR analysis on saved development outputs."""

import csv, sys, tempfile, unicodedata
from pathlib import Path
import numpy as np
from zipfile import ZipFile
import json


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def one(a, b):
    if len(a) > len(b):
        a, b = b, a
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    return len(b) == len(a) + 1 and any(a == b[:i] + b[i + 1 :] for i in range(len(b)))


def predict(text, other, words):
    if not text or text in words:
        return text
    if len(other) >= 2 and other in words and one(text, other):
        return other

    def eligible(w):
        return len(w) >= 4 and all(c.isalpha() or c == " " for c in w)

    if not eligible(text):
        return text
    near = [w for w in words if eligible(w) and one(text, w)]
    return near[0] if len(near) == 1 else text


def load(src):
    groups = {}
    with src.open() as f:
        for r in csv.DictReader(f):
            k = (int(r["fold"]), r["source"], r["image"], r["block_id"])
            group = groups.setdefault(
                k, dict(ref=norm(r["reference"]), matched=r["matched"] == "True")
            )
            if (
                r["method"] in group
                or group["ref"] != norm(r["reference"])
                or group["matched"] != (r["matched"] == "True")
            ):
                raise ValueError(k)
            group[r["method"]] = norm(r["text"])
    return groups


def main(src, folds):
    g = load(src)
    out = Path(tempfile.mkdtemp(prefix="exp06c-", dir="runs"))
    print(out)
    details = []
    summary = []
    foldrows = []
    with ZipFile("../Circuit_Development_Dataset.zip") as z:
        for i in range(1, 6):

            def names(s):
                data = json.loads(
                    (
                        folds / str(i) / "data/annotations" / f"instances_{s}.json"
                    ).read_text()
                )
                return {Path(r["file_name"]).name for r in data["images"]}

            train = names("train")
            test = names("test")
            if (
                len(train) != 19
                or len(test) != 6
                or train & test
                or test != {k[2] for k in g if k[0] == i}
            ):
                raise ValueError("Fold mismatch")
            words = set()
            for name in train:
                for block in json.loads(
                    z.read("Circuit_Development_Dataset/" + Path(name).stem + ".json")
                )["blocks"]:
                    words.add(norm(str(block.get("label") or "")))
            words.discard("")
            for (fold, source, image, bid), r in g.items():
                if fold != i:
                    continue
                a, b, t = r["inset"], r["clean"], r["fallback"]
                if t != (b or a):
                    raise ValueError("Fallback mismatch")
                pred = predict(t, a, words)
                ref = r["ref"]
                details.append(
                    dict(
                        fold=i,
                        source=source,
                        image=image,
                        block_id=bid,
                        matched=r["matched"],
                        reference=ref,
                        in_vocab=ref in words,
                        inset=a,
                        clean=b,
                        fallback=t,
                        lexicon=pred,
                    )
                )
    for source in ("manual", "combined"):
        rows = [r for r in details if r["source"] == source]
        pics = sorted(set(r["image"] for r in rows))
        if len(rows) != 220 or len(pics) != 30:
            raise ValueError("Coverage")
        n = sum(r["matched"] for r in rows)
        print(
            source,
            "matched",
            n,
            "unmatched",
            220 - n,
            "in training vocabulary",
            sum(r["in_vocab"] for r in rows),
        )
        print(
            "Fallback errors: blank, nonblank, inset correct when fallback wrong, in vocabulary"
        )
        bad = [r for r in rows if r["matched"] and r["fallback"] != r["reference"]]
        print(
            sum(not r["fallback"] for r in bad),
            sum(bool(r["fallback"]) for r in bad),
            sum(r["inset"] == r["reference"] for r in bad),
            sum(r["in_vocab"] for r in bad),
        )
        idx = np.random.default_rng(7268).integers(30, size=(20000, 30))
        size = np.array([sum(r["image"] == pic for r in rows) for pic in pics])
        for m, b in [
            ("inset", "inset"),
            ("clean", "inset"),
            ("fallback", "inset"),
            ("lexicon", "fallback"),
        ]:

            def hit(r, k):
                return int(r[k] == r["reference"])

            delta = [hit(r, m) - hit(r, b) for r in rows]
            changes = np.array(
                [
                    sum(v for r, v in zip(rows, delta) if r["image"] == pic)
                    for pic in pics
                ]
            )
            lo, hi = np.percentile(
                100 * changes[idx].sum(1) / size[idx].sum(1), [2.5, 97.5]
            )
            exact = sum(hit(r, m) for r in rows)
            summary.append(
                dict(
                    source=source,
                    method=m,
                    reference=b,
                    exact=exact,
                    accuracy=exact / n,
                    recovery=exact / 220,
                    gained=delta.count(1),
                    lost=delta.count(-1),
                    delta_pp=100 * sum(delta) / 220,
                    low=lo,
                    high=hi,
                )
            )
            print(
                f"{m} {exact}/220 vs {b} +{delta.count(1)} -{delta.count(-1)} recovery {100 * sum(delta) / 220:+.2f} pp [{lo:.2f},{hi:.2f}]"
            )
            for i in range(1, 6):
                subset = [r for r in rows if r["fold"] == i]
                foldrows.append(
                    dict(
                        source=source,
                        fold=i,
                        method=m,
                        labeled=len(subset),
                        exact=sum(hit(r, m) for r in subset),
                    )
                )
    for name, rows in [("labels", details), ("summary", summary), ("folds", foldrows)]:
        with (out / f"{name}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main(Path("runs/exp06b-sw50idik/labels.csv"), Path("runs/exp04"))
