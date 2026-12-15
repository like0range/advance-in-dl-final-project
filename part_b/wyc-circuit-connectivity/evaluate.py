"""Score saved wire, net, port, and directed-edge predictions against the reference annotations."""

import argparse
import collections
import csv
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent
INPUTS = ("predictions_filtered/yolov6",)
WIRE_RADIUS = 3
PORT_RADIUS = 8
NET_SAMPLE_STEP = 6


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def scores(tp, fp, fn):
    return dict(tp=tp, fp=fp, fn=fn,
                precision=tp/(tp+fp) if tp+fp else 0.0,
                recall=tp/(tp+fn) if tp+fn else 0.0,
                f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0)


def raster_points(nets, reference):
    points = collections.defaultdict(set)
    for net in nets:
        segments = net["segments"] if reference else [s["endpoints"] for s in net["segments"]]
        for a, b in segments:
            size = max(2, math.ceil(math.dist(a, b))+1)
            for x, y in np.rint(np.linspace(a, b, size)).astype(int):
                points[int(x), int(y)].add(net["id"])
    return points


def nearest(points, queries):
    if not len(points):
        return np.full(len(queries), np.inf)
    return cKDTree(list(points)).query(list(queries))[0] if len(queries) else np.empty(0)


def wire_scores(ref, pred):
    # Tolerance matching can yield different directional overlap counts.
    pred_hits = int((nearest(ref, pred) <= WIRE_RADIUS).sum())
    ref_hits = int((nearest(pred, ref) <= WIRE_RADIUS).sum())
    precision = pred_hits/len(pred) if pred else 0.0
    recall = ref_hits/len(ref) if ref else 0.0
    return dict(predicted_points=len(pred), reference_points=len(ref), predicted_hits=pred_hits,
                reference_hits=ref_hits, precision=precision, recall=recall,
                f1=2*precision*recall/(precision+recall) if precision+recall else 0.0)


def comb2(n):
    return n*(n-1)//2


def net_scores(ref, pred):
    """Score same-net decisions between reference samples, independent of net IDs."""
    grouped = collections.defaultdict(list)
    for xy, ids in ref.items():
        if len(ids)==1:
            grouped[next(iter(ids))].append(xy)
    sampled = [(point, net) for net, points in grouped.items() for point in points[::NET_SAMPLE_STEP]]
    xy = np.array([p for p,_ in sampled])
    if not sampled:
        return dict(scores(0,0,0), anchors=0, matched_anchors=0)
    predicted_xy = list(pred)
    matches = (cKDTree(predicted_xy).query_ball_point(xy, WIRE_RADIUS)
               if predicted_xy else [()] * len(xy))
    pairs = collections.Counter()
    for (point, ref_id), hits in zip(sampled, matches):
        if not len(hits):
            continue
        min_distance = min(math.dist(point, predicted_xy[i]) for i in hits)
        ids = {net_id for i in hits if math.dist(point, predicted_xy[i]) == min_distance
               for net_id in pred[predicted_xy[i]]}
        if len(ids)==1:
            pairs[ref_id,next(iter(ids))]+=1
    predicted_groups = collections.Counter()
    for (_, pred_id), n in pairs.items():
        predicted_groups[pred_id]+=n
    tp = sum(map(comb2,pairs.values()))
    pred_pairs = sum(map(comb2,predicted_groups.values()))
    ref_pairs = sum(map(comb2,collections.Counter(net for _,net in sampled).values()))
    return dict(scores(tp,pred_pairs-tp,ref_pairs-tp),anchors=len(sampled),matched_anchors=sum(pairs.values()))


