"""Development-only proposal audit. Inputs remain read-only."""

from pathlib import Path
from collections import Counter
from zipfile import ZipFile, ZIP_DEFLATED
import csv, json, sys, tempfile
import cv2
import numpy as np
from evidence import detect, require, review


def route(gray, net, blocks):
    # Require physical wire ink near traced segments and reject paths through block interiors.
    mask = np.zeros_like(gray)
    for seg in net["segments"]:
        a, b = np.rint(seg["endpoints"]).astype(int).reshape(2, 2)
        cv2.line(mask, tuple(a.tolist()), tuple(b.tolist()), 1, 5)
    mask[gray >= 160] = 0
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    for x, y, r, b in blocks.values():
        if r - x > 6 and b - y > 6:
            mask[max(0, int(y) + 2) : int(b) - 2, max(0, int(x) + 2) : int(r) - 2] = 0
    _, cc = cv2.connectedComponents(mask)
    common = None
    for p in net["ports"]:
        x, y = np.rint(p["xy"]).astype(int)
        roi = cc[max(0, y - 10) : y + 11, max(0, x - 10) : x + 11]
        labels = set(np.unique(roi)) - {0}
        common = labels if common is None else common & labels
    return len(common) == 1


def infer(ps, roles, arrows):
    if any(roles[p["id"]]["reason"] == "conflict" for p in ps):
        return "conflict", []
    sources = [p for p in ps if roles[p["id"]]["role"] == "output"]
    if len(sources) > 1:
        return "multiple_sources", []
    if any(p["id"] in arrows for p in sources):
        return "contradiction", []
    sinks = [p for p in ps if roles[p["id"]]["role"] == "input" or p["id"] in arrows]
    unknown = [p for p in ps if p not in sources + sinks]
    if sources:
        src = sources[0]
        if not sinks:
            return "no_sink_evidence", []
        return "known_driver", [
            (src, p, "arrow_sink" if p["id"] in arrows else "fanout_assumption")
            for p in ps
            if p != src
        ]
    if len(unknown) == 1 and len(sinks) >= 2:
        return "possible_driver", [
            (unknown[0], p, "remaining_driver_assumption") for p in sinks
        ]
    return "no_unique_driver", []


def analyze(t, d, gray, prior):
    boxes = {b["id"]: b["bbox_xyxy"] for b in t["blocks"]}
    roles = d["port_roles"]
    unresolved = {p for u in d["unknown"] for p in u["ports"]}
    baseline = {(e["from"], e["to"]) for e in d["signal_edges"]} | prior
    proposals = []
    logs = []
    for n in t["nets"]:
        ps = n["ports"]
        owners = {p["owner"] for p in ps}
        missing = sum(p["id"] in unresolved for p in ps)
        if len(ps) < 3 or len(owners) < 2 or not missing:
            continue
        log = dict(
            net=n["id"],
            ports=len(ps),
            unresolved=missing,
            owners=len(owners),
            arrow_hits=0,
        )
        logs.append(log)
        if len(owners) != len(ps):
            log["reason"] = "repeated_owner"
            continue
        if not owners <= boxes.keys():
            log["reason"] = "missing_box"
            continue
        hits = {
            p["id"] for p in ps if detect(gray, p, boxes[p["owner"]], n["segments"])
        }
        log["arrow_hits"] = len(hits)
        log["reason"], pairs = infer(ps, roles, hits)
        if not pairs:
            continue
        if not route(gray, n, boxes):
            log["reason"] = "wire_gap"
            continue
        for a, b, rule in pairs:
            if a["id"] not in unresolved and b["id"] not in unresolved:
                continue
            key = a["owner"], b["owner"]
            if key in baseline or key[::-1] in baseline:
                continue
            proposals.append(
                dict(
                    net=n["id"],
                    src=a["id"],
                    dst=b["id"],
                    source=key[0],
                    target=key[1],
                    rule=rule,
                    start=a["xy"],
                    end=b["xy"],
                )
            )
    keys = {(p["source"], p["target"]) for p in proposals}
    for p in proposals:
        p["status"] = "opposing" if (p["target"], p["source"]) in keys else "review"
    return proposals, logs


def save(out, file, rows, fields):
    with (out / file).open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=fields.split(), restval=0)
        w.writeheader()
        w.writerows(rows)


