"""Export intermediate diagnostics from the two existing Figure 1 pilots."""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "rocktnet_figure1a"))
import run as pilot_a

spec = importlib.util.spec_from_file_location(
    "figure1b_pilot", ROOT.parent / "rocktnet_figure1b" / "run.py"
)
pilot_b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot_b)


def save(directory, name, image):
    path = directory / name
    if not cv2.imwrite(str(path), image):
        raise OSError(f"Could not write {path}")


def overlay(image, segments):
    canvas = cv2.addWeighted(image, 0.35, np.full_like(image, 255), 0.65, 0)
    for segment in segments:
        x0, y0, x1, y1 = np.rint(segment["xyxy"]).astype(int)
        cv2.line(canvas, (x0, y0), (x1, y1), (220, 95, 15), 1, cv2.LINE_AA)
    return canvas


def annotation_overlay(image, annotations, ports):
    canvas = image.copy()
    for block in annotations["blocks"]:
        if "polygon" in block:
            polygon = np.array(block["polygon"], dtype=np.int32)
            cv2.polylines(canvas, [polygon], True, (200, 95, 20), 1)
        else:
            x0, y0, x1, y1 = block["bbox_xyxy"]
            cv2.rectangle(canvas, (x0, y0), (x1, y1), (200, 95, 20), 1)
    colors = {"input": (40, 135, 20), "output": (30, 45, 215), "supply": (145, 45, 150)}
    for port in ports:
        cv2.circle(canvas, tuple(port["xy"]), 3, colors[port["role"]], -1, cv2.LINE_AA)
    return canvas


def net_overlay(image, labels):
    canvas = cv2.addWeighted(image, 0.22, np.full_like(image, 255), 0.78, 0)
    rng = np.random.default_rng(120)
    palette = rng.integers(0, 205, size=(int(labels.max()) + 1, 3), dtype=np.uint8)
    active = labels != 0
    canvas[active] = palette[labels[active]]
    return canvas


def make_contact_sheet(destination):
    panels = [
        ("01 Manual annotations", "01_manual_annotations.png"),
        ("02 Block-masked image", "02_masked_original_resolution.png"),
        ("03 HAWP 512 x 512 input", "03_hawp_input_512.png"),
        ("04 HAWP candidates (score >= .05)", "04_hawp_raw_overlay.png"),
        ("05 Filtered HAWP segments", "05_hawp_filtered_overlay.png"),
        ("06 OpenCV residual pixels", "06_opencv_residual_pixels.png"),
        ("07 Fused wire mask", "07_fused_wire_mask.png"),
        ("09 Crossing cues", "09_crossing_cues.png"),
        ("10 Wire components", "10_wire_components.png"),
        ("11 Ports on nets", "11_port_connectivity.png"),
    ]
    cell_w, cell_h = 380, 282
    present = [(title, name) for title, name in panels if (destination / name).is_file()]
    rows = (len(present) + 2) // 3
    sheet = np.full((rows * cell_h, cell_w * 3, 3), 248, dtype=np.uint8)
    for index, (title, name) in enumerate(present):
        panel = cv2.imread(str(destination / name))
        height, width = panel.shape[:2]
        scale = min((cell_w - 20) / width, (cell_h - 37) / height)
        panel = cv2.resize(panel, (round(width * scale), round(height * scale)),
                           interpolation=cv2.INTER_AREA)
        y, x = divmod(index, 3)
        top, left = y * cell_h + 29, x * cell_w + 10
        sheet[top:top + panel.shape[0], left:left + panel.shape[1]] = panel
        cv2.putText(sheet, title, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.53, (30, 30, 30), 1, cv2.LINE_AA)
    save(destination, "overview.png", sheet)


