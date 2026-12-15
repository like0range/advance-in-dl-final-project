"""Recover the Figure 1(a) graph with HAWPv3 and manually marked port roles."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import torch

from hawp.fsl.config import cfg
from hawp.ssl.models import MODELS
import hawp


ROOT = Path(__file__).resolve().parent


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def prepare_image(image, blocks):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # The orange enclosure is presentation ink. Keep dark neutral strokes.
    chroma = np.ptp(image, axis=2)
    ink = np.uint8((gray < 65) | ((gray < 145) & (chroma < 45))) * 255
    for block in blocks:
        x0, y0, x1, y1 = block["bbox_xyxy"]
        ink[y0:y1 + 1, x0:x1 + 1] = 0
    return ink


def predict_lines(ink, checkpoint):
    config_file = Path(hawp.__file__).parent / "ssl/config/hawpv3.yaml"
    config = cfg.clone()
    config.merge_from_file(str(config_file))
    model = MODELS["HAWP"](config, gray_scale=True).eval()
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    image = cv2.resize(255 - ink, (512, 512))
    tensor = torch.from_numpy(image).float()[None, None] / 255
    height, width = ink.shape
    with torch.inference_mode():
        result, _ = model(tensor, [{"width": width, "height": height, "filename": ""}])
    return result["lines_pred"].tolist(), result["lines_score"].tolist()


def wire_pixels(ink, lines, scores):
    nearby_ink = cv2.dilate(ink, np.ones((3, 3), np.uint8))
    model_mask = np.zeros_like(ink)
    accepted = []
    for line, score in zip(lines, scores):
        if score < 0.05 or np.linalg.norm(np.subtract(line[:2], line[2:])) < 4:
            continue
        x0, y0, x1, y1 = np.rint(line).astype(int)
        candidate = np.zeros_like(ink)
        cv2.line(candidate, (x0, y0), (x1, y1), 255, 1)
        overlap = cv2.bitwise_and(candidate, nearby_ink)
        if np.count_nonzero(overlap) < 0.8 * np.count_nonzero(candidate):
            continue
        cv2.line(model_mask, (x0, y0), (x1, y1), 255, 3)
        accepted.append({"xyxy": line, "confidence": score})

    # Keep only original dark pixels supported by HAWP or a residual straight run.
    model_ink = cv2.bitwise_and(model_mask, ink)
    remaining = cv2.bitwise_and(ink, cv2.bitwise_not(model_ink))
    horizontal = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, 9), np.uint8))
    vertical = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((9, 1), np.uint8))
    residual = cv2.bitwise_and(cv2.bitwise_or(horizontal, vertical), remaining)
    wires = cv2.bitwise_or(model_ink, residual)
    return wires, residual, accepted


def connect_ports(wires, ink, ports):
    # Re-admit nearby strokes so bends and solid-dot junctions keep their contacts.
    nearby_wires = cv2.dilate(wires, np.ones((3, 3), np.uint8))
    wires = cv2.bitwise_and(nearby_wires, ink)
    _, labels = cv2.connectedComponents(wires, connectivity=8)
    area = np.bincount(labels.ravel())
    nets = {}
    unmatched = []
    for port in ports:
        x, y = port["xy"]
        radius = 7
        x0, y0 = max(0, x - radius), max(0, y - radius)
        rows, cols = np.where(labels[y0:y + radius + 1, x0:x + radius + 1] > 0)
        if not len(rows):
            unmatched.append(port["id"])
            continue
        distances = (rows + y0 - y) ** 2 + (cols + x0 - x) ** 2
        nearest_distance = np.sqrt(distances.min())
        if nearest_distance > radius:
            unmatched.append(port["id"])
            continue
        # A terminal rim can be closer to the annotation than its incoming wire.
        # Within a two-pixel tie margin, favor the better-supported component.
        near = distances <= min(radius, nearest_distance + 2) ** 2
        candidates = labels[rows[near] + y0, cols[near] + x0]
        component = int(candidates[np.argmax(area[candidates])])
        nets.setdefault(component, []).append(port)
    return labels, nets, unmatched


def export_graph(nets, unmatched):
    edges = []
    exported_nets = []
    for component, ports in nets.items():
        net_id = f"net_{component}"
        exported_nets.append({
            "id": net_id,
            "kind": "supply" if any(port["role"] == "supply" for port in ports) else "signal",
            "ports": [port["id"] for port in ports],
        })
        for source in ports:
            for target in ports:
                if source["role"] == "output" and target["role"] == "input":
                    edges.append({
                        "net_id": net_id,
                        "src_port": source["id"],
                        "dst_port": target["id"],
                        "from": source["owner"],
                        "to": target["owner"],
                    })
    return {
        "direction_source": "manually annotated local port roles",
        "nets": exported_nets,
        "unmatched_ports": unmatched,
        "signal_edges": edges,
    }


def visualize(image, residual, accepted, labels, nets, output):
    segments = image.copy()
    segments[residual != 0] = (25, 120, 235)
    for segment in accepted:
        x0, y0, x1, y1 = np.rint(segment["xyxy"]).astype(int)
        cv2.line(segments, (x0, y0), (x1, y1), (225, 105, 20), 1, cv2.LINE_AA)
    cv2.imwrite(str(output / "line_segments.png"), segments)

    overlay = cv2.addWeighted(image, 0.35, np.full_like(image, 255), 0.65, 0)
    colors = [(90, 55, 220), (20, 108, 220), (56, 127, 24), (200, 66, 12),
              (160, 40, 153), (120, 110, 22), (35, 135, 155)]
    for index, (component, ports) in enumerate(nets.items()):
        color = colors[index % len(colors)]
        mask = cv2.dilate(np.uint8(labels == component), np.ones((3, 3), np.uint8))
        overlay[mask != 0] = color
        for port in ports:
            cv2.circle(overlay, tuple(port["xy"]), 3, color, -1, cv2.LINE_AA)
    cv2.imwrite(str(output / "connectivity.png"), overlay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)

    annotations = json.loads((ROOT / "ports.json").read_text())
    image = cv2.imread(str(ROOT / annotations["image"]))
    blocks = annotations["blocks"]
    ports = [dict(port, owner=block["id"]) for block in blocks for port in block["ports"]]
    ports.extend(dict(port, owner=port["id"]) for port in annotations["external_ports"])

    ink = prepare_image(image, blocks)
    lines, scores = predict_lines(ink, args.checkpoint)
    wires, residual, accepted = wire_pixels(ink, lines, scores)
    labels, nets, unmatched = connect_ports(wires, ink, ports)
    graph = export_graph(nets, unmatched)
    write_json(args.output / "directed_edges.json", graph)
    visualize(image, residual, accepted, labels, nets, args.output)

    # Load the reference only after writing the recovered graph.
    expected = {tuple(pair) for pair in json.loads((ROOT / "reference_edges.json").read_text())}
    actual = {(edge["from"], edge["to"]) for edge in graph["signal_edges"]}
    result = {
        "accepted_hawp_segments": len(accepted),
        "tp": len(actual & expected),
        "fp": len(actual - expected),
        "fn": len(expected - actual),
        "exact_edge_set_match": actual == expected,
        "missing_edges": sorted(expected - actual),
        "extra_edges": sorted(actual - expected),
    }
    write_json(args.output / "evaluation.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
