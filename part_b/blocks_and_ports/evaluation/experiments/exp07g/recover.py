"""Conservative straight-wire recovery on EXP07F proposals, before review scoring."""

import csv, io, json, sys, tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from collections import Counter, defaultdict
import cv2
import numpy as np


def check(ok, message):
    if not ok:
        raise ValueError(message)


def inside(points, box):
    x, y, r, b = box
    return (
        (points[:, 0] >= x)
        & (points[:, 0] <= r)
        & (points[:, 1] >= y)
        & (points[:, 1] <= b)
    ).any()


def test_path(gray, a, b, segments, boxes, junctions):
    a, b = np.array(a, float), np.array(b, float)
    length = np.linalg.norm(b - a)
    stats = {}
    if length < 10 or min(abs(b - a)) > 3:
        return "non_axial_or_short", stats
    axis = (b - a) / length
    normal = np.array([-axis[1], axis[0]])
    trim = min(8, length * 0.2)
    points = (
        a + np.linspace(trim, length - trim, int(length - 2 * trim) + 1)[:, None] * axis
    )
    if any(inside(points, box) for box in boxes):
        return "intervening_block", stats
    if any(inside(points, box) for box in junctions):
        return "junction", stats
    pts = np.rint(points[:, None, :] + np.arange(-2, 3)[None, :, None] * normal).astype(
        int
    )
    x, y = pts[:, :, 0], pts[:, :, 1]
    if (
        x.min() < 0
        or y.min() < 0
        or x.max() >= gray.shape[1]
        or y.max() >= gray.shape[0]
    ):
        return "outside", stats
    ink = (gray[y, x] < 160).any(axis=1)
    covered = np.zeros(len(points), bool)
    for s in segments:
        u, v = np.array(s["endpoints"], float).reshape(2, 2)
        delta = v - u
        if abs(delta @ normal) > 0.2 * np.linalg.norm(delta):
            continue
        closest = (
            u
            + np.clip((points - u) @ delta / max(delta @ delta, 1e-9), 0, 1)[:, None]
            * delta
        )
        covered |= np.linalg.norm(closest - points, axis=1) <= 3
    stats = dict(
        ink_fraction=round(float(ink.mean()), 4),
        segment_fraction=round(float(covered.mean()), 4),
    )
    if ink.mean() < 0.9 or np.diff(np.flatnonzero(np.r_[True, ink, True])).max() > 4:
        return "ink_gap", stats
    if covered.mean() < 0.85:
        return "segment_gap", stats
    return "accept", stats


def decide(r, t, d, gray, junctions):
    net = next(n for n in t["nets"] if n["id"] == r["net"])
    ports = {p["id"]: p for p in net["ports"]}
    a, b = ports[r["src"]], ports[r["dst"]]
    key = (a["owner"], b["owner"])
    check(
        key == (r["source_block"], r["target_block"])
        and len(ports) == 2
        and key[0] != key[1],
        r,
    )
    check(
        all(
            np.allclose(p["xy"], json.loads(r[k]))
            for p, k in [(a, "start"), (b, "end")]
        ),
        r,
    )
    check(
        any(
            u["net_id"] == net["id"] and set(u["ports"]) == set(ports)
            for u in d["unknown"]
        ),
        r,
    )
    edges = {(e["from"], e["to"]) for e in d["signal_edges"]}
    check(key not in edges and key[::-1] not in edges, r)
    roles = [d["port_roles"][p["id"]] for p in (a, b)]
    if [x["role"] for x in roles] not in (["output", "unknown"], ["unknown", "input"]):
        return "role_conflict", {}
    known = next(x for x in roles if x["role"] != "unknown")
    if not any(
        e["source"] == "triangle_orientation" and e["role"] == known["role"]
        for e in known["evidence"]
    ) or not any(x["reason"] == "no_evidence" for x in roles):
        return "cue_conflict", {}
    boxes = [o["bbox_xyxy"] for o in t["blocks"] if o["id"] not in key]
    return test_path(gray, a["xy"], b["xy"], net["segments"], boxes, junctions)


