"""Frozen CPU routines from the project detector, COCO scorer and EXP02."""

import io
import itertools
from contextlib import redirect_stdout

import cv2
import numpy as np
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval

PROFILES = [
    {"threshold": method, "close": kernel, "min_area": min_area}
    for method, kernel in (("otsu", 1), ("otsu", 3), ("adaptive", 3))
    for min_area in (0.0007, 0.0015)
]


def iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    overlap_w = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    overlap_h = max(0, min(ay + ah, by + bh) - max(ay, by))
    overlap = overlap_w * overlap_h
    return overlap / (aw * ah + bw * bh - overlap)


def detect(gray, profile):
    original_h, original_w = gray.shape
    scale = min(1.0, 1024 / max(original_h, original_w))
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    h, w = gray.shape

    if profile["threshold"] == "otsu":
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    else:
        mask = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 41, 9
        )

    k = profile["close"]
    if k > 1:
        kernel = np.ones((k, k), dtype=np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for contour in contours:
        x, y, bw, bh = cv2.boundingRect(contour)
        if min(bw, bh) < 10 or max(bw / bh, bh / bw) > 14:
            continue
        area_fraction = bw * bh / (w * h)
        if not profile["min_area"] <= area_fraction <= 0.85:
            continue
        fill = cv2.contourArea(contour) / (bw * bh)
        if fill < 0.35:
            continue
        perimeter = cv2.arcLength(contour, True)
        vertices = len(cv2.approxPolyDP(contour, 0.025 * perimeter, True))
        if not 3 <= vertices <= 10:
            continue

        # Geometry gives COCO AP a ranking across candidate boxes.
        shape_score = 1.0 if vertices == 4 else 0.8
        size_score = min(1.0, area_fraction / 0.015)
        score = 0.65 * fill + 0.25 * shape_score + 0.10 * size_score
        sx, sy = original_w / w, original_h / h
        candidates.append((score, [x * sx, y * sy, bw * sx, bh * sy]))

    kept = []
    for score, box in sorted(candidates, key=lambda item: item[0], reverse=True):
        if all(iou(box, prior) < 0.85 for _, prior in kept):
            kept.append((score, box))
            if len(kept) == 100:
                break
    return kept


def score_predictions(annotation_file, predictions):
    with redirect_stdout(io.StringIO()):
        ground_truth = COCO(str(annotation_file))
        data = ground_truth.dataset
        data["info"] = data.get("info") or {}
        data["categories"] = [{"id": 1, "name": "block"}]

        image_ids = {
            image["id"]: index for index, image in enumerate(data["images"], start=1)
        }
        for image in data["images"]:
            image["id"] = image_ids[image["id"]]

        for index, annotation in enumerate(data["annotations"], start=1):
            annotation["id"] = index
            annotation["image_id"] = image_ids[annotation["image_id"]]
            annotation["category_id"] = 1
            annotation["iscrowd"] = int(annotation.get("iscrowd", 0))
            width, height = annotation["bbox"][2:4]
            if not (width > 0 and height > 0):
                raise ValueError(f"Invalid ground-truth box in {annotation_file}")
            annotation["area"] = width * height

        if not any(ann["iscrowd"] == 0 for ann in data["annotations"]):
            raise ValueError(f"No eligible ground-truth boxes in {annotation_file}")

        if not predictions:
            return {"ap50": 0.0, "ap50_95": 0.0, "ap75": 0.0}

        ground_truth.createIndex()
        detections = ground_truth.loadRes(
            [
                {
                    **prediction,
                    "image_id": image_ids[prediction["image_id"]],
                    "category_id": 1,
                }
                for prediction in predictions
            ]
        )
        scorer = COCOeval(ground_truth, detections, "bbox")
        scorer.params.catIds = [1]
        scorer.evaluate()
        scorer.accumulate()
        scorer.summarize()

    ap50_95, ap50, ap75 = map(float, scorer.stats[:3])
    if ap50 < 0 or ap50_95 < 0:
        raise RuntimeError(f"COCO returned invalid AP for {annotation_file}")
    return {"ap50": ap50, "ap50_95": ap50_95, "ap75": ap75}


def triangle(im, box):
    x, y, u, v = box
    w, h = u - x, v - y
    if min(w, h) < 8:
        return False
    crop = np.array(im.crop(tuple(map(round, box))).resize((100, 100)))
    lines = cv2.HoughLinesP(
        cv2.Canny(crop, 50, 150), 1, np.pi / 180, 18, minLineLength=30, maxLineGap=6
    )
    if lines is None:
        return False
    segments = [
        (a, b, c, d)
        for a, b, c, d in lines.reshape(-1, 4).tolist()
        if c - a >= 40 and 0.25 < abs((d - b) / (c - a)) < 1
    ]
    for (a, b, c, d), (e, f, g, h) in itertools.combinations(segments, 2):
        if (
            (d - b) * (h - f) < 0
            and abs(d - h) < 20
            and abs(b - f) > 45
            and min(c, g) > 65
        ):
            return True
    return False
