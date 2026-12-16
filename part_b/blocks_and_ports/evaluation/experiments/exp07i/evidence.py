"""Arrow templates and review renderer adapted from EXP07H."""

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


def review(out, rows, imgs):
    rng = random.Random(707)
    rng.shuffle(rows)
    page = [
        """<!doctype html><meta charset="utf-8"><title>EXP07I review</title><style>body{max-width:1200px;margin:auto;font:17px system-ui;color:#132b43}header{position:sticky;top:0;background:#eef7fa;padding:16px;z-index:2}svg{width:100%}select,button{font:inherit;padding:6px}</style><header>Trace the wire from A to B or B to A. Use unclear if direction is uncertain. Save before closing. <button onclick="save()">Save verdicts</button></header>
 <script>function save(){let a=document.createElement('a');let s='case,verdict\\n';for(let e of document.querySelectorAll('select'))s+=e.id+','+e.value+'\\n';a.href=URL.createObjectURL(new Blob([s]));a.download='EXP07I_verdicts.csv';a.click()}</script>"""
    ]
    if not rows:
        page.append("<p>No new cases.</p>")
    for n, r in enumerate(rows, 1):
        name = r["image"]
        raw = imgs[name]
        w, h = [int.from_bytes(raw[j : j + 4], "big") for j in (16, 20)]
        cid = f"I{n:03}"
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