def run(z, g, h):
    with open(g, newline="") as f:
        gr = list(csv.DictReader(f))
    with open(h, newline="") as f:
        hr = list(csv.DictReader(f))
    require(len(gr) == 37 and len(hr) == 7, "Wrong experiment files")
    held = [p for p in hr if p["case"] == "H006"]
    require(
        len(held) == 1
        and held[0]["image"] == "cubesat_receiver_fig01"
        and held[0]["net"] == "net_15",
        "Unexpected H006",
    )
    names = z.namelist()
    allrows = []
    logs = []
    summary = []
    imgs = {}
    for m, expected in [
        ("combined", (22, 40, 45, 241)),
        ("yolo11s", (21, 28, 29, 181)),
    ]:
        paths = sorted(
            p
            for p in names
            if f"/{m}/predictions_filtered/yolov6/" in "/" + p
            and p.endswith("/08_connectivity.json")
        )
        scope = {p.split("/")[-2] for p in paths}
        require(len(paths) == len(scope) == 30, m)
        if m == "combined":
            ref = scope
        require(scope == ref, "Diagram mismatch")
        counts = Counter()
        for path in paths:
            image = path.split("/")[-2]
            t = json.loads(z.read(path))
            d = json.loads(z.read(path.rsplit("/", 1)[0] + "/09_directed_graph.json"))
            require(t["image"] == image + ".png", image)
            (img,) = [
                p
                for p in names
                if f"/{m}/inputs/" in "/" + p
                and p.endswith("/images/" + image + ".png")
            ]
            raw = z.read(img)
            gray = cv2.imdecode(np.frombuffer(raw, np.uint8), 0)
            old = {(e["from"], e["to"]) for e in d["signal_edges"]}
            prior = {
                (p["source"], p["target"])
                for p in gr
                if p["method"] == m and p["image"] == image and p["no_veto"] == "accept"
            }
            counts["wu"] += len(old)
            counts["g2"] += len(old | prior)
            prior.update(
                (p["source"], p["target"])
                for p in hr
                if p["image"] == image and p["method"] == m and p["case"] != "H006"
            )
            counts["baseline"] += len(old | prior)
            if image == held[0]["image"] and m == "combined":
                blocked = (held[0]["source"], held[0]["target"])
                require(blocked not in old | prior, "H006 baseline collision")
                prior.add(blocked)
            rows, netlog = analyze(t, d, gray, prior)
            logs.extend(dict(method=m, image=image, **r) for r in netlog)
            counts["unresolved"] += sum(n["unresolved"] for n in netlog)
            counts["nets"] += len(netlog)
            allrows.extend(dict(method=m, image=image, **p) for p in rows)
            active = [p for p in rows if p["status"] == "review"]
            if active:
                imgs[image] = raw
            counts["review_pairs"] += len(active)
            counts["opposing"] += len(rows) - len(active)
            counts["arrow_pairs"] += sum(p["rule"] == "arrow_sink" for p in active)
            counts["distinct_proposals"] += len(
                {(p["source"], p["target"]) for p in active}
            )
        require(
            tuple(counts[k] for k in ("wu", "g2", "baseline", "unresolved"))
            == expected,
            (m, counts),
        )
        print(m, dict(counts))
        print(Counter(n["reason"] for n in logs if n["method"] == m))
        summary.append(dict(method=m, **counts))
    Path("runs").mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="exp07i-", dir="runs"))
    review(out, [r for r in allrows if r["status"] == "review"], imgs)
    save(
        out,
        "summary.csv",
        summary,
        "method wu g2 baseline unresolved nets review_pairs arrow_pairs opposing distinct_proposals",
    )
    save(
        out,
        "nets.csv",
        logs,
        "method image net ports unresolved owners arrow_hits reason",
    )
    save(
        out,
        "proposals.csv",
        [r for r in allrows if r["status"] == "review"],
        "case method image net src dst source target rule start end status hypothesis",
    )
    save(
        out,
        "opposing.csv",
        [r for r in allrows if r["status"] == "opposing"],
        "method image net src dst source target rule start end status",
    )
    with ZipFile(out / "EXP07I_results.zip", "w", ZIP_DEFLATED) as bundle:
        for p in out.glob("*.csv"):
            bundle.write(p, p.name)
    print(out)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    with ZipFile(sys.argv[1] if len(sys.argv) > 1 else "EXP07E_inputs.zip") as z:
        run(
            z,
            sys.argv[2] if len(sys.argv) > 2 else "runs/exp07g2-9hp9ww0n/decisions.csv",
            sys.argv[3] if len(sys.argv) > 3 else "runs/exp07h-2rza880j/candidates.csv",
        )