def export_figure(figure, checkpoint):
    source = ROOT.parent / f"rocktnet_figure1{figure}"
    destination = ROOT / f"figure1{figure}"
    destination.mkdir(exist_ok=True)
    annotations = json.loads((source / "ports.json").read_text())
    reference = json.loads((source / "reference_edges.json").read_text())
    image = cv2.imread(str(source / f"figure1{figure}.jpg"))
    ports = [dict(port, owner=block["id"]) for block in annotations["blocks"]
             for port in block["ports"]]
    ports.extend(dict(port, owner=port["id"]) for port in annotations["external_ports"])
    save(destination, "00_original.png", image)
    save(destination, "01_manual_annotations.png", annotation_overlay(image, annotations, ports))
    pilot_a.write_json(destination / "01_manual_annotations.json", annotations)

    if figure == "a":
        ink = pilot_a.prepare_image(image, annotations["blocks"])
    else:
        ink = pilot_b.prepare(image, annotations)
    save(destination, "02_masked_original_resolution.png", 255 - ink)
    save(destination, "03_hawp_input_512.png", cv2.resize(255 - ink, (512, 512)))
    lines, scores = pilot_a.predict_lines(ink, checkpoint)
    raw = [{"xyxy": xyxy, "confidence": confidence}
           for xyxy, confidence in zip(lines, scores)]
    pilot_a.write_json(destination / "04_hawp_raw_predictions.json", raw)
    save(destination, "04_hawp_raw_overlay.png",
         overlay(image, [segment for segment in raw if segment["confidence"] >= 0.05]))

    wires, residual, accepted = pilot_a.wire_pixels(ink, lines, scores)
    pilot_a.write_json(destination / "05_hawp_filtered_segments.json", accepted)
    save(destination, "05_hawp_filtered_overlay.png", overlay(image, accepted))
    save(destination, "06_opencv_residual_pixels.png", 255 - residual)
    save(destination, "07_fused_wire_mask.png", 255 - wires)

    # Both pilots expand wire support by a pixel, then keep only genuine image ink.
    supported = cv2.bitwise_and(cv2.dilate(wires, np.ones((3, 3), np.uint8)), ink)
    save(destination, "08_supported_wire_mask.png", 255 - supported)
    if figure == "a":
        labels, nets, unmatched = pilot_a.connect_ports(wires, ink, ports)
    else:
        cues = pilot_b.crossing_candidates(supported, ink)
        labels = pilot_b.components(supported, cues)
        nets, unmatched = pilot_b.attach_ports(labels, ports)
        canvas = image.copy()
        for cue in cues:
            color = (40, 155, 20) if cue["kind"] == "junction" else (30, 65, 230)
            cv2.circle(canvas, tuple(cue["xy"]), 7, color, 1, cv2.LINE_AA)
        save(destination, "09_crossing_cues.png", canvas)
        pilot_a.write_json(destination / "09_crossing_cues.json", cues)

    save(destination, "10_wire_components.png", net_overlay(image, labels))
    np.save(destination / "10_wire_component_ids.npy", labels)
    pilot_a.visualize(image, residual, accepted, labels, nets, destination)
    (destination / "line_segments.png").rename(destination / "07_line_overlay.png")
    (destination / "connectivity.png").rename(destination / "11_port_connectivity.png")
    attachment = {port["id"]: None for port in ports}
    for component, members in nets.items():
        attachment.update({port["id"]: f"net_{component}" for port in members})
    pilot_a.write_json(destination / "11_port_to_net.json", attachment)
    graph = pilot_a.export_graph(nets, unmatched)
    pilot_a.write_json(destination / "12_directed_graph.json", graph)
    pilot_a.write_json(destination / "13_reference_edges.json", reference)
    evaluation = json.loads((source / "evaluation.json").read_text())
    prior_graph = json.loads((source / "directed_edges.json").read_text())
    for key in ("signal_edges", "nets", "unmatched_ports"):
        if graph[key] != prior_graph[key]:
            raise RuntimeError(f"Figure 1{figure} differs from the prior run in {key}")
    pilot_a.write_json(destination / "14_evaluation.json", evaluation)
    make_contact_sheet(destination)
    print(f"Figure 1{figure}: {len(raw)} raw, {len(accepted)} accepted, "
          f"{len(graph['signal_edges'])} verified directed edges")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    for figure in ("a", "b"):
        export_figure(figure, args.checkpoint)


if __name__ == "__main__":
    main()