def overlap(a,b):
    intersection = max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    union = (a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
    return intersection/union if union else 0


def map_blocks(manual, source, variant):
    if variant == 'manual':
        return {b["id"]:b["id"] for b in manual["blocks"]+manual.get("external_ports",[])}
    candidates = sorted(((-overlap(a["bbox_xyxy"],b["bbox_xyxy"]),a["id"],b["id"])
                         for a in source["blocks"] for b in manual["blocks"]))
    mapping, used = {}, set()
    for neg_iou, a, b in candidates:
        if neg_iou > -.5:
            break
        if a not in mapping and b not in used:
            mapping[a]=b
            used.add(b)
    return mapping


def all_ports(source):
    rows={b["id"]: b["ports"] for b in source["blocks"]}
    rows.update({p["id"]:[p] for p in source.get("external_ports",[])})
    return rows


def port_scores(reference, source, mapping, topology):
    ref, predicted = all_ports(reference), all_ports(source)
    matched = set()
    for a,b in mapping.items():
        distances = sorted((math.dist(p["xy"],q["xy"]),p["id"],q["id"])
                           for p in predicted[a] for q in ref[b])
        used = set()
        for d,p,q in distances:
            if d > PORT_RADIUS:
                break
            if p not in matched and q not in used:
                matched.add(p)
                used.add(q)
    attached = {port["id"] for net in topology["nets"] for port in net["ports"]}
    ref_count=sum(map(len, ref.values()))
    pred_count=sum(map(len, predicted.values()))
    return (scores(len(matched),pred_count-len(matched),ref_count-len(matched)),
            {"attached": len(attached), "available": pred_count,
             "reference_matched_attached": len(matched & attached),
             "reference_matched_available": len(matched)})


def directed_scores(reference, graph, mapping):
    positives={(row["source"],row["target"]) for row in reference["signal_edges"]}
    unknown={frozenset(row["nodes"]) for row in reference["unknown"] if len(row["nodes"])==2}
    matches=set()
    fp, skipped=[],[]
    for edge in graph["signal_edges"]:
        mapped=(mapping.get(edge["from"]),mapping.get(edge["to"]))
        if mapped in positives:
            matches.add(mapped)
        elif None not in mapped and frozenset(mapped) in unknown:
            skipped.append(edge)
        else:
            fp.append(dict(edge,mapped=list(mapped)))
    return dict(scores(len(matches),len(fp),len(positives-matches)),
        true_edges=sorted(matches),false_edges=fp,missing_edges=sorted(positives-matches),
        ignored_unknown_predictions=skipped)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,default=ROOT.parent)
    args=parser.parse_args()
    project=args.project
    scope=read(project/"test_scope.json")["included_image_ids"]
    results={}
    rows=[]
    for variant in INPUTS:
        results[variant]={}
        for image in scope:
            ref_folder=project/"ground_truth"/image
            wire=read(ref_folder/"wire_ground_truth.json")
            ref_ports=read(ref_folder/"handoff_manual_ports.json")
            ref_edges=read(ref_folder/"directed_edge_ground_truth.json")
            handoff=project/"graph_handoff_1945861 2"
            manual=read(handoff/"manual"/f"{image}.json")
            source=read(handoff/variant/f"{image}.json")
            topology=read(ROOT/"results"/variant/image/"08_connectivity.json")
            block_map=map_blocks(manual,source,variant)
            ref,pred=raster_points(wire["nets"],True),raster_points(topology["nets"],False)
            port,attach=port_scores(ref_ports,source,block_map,topology)
            graph=read(ROOT/"results"/variant/image/"09_directed_graph.json")
            directed=directed_scores(ref_edges,graph,block_map)
            values=dict(wire=wire_scores(ref,pred),net=net_scores(ref,pred),port=port,
                        attachment=attach,directed=directed)
            results[variant][image]=values
            rows.append(dict(input_set=variant,image=image,wire_f1=values["wire"]["f1"],
                 net_f1=values["net"]["f1"],port_f1=port["f1"],attached=attach["attached"],
                 available_ports=attach["available"],directed_tp=directed["tp"],directed_fp=directed["fp"],
                 directed_fn=directed["fn"],directed_f1=directed["f1"]))
    write(ROOT/"evaluation.json",results)
    with (ROOT/"summary.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    totals={}
    for name, images in results.items():
        items=list(images.values())
        wire={k:sum(x["wire"][k] for x in items) for k in
              ("predicted_points","reference_points","predicted_hits","reference_hits")}
        pr=wire["predicted_hits"]/max(1,wire["predicted_points"])
        re=wire["reference_hits"]/max(1,wire["reference_points"])
        wire.update(precision=pr,recall=re,f1=2*pr*re/(pr+re) if pr+re else 0)
        totals[name]={"wire":wire}
        for stage in ("net","port","directed"):
            totals[name][stage]=scores(*(sum(x[stage][k] for x in items) for k in ("tp","fp","fn")))
        totals[name]["attachment"]={k:sum(x["attachment"][k] for x in items)
                                    for k in items[0]["attachment"]}
    write(ROOT/"totals.json",totals)
    assert len(rows)==len(scope)


if __name__=="__main__":
    main()
