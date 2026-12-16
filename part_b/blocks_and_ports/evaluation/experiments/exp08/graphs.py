"""Cumulative automatic edge proposals. No diagram names, verdicts or case IDs drive decisions."""

import sys, json, csv
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import cv2

sys.path[:0] = [str(Path("experiments") / s) for s in ("exp07g", "exp07h", "exp07i")]
from recover import decide, check, save
from arrow_probe import process
from fanout import analyze


def load(p):
    return json.loads(p.read_text())


def triangles(t, d, gray, prior):
    unresolved = {p for u in d["unknown"] for p in u["ports"]}
    candidates = []
    for n in t["nets"]:
        ps = n["ports"]
        if (
            len(ps) != 2
            or ps[0]["owner"] == ps[1]["owner"]
            or not all(p["id"] in unresolved for p in ps)
        ):
            continue
        for a, b in (ps, ps[::-1]):
            key = (a["owner"], b["owner"])
            if key in prior or key[::-1] in prior:
                continue
            ra, rb = [d["port_roles"][p["id"]]["role"] for p in (a, b)]
            if (ra, rb) not in [("output", "unknown"), ("unknown", "input")]:
                continue
            r = dict(
                net=n["id"],
                src=a["id"],
                dst=b["id"],
                source_block=key[0],
                target_block=key[1],
                start=json.dumps(a["xy"]),
                end=json.dumps(b["xy"]),
            )
            if decide(r, t, d, gray, [])[0] == "accept":
                candidates.append(
                    dict(
                        net=n["id"],
                        src=a["id"],
                        dst=b["id"],
                        source=key[0],
                        target=key[1],
                    )
                )
    keys = {(p["source"], p["target"]) for p in candidates}
    return [p for p in candidates if (p["target"], p["source"]) not in keys]


def stages(t, d, im):
    owners = {p["id"]: p["owner"] for n in t["nets"] for p in n["ports"]}
    free = {p["id"] for p in t["unmatched_ports"]}
    check(
        not free.intersection(owners) and set(d["port_roles"]) == free | owners.keys(),
        t["image"],
    )
    edges = list(d["port_edges"])
    pairs = {(e["from"], e["to"]) for e in d["signal_edges"]}
    check(pairs == {(e["from"], e["to"]) for e in edges}, "baseline mismatch")
    for stage in ["wu", "g2", "g2_h", "g2_h_i_experimental"]:
        if stage == "wu":
            new = []
        elif stage == "g2":
            new = triangles(t, d, im, pairs)
        elif stage == "g2_h":
            new = process(t, d, im, pairs)[0]
        else:
            new = [p for p in analyze(t, d, im, pairs)[0] if p["status"] == "review"]
        for p in new:
            key = p["source"], p["target"]
            check(
                key[::-1] not in pairs and key == (owners[p["src"]], owners[p["dst"]]),
                p,
            )
            pairs.add(key)
            edges.append(
                {
                    "from": key[0],
                    "to": key[1],
                    "src_port": p["src"],
                    "dst_port": p["dst"],
                    "net_id": p["net"],
                    "inference": p.get("rule", stage),
                }
            )
        linked = {e[k] for e in edges for k in ("src_port", "dst_port")}
        yield (
            stage,
            dict(
                ports=len(owners) + len(free),
                attached=len(owners),
                nets=len(t["nets"]),
                port_edges=len(edges),
                block_edges=len(pairs),
                linked=len(linked),
            ),
            dict(
                port_edges=list(edges),
                signal_edges=[{"from": a, "to": b} for a, b in sorted(pairs)],
                unlinked_attached=sorted(set(owners) - linked),
                unmatched=sorted(free),
                additions=new,
            ),
        )


def run(out):
    rows = []
    summary = []
    for m in ["combined", "yolo11s"]:
        base = out / m / "inputs"
        scope = load(base / "test_scope.json")["included_image_ids"]
        check(len(set(scope)) == len(scope) == 5, "scope")
        for name in scope:
            root = out / "graphs" / m / "predictions_filtered/yolov6" / name
            t = load(root / "08_connectivity.json")
            d = load(root / "09_directed_graph.json")
            check(t["image"] == name + ".png", name)
            im = cv2.imread(
                str(base / "graph_handoff_1945861 2/images" / t["image"]), 0
            )
            results = {}
            for stage, counts, graph in stages(t, d, im):
                rows.append(dict(method=m, image=name, stage=stage, **counts))
                results[stage] = graph
            (root / "10_variants.json").write_text(json.dumps(results, indent=2))
        for stage in results:
            subset = [r for r in rows if r["method"] == m and r["stage"] == stage]
            total = {k: sum(r[k] for r in subset) for k in counts}
            for k in ["attached", "linked"]:
                total[k + "_fraction"] = (
                    total[k] / total["ports"] if total["ports"] else None
                )
            summary.append(dict(method=m, stage=stage, **total))
            print(summary[-1])
    save(out, "coverage.csv", summary)
    save(out, "graph_images.csv", rows)
    with ZipFile(out / "EXP08_results.zip", "w", ZIP_DEFLATED) as z:
        for p in sorted(out.rglob("*")):
            if (
                p.is_file()
                and p.suffix in (".json", ".csv", ".sha256")
                and (
                    "graphs" not in p.parts
                    or p.name.startswith(
                        ("08_", "09_", "10_", "configuration", "summary")
                    )
                )
            ):
                z.write(p, p.relative_to(out))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
