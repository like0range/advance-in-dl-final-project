"""Provide shared wire extraction, net grouping, and port attachment routines, plus Figure 1 development experiments."""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
import yaml


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "rocktnet_figure1a"))
import run as pilot_a


def load_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pilot_b = load_file("figure1b", ROOT.parent / "rocktnet_figure1b/run.py")
diagnostics = load_file("diagnostics", ROOT.parent / "rocktnet_intermediates/export.py")


def line_array(lines):
    return np.asarray(lines, dtype=np.float32).reshape(-1, 2, 2)


def boxes(rows):
    return np.asarray(rows, dtype=np.float32).reshape(-1, 4)


def read_ocr(path):
    regions = []
    for row in path.read_text().splitlines()[1:]:
        x0, y0, x1, y1, score, text = row.split(maxsplit=5)
        regions.append({"xyxy": [int(x0), int(y0), int(x1), int(y1)],
                        "confidence": float(score), "text": text})
    return regions


def draw_lines(image, lines, color=(220, 95, 15)):
    for line in np.rint(lines).astype(int):
        cv2.line(image, tuple(line[0]), tuple(line[1]), color, 1, cv2.LINE_AA)


def background(image):
    return cv2.addWeighted(image, 0.35, np.full_like(image, 255), 0.65, 0)


def route_and_group(official, lines, candidates, binary, component_boxes, params):
    junction, jump, diagonal = official._route_jj_detections(
        lines, *candidates,
        implicit_min_extend_px=params["implicit_jump_min_extend_px"],
        explicit_min_extend_px=params["explicit_jump_min_extend_px"],
        comp_bboxes=component_boxes,
        comp_adjacent_px=params["jump_edge_component_adjacent_px"],
    )
    # All lines participate. Functional diagram ports are attached afterward.
    node_ids = official._group_lines_into_nodes_by_anchor_union_find(
        lines, np.arange(len(lines)),
        node_union_dist=params["node_union_dist"],
        junction_bboxes=junction, jump_bboxes=jump, x_jump_bboxes=diagonal,
        im_bin=binary, comp_bboxes=component_boxes,
        perp_tol_deg=params["perp_tol_deg"], bbox_pad=params["jj_bbox_pad"],
        crossover_probe_dist=params["crossover_probe_dist"],
        crossover_probe_tol=params["crossover_probe_tol"],
        crossover_min_line_len=params["crossover_min_line_len"],
        pixel_bridge_dist=params["node_pixel_bridge_dist"],
        pixel_bridge_fill_frac=params["node_pixel_bridge_fill"],
        pixel_bridge_radius=params["node_pixel_bridge_radius"],
        jump_parallel_tol_deg=params["jump_parallel_tol"],
    )
    attach_internal_arch_fragments(official, lines, node_ids, binary, candidates[1], jump)
    return node_ids, {
        "junction": junction.tolist(), "jump": jump.tolist(), "diagonal_jump": diagonal.tolist()
    }