def save(out, name, rows):
    with (out / name).open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(dict.fromkeys(k for r in rows for k in r))
        )
        w.writeheader()
        w.writerows(rows)


def run(z, f):
    rows = list(csv.DictReader(io.StringIO(f.read("candidates.csv").decode())))
    check(
        len(rows) == 37
        and {r["case"] for r in rows} == {f"C{i:03}" for i in range(1, 38)},
        "Wrong review run",
    )
    paths = z.namelist()
    predictions = []
    updates = defaultdict(list)
    for r in rows:
        m, name = r["method"], r["image"]
        (folder,) = [
            p[: -len("08_connectivity.json")]
            for p in paths
            if p.endswith(
                f"/{m}/predictions_filtered/yolov6/{name}/08_connectivity.json"
            )
        ]
        (img,) = [
            p
            for p in paths
            if f"/{m}/inputs/" in "/" + p and p.endswith("/images/" + name + ".png")
        ]
        gray = cv2.imdecode(np.frombuffer(z.read(img), np.uint8), 0)

        def read(file):
            return json.loads(z.read(folder + file + ".json"))

        status, stats = decide(
            r,
            read("08_connectivity"),
            read("09_directed_graph"),
            gray,
            read("07_crossings")["routed"]["junction"],
        )
        predictions.append(
            dict(
                case=r["case"],
                method=m,
                image=name,
                net=r["net"],
                src=r["src"],
                dst=r["dst"],
                source=r["source_block"],
                target=r["target_block"],
                decision=status,
                **stats,
            )
        )
        if status == "accept":
            updates[m, name].append(
                dict(
                    net_id=r["net"],
                    src_port=r["src"],
                    dst_port=r["dst"],
                    inference="triangle_straight_wire",
                    **{"from": r["source_block"], "to": r["target_block"]},
                )
            )
    Path("runs").mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="exp07g-", dir="runs"))
    save(out, "decisions.csv", predictions)
    (out / "proposals.json").write_text(
        json.dumps(
            [dict(method=m, image=n, port_edges=e) for (m, n), e in updates.items()],
            indent=2,
        )
    )
    # Review labels are accessed only after all decisions are saved.
    with Path(__file__).with_name("review.csv").open() as stream:
        labels = {row["case"]: row["verdict"] for row in csv.DictReader(stream)}
    for p, r in zip(predictions, rows):
        v = labels[p["case"]]
        p["review"] = (
            ("supported" if v == r["hypothesis"] else "reversed")
            if v in ("A_to_B", "B_to_A")
            else v
        )
    save(out, "audit.csv", predictions)
    summary = []
    for m, base, cross, linked, expected in [
        ("combined", 22, 481, 44, 24),
        ("yolo11s", 21, 368, 41, 13),
    ]:
        allrows = [p for p in predictions if p["method"] == m]
        check(len(allrows) == expected, m)
        print(m, Counter(p["decision"] for p in allrows))
        for rule in ("all_candidates", "straight_wire"):
            selected = [
                p
                for p in allrows
                if rule == "all_candidates" or p["decision"] == "accept"
            ]
            c = Counter(p["review"] for p in selected)
            edges = {(p["image"], p["source"], p["target"]) for p in selected}
            report = dict(
                method=m,
                rule=rule,
                accepted=len(selected),
                supported=c["supported"],
                disconnected=c["not_connected"],
                ambiguous=c["unclear"],
                reversed=c["reversed"],
                added_block_edges=len(edges),
                projected_edges=base + len(edges),
                projected_cross_linked_pct=round(
                    100 * (linked + 2 * len(selected)) / cross, 2
                ),
            )
            summary.append(report)
            print(report)
    save(out, "summary.csv", summary)
    with ZipFile(out / "EXP07G_results.zip", "w", ZIP_DEFLATED) as bundle:
        for p in out.iterdir():
            if p.suffix in (".csv", ".json"):
                bundle.write(p, p.name)
    print(out)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as f:
        run(z, f)
