"""EXP07H. Propose directions only on unresolved two-port nets without cues."""

import sys, csv, json, tempfile, random, html, base64
from pathlib import Path
from collections import Counter
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
import cv2


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def templates():
    for size in (5, 8, 12, 16):
        for thick in (1, 2):
            for kind in ("open", "filled"):
                half = max(3, round(size * 0.48))
                a = np.zeros((2 * half + 7, size + 9), np.uint8)
                y = half + 3
                points = np.int32([[6, y - half], [6 + size, y], [6, y + half]])
                cv2.line(a, (0, y), (size + 6, y), 1, thick)
                if kind == "filled":
                    cv2.fillConvexPoly(a, points, 1)
                else:
                    cv2.polylines(a, [points], False, 1, thick)
                yield a, kind, size


BANK = list(templates())


def detect(gray, port, box, segments):
    x, y = port["xy"]
    l, t, r, b = box
    dist = np.abs([x - l, x - r, y - t, y - b])
    i, j = np.argsort(dist)[:2]
    if dist[i] > 12 or dist[j] - dist[i] < 2:
        return None
    out = np.array([(-1, 0), (1, 0), (0, -1), (0, 1)])[i]
    # Positive horizontal coordinates in this patch point toward the block.
    v, u = np.mgrid[-16:17, 52:-5:-1]
    coords = np.rint(
        np.array([x, y]) + u[..., None] * out + v[..., None] * out[::-1]
    ).astype(int)
    xx, yy = coords[:, :, 0], coords[:, :, 1]
    h, w = gray.shape
    ink = (
        (gray[yy.clip(0, h - 1), xx.clip(0, w - 1)] < 160)
        & (yy >= 0)
        & (xx >= 0)
        & (yy < h)
        & (xx < w)
    ).astype("uint8")
    best = None
    for tpl, kind, size in BANK:
        scores = cv2.matchTemplate(ink, tpl, cv2.TM_CCOEFF_NORMED)
        cy = tpl.shape[0] // 2
        region = scores[13 - cy : 20 - cy, 52 - 26 - 6 - size : 52 - 6 - size + 1]
        _, score, _, (dx, dy) = cv2.minMaxLoc(region)
        if score < 0.80 or (best and score <= best["score"]):
            continue
        tx = 26 + dx
        ty = 13 + dy
        wing = max(2, round(size * 0.30))
        patch = ink[ty - wing : ty + wing + 1, tx - size : tx - size // 2 + 1]
        if not (patch[0].any() and patch[-1].any()):
            continue
        if (
            ink[ty - wing - 2 : ty + wing + 3, tx - size - 4 : tx - size - 1]
            .sum(axis=0)
            .mean()
            > 3.5
        ):
            continue
        if kind == "filled":
            widths = ink[ty - wing - 2 : ty + wing + 3, tx - size : tx + 1].sum(axis=0)
            if widths[: size // 3].mean() < widths[size // 3 : 2 * size // 3].mean():
                continue
        tip = coords[13 + dy, 26 + dx]
        center = tip + out * (size / 2)
        for s in segments:
            a, b = np.asarray(s["endpoints"], float).reshape(2, 2)
            d = b - a
            length = np.linalg.norm(d)
            if length < 4 or abs(d @ out) < 0.92 * length:
                continue
            near = a + np.clip((center - a) @ d / length**2, 0, 1) * d
            if np.linalg.norm(center - near) <= 4:
                best = dict(score=score, kind=kind, size=size, tip=tip.tolist())
                break
    return best


def process(t, d, gray, prior):
    boxes = {b["id"]: b["bbox_xyxy"] for b in t["blocks"]}
    unresolved = {p for u in d["unknown"] for p in u["ports"]}
    found = []
    stats = Counter()
    for net in t["nets"]:
        ps = net["ports"]
        if len(ps) != 2 or ps[0]["owner"] == ps[1]["owner"]:
            continue
        if not all(
            p["id"] in unresolved
            and d["port_roles"][p["id"]]["reason"] == "no_evidence"
            for p in ps
        ):
            continue
        stats["eligible"] += 1
        hits = [
            detect(gray, p, boxes[p["owner"]], net["segments"])
            if p["owner"] in boxes
            else None
            for p in ps
        ]
        if all(hits):
            stats["both_ends"] += 1
            continue
        if not any(hits):
            continue
        i = 0 if hits[0] else 1
        a, b = ps[1 - i], ps[i]
        found.append(
            dict(
                net=net["id"],
                src=a["id"],
                dst=b["id"],
                source=a["owner"],
                target=b["owner"],
                start=a["xy"],
                end=b["xy"],
                **hits[i],
            )
        )
    pairs = {(r["source"], r["target"]) for r in found}
    accepted = []
    for r in found:
        key = (r["source"], r["target"])
        if key[::-1] in pairs | prior:
            stats["opposing"] += 1
        elif key in prior:
            stats["existing"] += 1
        else:
            accepted.append(r)
    stats["pairs"] = len(accepted)
    stats["new_edges"] = len({(r["source"], r["target"]) for r in accepted})
    return accepted, stats


def save(out, name, rows, keys):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore", restval=0)
        writer.writeheader()
        writer.writerows(rows)


def review(out, rows, imgs):
    rng = random.Random(707)
    rng.shuffle(rows)
    page = [
        """<!doctype html><meta charset="utf-8"><title>EXP07H review</title><style>body{max-width:1200px;margin:auto;font:17px system-ui;color:#132b43}header{position:sticky;top:0;background:#eef7fa;padding:16px;z-index:2}svg{width:100%}select,button{font:inherit;padding:6px}</style><header>Trace the wire from A to B or B to A. Use unclear if direction is uncertain. Save before closing. <button onclick="save()">Save verdicts</button></header>
 <script>function save(){let a=document.createElement('a');let s='case,verdict\\n';for(let e of document.querySelectorAll('select'))s+=e.id+','+e.value+'\\n';a.href=URL.createObjectURL(new Blob([s]));a.download='EXP07H_verdicts.csv';a.click()}</script>"""
    ]
    if not rows:
        page.append("<p>No new cases.</p>")
    for n, r in enumerate(rows, 1):
        name = r["image"]
        raw = imgs[name]
        w, h = [int.from_bytes(raw[j : j + 4], "big") for j in (16, 20)]
        cid = f"H{n:03}"
        flip = rng.randrange(2)
        r.update(case=cid, hypothesis="B_to_A" if flip else "A_to_B")
        page.append(
            f'<h3>{cid} · {html.escape(name)}</h3><svg viewBox="-30 -30 {w + 60} {h + 60}"><image width="{w}" height="{h}" href="data:image/png;base64,{base64.b64encode(raw).decode()}"/>'
        )
        for label, (x, y), color in zip(
            "AB", [r["start"], r["end"]][:: (-1 if flip else 1)], ["#0055aa", "#ab164c"]
        ):
            page.append(
                f'<circle cx="{x}" cy="{y}" r="11" stroke="{color}" fill="none" stroke-width="2"/><text x="{x + 10}" y="{y - 10}" fill="{color}" stroke="white" stroke-width="3" paint-order="stroke" font-size="19">{label}</text>'
            )
        page.append(
            f'</svg><select id="{cid}">'
            + "".join(
                "<option>" + v + "</option>"
                for v in ("unreviewed", "A_to_B", "B_to_A", "not_connected", "unclear")
            )
            + "</select>"
        )
    (out / "review.html").write_text("".join(page))


def run(z, base):
    with open(base, newline="") as f:
        prior = list(csv.DictReader(f))
    names = z.namelist()
    rows = []
    summary = []
    images = []
    imgs = {}
    for m, added, total, eligible in [("combined", 18, 40, 68), ("yolo11s", 7, 28, 52)]:
        paths = sorted(
            n
            for n in names
            if f"/{m}/predictions_filtered/yolov6/" in "/" + n
            and n.endswith("/08_connectivity.json")
        )
        scope = {p.split("/")[-2] for p in paths}
        require(len(scope) == len(paths) == 30, m)
        if m == "combined":
            ref = scope
        require(scope == ref, "different diagrams")
        count = Counter()
        for path in paths:
            name = path.split("/")[-2]
            (img,) = [
                p
                for p in names
                if "/" + m + "/inputs/" in "/" + p
                and p.endswith("/images/" + name + ".png")
            ]
            raw = z.read(img)
            gray = cv2.imdecode(np.frombuffer(raw, np.uint8), 0)
            t = json.loads(z.read(path))
            d = json.loads(z.read(path.rsplit("/", 1)[0] + "/09_directed_graph.json"))
            old = {(e["from"], e["to"]) for e in d["signal_edges"]}
            extra = {
                (r["source"], r["target"])
                for r in prior
                if r["method"] == m and r["image"] == name and r["no_veto"] == "accept"
            }
            cases, s = process(t, d, gray, old | extra)
            s["baseline"] = len(old | extra)
            s["g2_added"] = len(extra - old)
            if cases:
                imgs[name] = raw
            rows.extend(dict(method=m, image=name, **c) for c in cases)
            images.append(dict(method=m, image=name, **s))
            count.update(s)
        require(
            (count["baseline"], count["g2_added"], count["eligible"])
            == (total, added, eligible),
            (m, count),
        )
        summary.append(dict(method=m, **count))
        print(m, dict(count))
    Path("runs").mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="exp07h-", dir="runs"))
    review(out, rows, imgs)
    keys = "method baseline g2_added eligible both_ends opposing existing pairs new_edges".split()
    save(out, "summary.csv", summary, keys)
    save(out, "images.csv", images, ["image"] + keys)
    save(
        out,
        "candidates.csv",
        rows,
        "case method image net src dst source target start end kind size score tip hypothesis".split(),
    )
    with ZipFile(out / "EXP07H_results.zip", "w", ZIP_DEFLATED) as bundle:
        for p in out.glob("*.csv"):
            bundle.write(p, p.name)
    print(out)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    with ZipFile(sys.argv[1]) as z:
        run(z, sys.argv[2])
