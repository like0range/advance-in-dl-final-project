"""Trace selected signal and feedback wires from the course Figure 1(b)."""

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "rocktnet_figure1a"))
from run import export_graph, predict_lines, visualize, wire_pixels, write_json


def prepare(image, annotations):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    ink = np.zeros_like(gray)
    x0, y0, x1, y1 = annotations["clip_xyxy"]
    ink[y0:y1 + 1, x0:x1 + 1] = np.uint8(gray[y0:y1 + 1, x0:x1 + 1] < 180) * 255
    for block in annotations["blocks"]:
        cv2.fillPoly(ink, [np.array(block["polygon"], dtype=np.int32)], 0)
    return ink


def crossing_candidates(wires, ink):
    """Find four-arm crossings and classify them from local dot evidence."""
    run_size = 15
    horizontal = cv2.morphologyEx(wires, cv2.MORPH_OPEN, np.ones((1, run_size), np.uint8))
    vertical = cv2.morphologyEx(wires, cv2.MORPH_OPEN, np.ones((run_size, 1), np.uint8))
    intersections = cv2.bitwise_and(horizontal, vertical)
    _, _, _, centers = cv2.connectedComponentsWithStats(intersections)
    results = []
    for center in centers[1:]:
        x, y = np.rint(center).astype(int)
        if min(x, y) < 5 or y + 5 >= ink.shape[0] or x + 5 >= ink.shape[1]:
            continue
        arms = (
            wires[y - 1:y + 2, x - 5],
            wires[y - 1:y + 2, x + 5],
            wires[y - 5, x - 1:x + 2],
            wires[y + 5, x - 1:x + 2],
        )
        if not all(np.any(arm) for arm in arms):
            continue
        quadrants = [ink[y + dy, x + dx] for dy in (-2, 2) for dx in (-2, 2)]
        results.append({"xy": [int(x), int(y)],
                        "kind": "junction" if np.count_nonzero(quadrants) >= 3 else "jump"})
    return results


def components(wires, crossings):
    cut = wires.copy()
    radius = 3
    jumps = [item["xy"] for item in crossings if item["kind"] == "jump"]
    for x, y in jumps:
        cut[y - radius:y + radius + 1, x - radius:x + radius + 1] = 0
    count, labels = cv2.connectedComponents(cut, connectivity=8)
    parents = list(range(count))

    def root(index):
        while index != parents[index]:
            index = parents[index]
        return index

    for x, y in jumps:
        for dx, dy in [(1, 0), (0, 1)]:
            side_a = labels[y - dy * 4 - dx:y - dy * 4 + dx + 1,
                            x - dx * 4 - dy:x - dx * 4 + dy + 1]
            side_b = labels[y + dy * 4 - dx:y + dy * 4 + dx + 1,
                            x + dx * 4 - dy:x + dx * 4 + dy + 1]
            a = int(side_a.max())
            b = int(side_b.max())
            if a and b:
                parents[root(a)] = root(b)
    return np.array([root(index) for index in range(count)])[labels]


def attach_ports(labels, ports):
    area = np.bincount(labels.ravel())
    nets = {}
    unmatched = []
    yy, xx = np.indices(labels.shape)
    for port in ports:
        x, y = port["xy"]
        squared = (xx - x) ** 2 + (yy - y) ** 2
        nearby = (squared <= 8 ** 2) & (labels != 0)
        if not np.any(nearby):
            unmatched.append(port["id"])
            continue
        nearest = np.sqrt(squared[nearby].min())
        candidates = labels[nearby & (squared <= (nearest + 1) ** 2)]
        component = int(candidates[np.argmax(area[candidates])])
        nets.setdefault(component, []).append(port)
    return nets, unmatched


def verify_crossing_fixture(output):
    # Use three independent wire pairs so a local failure is easy to see.
    fixture = np.zeros((90, 240), np.uint8)
    for x in (40, 120, 200):
        cv2.line(fixture, (x, 12), (x, 75), 255, 1)
        if x != 200:
            cv2.line(fixture, (x - 29, 44), (x + 29, 44), 255, 1)
    cv2.circle(fixture, (40, 44), 3, 255, -1)
    # Draw an arch with a gap in the underlying vertical stroke.
    cv2.line(fixture, (171, 44), (193, 44), 255, 1)
    cv2.line(fixture, (207, 44), (229, 44), 255, 1)
    fixture[36:39, 200] = 0
    cv2.ellipse(fixture, (200, 44), (7, 7), 0, 180, 360, 255, 1)
    cues = crossing_candidates(fixture, fixture)
    # The arch is visually separated from the gapped underlying stroke in this fixture.
    labels = components(fixture, cues)
    checks = {
        "solid_dot_joins": bool(labels[44, 20] == labels[20, 40] != 0),
        "implicit_crossing_keeps_horizontal": bool(labels[44, 100] == labels[44, 140] != 0),
        "implicit_crossing_keeps_vertical": bool(labels[20, 120] == labels[65, 120] != 0),
        "implicit_crossing_separates_axes": bool(labels[44, 100] != labels[20, 120]),
        "bridge_keeps_horizontal": bool(labels[44, 180] == labels[44, 220] != 0),
        "bridge_keeps_vertical": bool(labels[20, 200] == labels[65, 200] != 0),
        "bridge_does_not_short": bool(labels[44, 180] != labels[20, 200] and
                                      labels[44, 180] != labels[65, 200]),
    }
    cv2.imwrite(str(output / "crossing_fixture.png"), 255 - fixture)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    annotations = json.loads((ROOT / "ports.json").read_text())
    image = cv2.imread(str(ROOT / "figure1b.jpg"))
    ink = prepare(image, annotations)
    lines, scores = predict_lines(ink, args.checkpoint)
    wires, residual, accepted = wire_pixels(ink, lines, scores)
    wires = cv2.bitwise_and(cv2.dilate(wires, np.ones((3, 3), np.uint8)), ink)
    crossings = crossing_candidates(wires, ink)
    labels = components(wires, crossings)
    block_ports = [dict(port, owner=block["id"]) for block in annotations["blocks"]
                   for port in block["ports"]]
    ports = block_ports + [dict(port, owner=port["id"]) for port in annotations["external_ports"]]
    nets, unmatched = attach_ports(labels, ports)
    graph = export_graph(nets, unmatched)
    graph["crossings"] = crossings
    write_json(output / "directed_edges.json", graph)
    visualize(image, residual, accepted, labels, nets, output)

    expected = {tuple(pair) for pair in json.loads((ROOT / "reference_edges.json").read_text())}
    actual = {(edge["src_port"], edge["dst_port"]) for edge in graph["signal_edges"]}
    tp = len(actual & expected)
    report = {
        "accepted_hawp_segments": len(accepted),
        "tp": tp,
        "fp": len(actual - expected),
        "fn": len(expected - actual),
        "directed_edge_f1": 2 * tp / (len(actual) + len(expected)),
        "exact_edge_set_match": actual == expected,
        "missing_edges": sorted(expected - actual),
        "extra_edges": sorted(actual - expected),
        "crossing_fixture": verify_crossing_fixture(output),
    }
    write_json(output / "evaluation.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