def attach_internal_arch_fragments(official, lines, node_ids, binary, explicit_boxes, routed_jumps):
    """Label internal arch pieces only when both routed shoulders agree."""
    if len(explicit_boxes) == 0:
        return
    _, labels = cv2.connectedComponents(np.uint8(binary == 0), connectivity=8)

    def raster_component(line):
        x, y = np.rint(line.mean(axis=0)).astype(int)
        if 0 <= y < labels.shape[0] and 0 <= x < labels.shape[1]:
            if labels[y, x]:
                return labels[y, x]
            local = labels[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
            present = np.unique(local[local > 0])
            if len(present) == 1:
                return present[0]
        return 0

    for box in explicit_boxes:
        if not any(np.array_equal(box, routed) for routed in routed_jumps):
            continue
        left, top, right, bottom = box
        support = {}
        for side, x in (("left", left), ("right", right)):
            for index, line in enumerate(lines):
                if official._segments_intersect(*line, (x, top), (x, bottom)):
                    component = raster_component(line)
                    if component:
                        support.setdefault((int(component), int(node_ids[index])), set()).add(side)
        agreed = [pair for pair, sides in support.items() if len(sides) == 2]
        if len(agreed) != 1:
            continue
        component, node_id = agreed[0]
        for index, line in enumerate(lines):
            if (np.all((left < line[:, 0]) & (line[:, 0] < right)) and
                    np.all((top < line[:, 1]) & (line[:, 1] < bottom)) and
                    raster_component(line) == component):
                node_ids[index] = node_id


def attach_ports(official, lines, node_ids, ports, radius=10):
    nets, unmatched = {}, []
    support = {}
    for line, node_id in zip(lines, node_ids):
        support[node_id] = support.get(node_id, 0) + np.linalg.norm(line[1] - line[0])
    for port in ports:
        point = np.asarray(port["xy"], dtype=np.float32)
        distances = [official._point_segment_closest(point, *line)[0] for line in lines]
        if not distances or min(distances) > radius:
            unmatched.append(port["id"])
            continue
        closest = int(np.argmin(distances))
        if port["owner"] == port["id"]:
            # External terminal rims can be closer than the wire they touch.
            margin = min(radius, distances[closest] + 2)
            near = [index for index, distance in enumerate(distances) if distance <= margin]
            closest = max(near, key=lambda index: (support[node_ids[index]], -distances[index]))
        nets.setdefault(int(node_ids[closest]), []).append(port)
    return nets, unmatched


def explicit_bridge_boxes(binary, lines):
    """Propose a bridge where an isolated arch spans a broken vertical wire."""
    vertical = []
    for line in lines:
        top, bottom = sorted(line, key=lambda point: point[1])
        if bottom[1] - top[1] >= 10 and abs(bottom[0] - top[0]) <= 2:
            vertical.append((top, bottom))

    ink = np.uint8(binary == 0)
    _, labels = cv2.connectedComponents(ink, connectivity=8)
    height, width = binary.shape
    proposed = []
    for _, upper_end in vertical:
        for lower_start, _ in vertical:
            gap = lower_start[1] - upper_end[1]
            if not 6 <= gap <= 25 or abs(upper_end[0] - lower_start[0]) > 2:
                continue
            x, upper_y = np.rint(upper_end).astype(int)
            lower_x, lower_y = np.rint(lower_start).astype(int)
            if not (14 <= x < width - 14 and 4 <= upper_y < lower_y < height - 4):
                continue
            wire_ids = {labels[upper_y, x], labels[lower_y, lower_x]}
            for row in range(upper_y + 4, lower_y):
                shoulder_id = labels[row, x - 11]
                if not shoulder_id or shoulder_id in wire_ids or labels[row, x + 11] != shoulder_id:
                    continue
                if labels[row, x] == shoulder_id:
                    continue
                if not np.any(labels[max(upper_y + 1, row - 10):row - 2, x] == shoulder_id):
                    continue
                candidate = [x - 13, upper_y - 3, x + 13, lower_y + 3]
                if not any(abs(x - (old[0] + old[2]) / 2) <= 6 and
                           abs(upper_y - old[1] - 3) <= 6 for old in proposed):
                    proposed.append(candidate)
                break
    return proposed


def geometry_candidates(binary, lines):
    ink = 255 - binary
    cues = pilot_b.crossing_candidates(ink, ink)
    junction, implicit = [], []
    for cue in cues:
        x, y = cue["xy"]
        if cue["kind"] == "junction":
            junction.append([x - 3, y - 3, x + 3, y + 3])
        else:
            # Cover the endpoint gap so the four edge probes can see the arms.
            implicit.append([x - 7, y - 7, x + 7, y + 7])
    return tuple(map(boxes, (junction, explicit_bridge_boxes(binary, lines), implicit, [], [])))


def isolated_polarity_marks(binary, ports, text_boxes):
    """Find detached short dashes and plus glyphs beside a horizontal stroke."""
    ink = np.uint8(binary == 0)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    removed = []
    port_xy = np.asarray([port["xy"] for port in ports])
    for label, (x, y, width, height, area) in enumerate(stats[1:], start=1):
        if not (6 <= width <= 14 and 1 <= height <= 14 and 8 <= area <= 80):
            continue
        stroke = labels[y:y + height, x:x + width] == label
        row_fill = stroke.sum(axis=1).max() / width
        col_fill = stroke.sum(axis=0).max() / height
        dash = width >= 3 * height and row_fill >= 0.65
        plus = 0.65 <= width / height <= 1.5 and row_fill >= 0.7 and col_fill >= 0.7
        if not (dash or plus) or x < 16:
            continue
        center = np.array([x + width / 2, y + height / 2])
        if any(left <= center[0] <= right and top <= center[1] <= bottom
               for left, top, right, bottom in text_boxes):
            continue
        if np.min(np.linalg.norm(port_xy - center, axis=1)) <= 12:
            continue
        cy = int(center[1])
        nearby = ink[max(0, cy - 2):cy + 3, x - 16:x - 2]
        if np.max(nearby.sum(axis=1)) < 7:
            continue
        removed.append([int(x - 1), int(y - 1), int(x + width), int(y + height)])
    return removed


def line_stage(official, model, device, binary, component_boxes, text_boxes, params, destination):
    raw, scores = official.run_hawp_on_image(model, binary, device)
    scored = raw[scores >= params["combined_hawp_threshold"]]
    minimum = params["min_line_length"]
    clipped = official._clip_lines_outside_bboxes(scored, component_boxes, min_len=minimum)
    # Upstream excludes text boxes during residual recovery only. Apply the
    # same upstream segment clipper to OCR boxes before residual recovery too.
    clipped = official._clip_lines_outside_bboxes(clipped, text_boxes, min_len=minimum)
    filtered = official._drop_lines_on_whitespace(
        clipped, binary, white_threshold=params["whitespace_threshold"],
        fraction=params["whitespace_fraction"], min_len=minimum,
    )
    final = official._add_black_pixel_lines(
        filtered, binary, comp_bboxes=component_boxes, text_bboxes=text_boxes,
        min_len=minimum, component_pad=0, text_pad=params["text_distance"],
        close_kernel_size=3, hough_threshold=8, hough_max_gap=6,
        keep_line_len=params["text_keep_line_len"], black_bridge_len=params["black_bridge_len"],
        debug_path=destination / "06_residual_source_mask.png",
    )
    return raw, scores, scored, filtered, final


def audit_text_and_short_wires(destination, image, scored, filtered, final, text_boxes):
    # These regions are evaluation annotations only and never enter inference.
    regions = {
        "inverting_input": (46, 68, 138, 110),
        "non_inverting_input": (17, 325, 154, 367),
        "output": (565, 211, 632, 229),
        "standalone_minus": (181, 120, 194, 126),
        "standalone_plus": (182, 309, 195, 322),
    }
    old_file = ROOT.parent / "rocktnet_intermediates/figure1a/05_hawp_filtered_segments.json"
    previous = line_array([row["xyxy"] for row in json.loads(old_file.read_text())])

    def raster(lines):
        canvas = np.zeros(image.shape[:2], np.uint8)
        for line in np.rint(lines).astype(int):
            cv2.line(canvas, tuple(line[0]), tuple(line[1]), 255, 1)
        return canvas

    rasters = {name: raster(lines) for name, lines in
               (("previous_filtered", previous), ("raw_at_threshold", scored),
                ("official_filtered", filtered), ("after_residual", final))}
    audit = {}
    for name, (x0, y0, x1, y1) in regions.items():
        center_x, center_y = (x0 + x1) / 2, (y0 + y1) / 2
        audit[name] = {
            "bbox_xyxy": [x0, y0, x1, y1],
            "center_in_ocr_box": any(a <= center_x <= c and b <= center_y <= d
                                     for a, b, c, d in text_boxes),
            "rendered_candidate_pixels": {
                stage: int(np.count_nonzero(canvas[y0:y1 + 1, x0:x1 + 1]))
                for stage, canvas in rasters.items()
            },
        }
    short_wires = {}
    for name, (left, right) in {"B1_to_B2": (276, 282), "B2_to_B3": (374, 381)}.items():
        short_wires[name] = {
            "probe_xyxy": [left, 218, right, 220],
            "covered_probe_columns": {
                stage: int(np.count_nonzero(np.any(canvas[218:221, left:right + 1], axis=0)))
                for stage, canvas in rasters.items()
            },
            "probe_width": right - left + 1,
        }
    pilot_a.write_json(destination / "08_text_and_short_wire_audit.json", {
        "text_regions": audit, "real_short_wires": short_wires
    })


def verify_node_cases(official, params):
    # Exact segments and hand-supplied cues isolate routing from detector recall.
    left = [[12, 45], [46, 45]]
    right = [[54, 45], [91, 45]]
    top = [[50, 8], [50, 33]]
    bottom = [[50, 53], [50, 81]]
    cue = [40, 28, 60, 58]
    straight = [left, right, [[50, 8], [50, 42]], [[50, 48], [50, 81]]]
    bend = [left, [[46, 45], [46, 81]]]
    arch = [
        [[12, 45], [42, 45]], [[42, 45], [47, 39]], [[47, 39], [53, 39]],
        [[53, 39], [58, 45]], [[58, 45], [91, 45]], top, bottom,
    ]
    cases = (
        ("L_bend", bend, ([], [cue], [], [], [])),
        ("solid_junction", straight, ([cue], [], [], [], [])),
        ("unmarked_crossing", straight, ([], [], [cue], [], [])),
        ("explicit_bridge", arch, ([], [cue], [], [], [])),
    )
    report = {}
    for name, segments, supplied in cases:
        lines = line_array(segments)
        binary = np.full((90, 104), 255, np.uint8)
        for line in lines.astype(int):
            cv2.line(binary, tuple(line[0]), tuple(line[1]), 0, 1)
        if name == "solid_junction":
            cv2.circle(binary, (50, 45), 4, 0, -1)
        if name == "unmarked_crossing":
            cv2.line(binary, (46, 45), (54, 45), 0, 1)
            cv2.line(binary, (50, 42), (50, 48), 0, 1)
        image = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
        rows = {}
        for mode, candidates in (
            ("supplied_cues", tuple(map(boxes, supplied))),
            ("optimized_geometry", geometry_candidates(binary, lines)),
        ):
            ids, routed = route_and_group(official, lines, candidates, binary, boxes([]), params)
            if name == "L_bend":
                passed = len(set(ids)) == 1 and not routed["jump"]
            elif name == "solid_junction":
                passed = len(set(ids)) == 1
            else:
                horizontal_end = 4 if name == "explicit_bridge" else 1
                passed = ids[0] == ids[horizontal_end] != ids[-1] and ids[-2] == ids[-1]
            rows[mode] = {"port_connectivity_pass": bool(passed),
                          "node_ids": ids.tolist(), "routed": routed}
            if name == "explicit_bridge":
                rows[mode]["all_arch_segments_in_same_node"] = len(set(ids[:5])) == 1
        diagnostics.save(ROOT, f"fixture_{name}.png", image)
        report[name] = rows
    pilot_a.write_json(ROOT / "crossing_fixtures.json", report)



def run_figure(figure, official, model, device, params, weight_status):
    source = ROOT.parent / f"rocktnet_figure1{figure}"
    stem = f"figure1{figure}"
    destination = ROOT / stem
    destination.mkdir(exist_ok=True)
    annotations = json.loads((source / "ports.json").read_text())
    image = cv2.imread(str(source / f"{stem}.jpg"))
    ports = [dict(port, owner=block["id"]) for block in annotations["blocks"]
             for port in block["ports"]]
    ports.extend(dict(port, owner=port["id"]) for port in annotations["external_ports"])
    if figure == "a":
        # Preserve the previous block and orange presentation-outline masks.
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        keep = (gray < 65) | ((gray < 240) & (np.ptp(image, axis=2) < 45))
        masked = np.where(keep, gray, 255).astype(np.uint8)
        component_boxes = boxes([block["bbox_xyxy"] for block in annotations["blocks"]])
        for x0, y0, x1, y1 in component_boxes.astype(int):
            masked[y0:y1 + 1, x0:x1 + 1] = 255
    else:
        # Polygon clipping is already represented in the raster mask.
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        masked = np.full_like(gray, 255)
        x0, y0, x1, y1 = annotations["clip_xyxy"]
        masked[y0:y1 + 1, x0:x1 + 1] = gray[y0:y1 + 1, x0:x1 + 1]
        for block in annotations["blocks"]:
            cv2.fillPoly(masked, [np.asarray(block["polygon"], dtype=np.int32)], 255)
        component_boxes = boxes([])

    masked_path = destination / f"{stem}.png"
    diagnostics.save(destination, masked_path.name, masked)
    diagnostics.save(destination, "01_manual_annotations.png",
                     diagnostics.annotation_overlay(image, annotations, ports))
    official.MASKED_DIR = destination
    official.MASKED_NOTEXT_DIR = destination / "ocr"
    official.run_ocr_text_removal(device, pad=params["ocr_pad"], conf_thresh=params["ocr_conf"],
                                  force=True, stems=[stem])
    ocr_regions = read_ocr(destination / "ocr" / "_text_bboxes" / f"{stem}.txt")
    pilot_a.write_json(destination / "02_ocr_regions.json", ocr_regions)
    text_boxes = boxes([region["xyxy"] for region in ocr_regions])
    ocr_overlay = image.copy()
    for x0, y0, x1, y1 in text_boxes.astype(int):
        cv2.rectangle(ocr_overlay, (x0, y0), (x1, y1), (165, 40, 160), 1)
    diagnostics.save(destination, "02_ocr_regions.png", ocr_overlay)
    binary = official._binarize_local_mean(masked, blur_ksize=1 if figure == "a" else 3)
    ignored_marks = []
    if figure == "a":
        binary[masked >= 145] = 255
        ignored_marks = isolated_polarity_marks(binary, ports, text_boxes)
        pilot_a.write_json(destination / "02_removed_polarity_marks.json", ignored_marks)
        # Remove the one-pixel border at the outside of the annotated component.
        component_boxes = component_boxes + np.array([-1, -1, 1, 1], dtype=np.float32)
    diagnostics.save(destination, "03_hawp_input_512.png", cv2.resize(binary, (512, 512)))

    raw, scores, scored, filtered, final = line_stage(
        official, model, device, binary, component_boxes,
        boxes([*text_boxes, *ignored_marks]), params, destination
    )
    for name, lines in (("04_hawp_raw_overlay", scored), ("05_hawp_filtered_overlay", filtered)):
        overlay = background(image)
        draw_lines(overlay, lines)
        diagnostics.save(destination, name + ".png", overlay)
    pilot_a.write_json(destination / "04_hawp_raw_predictions.json", [
        {"xyxy": line.ravel().tolist(), "confidence": float(score)}
        for line, score in zip(raw, scores)
    ])
    pilot_a.write_json(destination / "05_hawp_filtered_segments.json", filtered.tolist())
    overlay = background(image)
    draw_lines(overlay, filtered)
    draw_lines(overlay, final[len(filtered):], (20, 115, 235))
    diagnostics.save(destination, "06_residual_and_filtered.png", overlay)
    pilot_a.write_json(destination / "06_combined_lines.json", final.tolist())

    if figure == "a":
        audit_text_and_short_wires(destination, image, scored, filtered, final, text_boxes)

    candidates = official._detect_junctions_and_jumps(masked_path, conf=params["jj_conf"],
                                                       device=str(device))
    candidate_source = "official_yolo"
    if not any(weight_status.values()):
        candidates = geometry_candidates(binary, final)
        candidate_source = "optimized_geometry_fallback"
    node_ids, routed = route_and_group(official, final, candidates, binary, component_boxes, params)
    cue_img = image.copy()
    for name, rows in routed.items():
        for x0, y0, x1, y1 in np.asarray(rows).reshape(-1, 4).astype(int):
            cv2.rectangle(cue_img, (x0, y0), (x1, y1),
                          (40, 155, 20) if name == "junction" else (30, 65, 230), 1)
    diagnostics.save(destination, "09_routed_cues.png", cue_img)
    pilot_a.write_json(destination / "09_crossings.json", {
        "source": candidate_source,
        "classes": dict(zip(("junction", "explicit_jump", "implicit_jump", "diagonal_jump",
                              "implicit_diagonal_jump"), (array.tolist() for array in candidates))),
        "routed": routed,
    })
    nets, unmatched = attach_ports(official, final, node_ids, ports)
    graph = pilot_a.export_graph(nets, unmatched)
    pilot_a.write_json(destination / "11_directed_graph.json", graph)
    pilot_a.write_json(destination / "10_line_nodes.json", [
        {"line": line.tolist(), "node_id": int(node_id)} for line, node_id in zip(final, node_ids)
    ])
    overlay = background(image)
    colorizer = np.random.default_rng(42)
    for node_id, members in nets.items():
        color = tuple(map(int, colorizer.integers(0, 200, 3)))
        if any(port["id"] == "VEE" for port in members):
            color = (223, 92, 0)
        draw_lines(overlay, final[node_ids == node_id], color)
        for port in members:
            cv2.circle(overlay, tuple(port["xy"]), 3, color, -1)
    diagnostics.save(destination, "11_connectivity.png", overlay)
    expected = {tuple(edge) for edge in json.loads((source / "reference_edges.json").read_text())}
    keys = ("from", "to") if figure == "a" else ("src_port", "dst_port")
    predicted = {tuple(edge[key] for key in keys) for edge in graph["signal_edges"]}
    tp = len(expected & predicted)
    report = {
        "raw_hawp_segments": len(raw), "score_kept": len(scored), "filtered_segments": len(filtered),
        "residual_added": len(final) - len(filtered), "tp": tp, "fp": len(predicted - expected),
        "fn": len(expected - predicted), "directed_edge_f1": 2 * tp / (len(predicted) + len(expected)),
        "exact_edge_set_match": predicted == expected,
        "missing_edges": sorted(expected - predicted), "extra_edges": sorted(predicted - expected),
        "unmatched_ports": unmatched, "cue_source": candidate_source,
    }
    pilot_a.write_json(destination / "12_evaluation.json", report)
    print(stem, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--hawp", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    args = parser.parse_args()
    package = args.repo / "code/info-extraction-pipeline"
    official = load_file("official_step1", package / "step1_component_line_detection.py")
    config = yaml.safe_load((package / "pipeline_config.yaml").read_text())
    official.HAWP_DIR = args.hawp
    official.HAWP_CONFIG = args.hawp / "hawp/ssl/config/hawpv3.yaml"
    official.HAWP_WEIGHTS = args.checkpoint
    official.JJ_YOLO_WEIGHTS = package / config["paths"]["junction_jump_weights"]
    official.JJ_YOLO_WEIGHTS_2CLS = package / config["paths"]["junction_jump_weights_2cls"]
    weight_status = {
        name: path.is_file() for name, path in
        (("five_class", official.JJ_YOLO_WEIGHTS), ("two_class", official.JJ_YOLO_WEIGHTS_2CLS))
    }
    pilot_a.write_json(ROOT / "checkpoint_status.json", weight_status)
    torch.set_num_threads(4)
    device = torch.device("cpu")
    model = official.build_hawp(device)
    for figure in ("a", "b"):
        run_figure(figure, official, model, device, config["params"], weight_status)
    verify_node_cases(official, config["params"])


if __name__ == "__main__":
    main()
