"""Detect wire segments, group them into nets, and attach ports from the filtered YOLOv6 handoff."""

import argparse
import collections
import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import cv2
import easyocr
import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def save_image(path, image):
    if not cv2.imwrite(str(path), image):
        raise OSError(f"Cannot save {path}")


def run_case(pilot, official, model, reader, device, params, image_path, annotation_path, destination):
    destination.mkdir(parents=True, exist_ok=True)
    annotation = json.loads(annotation_path.read_text())
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Cannot read {image_path}")
    masked = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    height, width = masked.shape
    blocks = annotation["blocks"]
    component_boxes = pilot.boxes([block["bbox_xyxy"] for block in blocks])
    component_boxes[:, [0, 2]] = component_boxes[:, [0, 2]].clip(0, width - 1)
    component_boxes[:, [1, 3]] = component_boxes[:, [1, 3]].clip(0, height - 1)
    for x0, y0, x1, y1 in np.rint(component_boxes).astype(int):
        masked[y0:y1 + 1, x0:x1 + 1] = 255
    save_image(destination / "01_masked.png", masked)

    regions = []
    for polygon, label, confidence in reader.readtext(masked):
        if confidence < params["ocr_conf"]:
            continue
        x, y = np.asarray(polygon).T
        pad = params["ocr_pad"]
        box = [max(0, int(x.min()) - pad), max(0, int(y.min()) - pad),
               min(width - 1, int(x.max()) + pad), min(height - 1, int(y.max()) + pad)]
        regions.append({"xyxy": box, "text": label, "confidence": float(confidence)})
    write_json(destination / "02_ocr_regions.json", regions)
    binary = official._binarize_local_mean(masked, blur_ksize=3)
    save_image(destination / "03_hawp_input.png", cv2.resize(binary, (512, 512)))

    cv2.setRNGSeed(42)
    raw, scores, _, filtered, lines = pilot.line_stage(
        official, model, device, binary, component_boxes,
        pilot.boxes([region["xyxy"] for region in regions]), params, destination,
    )
    write_json(destination / "04_hawp_candidates.json", {
        "segments": raw.tolist(), "scores": scores.tolist(),
    })
    write_json(destination / "05_filtered_segments.json", filtered.tolist())
    overlay = pilot.background(image)
    pilot.draw_lines(overlay, filtered)
    pilot.draw_lines(overlay, lines[len(filtered):], (20, 115, 235))
    save_image(destination / "06_combined_lines.png", overlay)

    candidates = pilot.geometry_candidates(binary, lines)
    if len(lines):
        node_ids, routed = pilot.route_and_group(
            official, lines, candidates, binary, component_boxes, params,
        )
    else:
        node_ids = np.empty(0, dtype=int)
        routed = {"junction": [], "jump": [], "diagonal_jump": []}
    write_json(destination / "07_crossings.json", {
        "source": "optimized_geometry_fallback",
        "candidates": dict(zip(
            ("junction", "explicit_jump", "implicit_jump", "diagonal_jump", "implicit_diagonal_jump"),
            (boxes.tolist() for boxes in candidates),
        )),
        "routed": routed,
    })

    ports = [dict(id=port["id"], xy=port["xy"], owner=block["id"])
             for block in blocks for port in block["ports"]]
    ports += [dict(id=port["id"], xy=port["xy"], owner=port["id"], label=port.get("label"))
              for port in annotation.get("external_ports", [])]
    attached, unmatched = pilot.attach_ports(official, lines, node_ids, ports)
    segments_by_node = collections.defaultdict(list)
    for index, (line, node_id) in enumerate(zip(lines, node_ids)):
        segments_by_node[int(node_id)].append({"id": index, "endpoints": line.tolist()})

    overlay = pilot.background(image)
    rng = np.random.default_rng(42)
    nets = []
    for node_id, segments in sorted(segments_by_node.items()):
        members = attached.get(node_id, [])
        nets.append({"id": f"net_{node_id}", "segments": segments, "ports": members})
        color = tuple(map(int, rng.integers(0, 185, 3))) if members else (175, 175, 175)
        pilot.draw_lines(overlay, np.asarray([seg["endpoints"] for seg in segments]), color)
        for port in members:
            cv2.circle(overlay, tuple(np.rint(port["xy"]).astype(int)), 4, color, -1)
    for port in ports:
        if port["id"] in unmatched:
            cv2.drawMarker(overlay, tuple(np.rint(port["xy"]).astype(int)), (0, 0, 230),
                           cv2.MARKER_TILTED_CROSS, 9, 2)
    for label, boxes in routed.items():
        color = (20, 145, 20) if label == "junction" else (30, 100, 220)
        for x0, y0, x1, y1 in np.rint(boxes).astype(int):
            cv2.rectangle(overlay, (x0, y0), (x1, y1), color, 1)
    save_image(destination / "08_connectivity.png", overlay)
    write_json(destination / "08_connectivity.json", {
        "image": image_path.name,
        "blocks": [{key: block[key] for key in ("id", "label", "bbox_xyxy", "parent_block_id")
                    if key in block} for block in blocks],
        "groups": annotation.get("groups", []),
        "nets": nets,
        "unmatched_ports": [port for port in ports if port["id"] in unmatched],
    })
    return {
        "blocks": len(blocks), "ports": len(ports),
        "matched_ports": len(ports) - len(unmatched),
        "nets": len(nets), "nets_with_ports": len(attached),
        "nets_with_multiple_ports": sum(len(members) >= 2 for members in attached.values()),
        "hawp_candidates": len(raw), "filtered_segments": len(filtered),
        "recovered_segments": len(lines) - len(filtered),
        "junctions": len(routed["junction"]), "jumps": len(routed["jump"]),
        "diagonal_jumps": len(routed["diagonal_jump"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--hawp", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()

    sys.path.insert(0, str(args.hawp.resolve()))
    spec = importlib.util.spec_from_file_location(
        "optimized_pilot", ROOT / "lib/rocktnet_optimized_pilot/run.py",
    )
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    package = args.repo.resolve() / "code/info-extraction-pipeline"
    official = pilot.load_file("official_step1", package / "step1_component_line_detection.py")
    official.HAWP_DIR = args.hawp.resolve()
    official.HAWP_CONFIG = official.HAWP_DIR / "hawp/ssl/config/hawpv3.yaml"
    official.HAWP_WEIGHTS = args.checkpoint.resolve()
    params = yaml.safe_load((package / "pipeline_config.yaml").read_text())["params"]

    handoff = args.project / "graph_handoff_1945861 2"
    variant = "predictions_filtered/yolov6"
    variants = {variant: handoff / variant}
    scope = json.loads((args.project / "test_scope.json").read_text())["included_image_ids"]
    images = [handoff / "images" / (stem + ".png") for stem in scope]

    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    device = torch.device("cpu")
    model = official.build_hawp(device)
    reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / "configuration.json", {
        "revisions": {
            name: subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
            for name, path in (("RoCktNet", args.repo), ("HAWP", args.hawp))
        },
        "checkpoint_sha256": hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
        "port_attachment_radius_px": 10,
        "versions": {"opencv": cv2.__version__, "torch": torch.__version__,
                     "easyocr": easyocr.__version__, "numpy": np.__version__},
        "parameters": params, "handoff": variant, "image_ids": scope,
    })
    rows = []
    for variant in variants:
        for image in images:
            destination = args.output / variant / image.stem
            row = run_case(pilot, official, model, reader, device, params, image,
                           variants[variant] / f"{image.stem}.json", destination)
            rows.append({"input_set": variant, "image": image.stem, **row})
            print(variant, image.stem, row, flush=True)
    with (args.output / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
