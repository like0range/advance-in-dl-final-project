"""Fixed geometry test for a circular summing junction."""

import cv2
import numpy as np


def summing(im, box):
    if box is None:
        return False
    x, y, u, v = box
    if not 0.72 < (u - x) / max(v - y, 1) < 1.39:
        return False
    arr = np.asarray(im.crop(box))
    if min(arr.shape) < 8:
        return False
    ink = cv2.threshold(
        cv2.resize(arr, (96, 96)), 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )[1]
    angle = np.arange(80) * np.pi / 40
    for c in range(40, 57, 4):
        for r in range(40, 57, 4):
            if not ink[r - 2 : r + 3, c - 2 : c + 3].any():
                continue
            rad = np.arange(32, 49)[:, None]
            ring = ink[
                np.clip(np.rint(r + rad * np.sin(angle)).astype(int), 0, 95),
                np.clip(np.rint(c + rad * np.cos(angle)).astype(int), 0, 95),
            ]
            if ring.max(0).mean() < 0.88:
                continue
            if max(ring[i : i + 6].max(0).mean() for i in range(12)) < 0.74:
                continue
            a = ink[r - 14 : r + 15, c - 14 : c + 15]
            if a[11:18].max(0).mean() < 0.88 or a[:, 11:18].max(1).mean() < 0.88:
                continue
            if a.mean() < 0.69:
                return True
    return False
