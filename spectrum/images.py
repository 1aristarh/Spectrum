"""Phone photos: remove the plain white background so the phone sits cleanly on both the light and dark theme.

The source photos are JPEGs on white. We flood-fill the white that is connected to the picture's edge, so white parts
inside the phone (a white case, a bright screen) are kept. If the result looks wrong we keep the original picture.
"""
import io

import cv2
import numpy as np
from PIL import Image

TOLERANCE = 16  # how far from pure white a pixel may be and still count as background
MIN_BG, MAX_BG = 0.002, 0.97  # share that must be background: ~0 = no white at the edges (not a white backdrop), above max = failed
MAX_SIDE = 1000
PAD = 0.04


def _drop_specks(alpha, min_share=0.008):
    """Remove small disconnected bits (a watermark's letters, dust) so they do not stretch the crop."""
    n, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 8).astype(np.uint8), connectivity=8)
    if n <= 2:
        return alpha
    areas = stats[1:, cv2.CC_STAT_AREA]
    keep = np.zeros(n, bool)
    keep[1:] = areas >= areas.sum() * min_share
    return np.where(keep[labels], alpha, 0).astype(np.uint8)


def cutout(data):
    """Return (webp_bytes, removed_background) for a photo given as bytes."""
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    rgb = np.array(img)
    h, w = rgb.shape[:2]
    bgr = np.ascontiguousarray(rgb[:, :, ::-1])
    bg = np.zeros((h + 2, w + 2), np.uint8)
    flags = 4 | cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE | (255 << 8)
    tol = (TOLERANCE,) * 3
    seeds = [(x, y) for x in (0, w // 2, w - 1) for y in (0, h - 1)] + [(0, h // 2), (w - 1, h // 2)]
    for x, y in seeds:
        if bg[y + 1, x + 1] == 0 and bgr[y, x].min() >= 255 - TOLERANCE * 2:  # only start from near-white pixels
            cv2.floodFill(bgr.copy(), bg, (x, y), (255, 255, 255), tol, tol, flags)
    back = bg[1:-1, 1:-1] == 255
    share = back.mean()
    if not (MIN_BG <= share <= MAX_BG):
        out = io.BytesIO()
        img.save(out, "WEBP", quality=90)
        return out.getvalue(), False
    back = cv2.dilate(back.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)  # eat the light JPEG halo
    alpha = np.where(back, 0, 255).astype(np.uint8)
    alpha = _drop_specks(alpha)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)  # soft, anti-aliased edge
    rgba = np.dstack([rgb, alpha])
    ys, xs = np.where(alpha > 8)
    if len(xs) == 0:
        out = io.BytesIO()
        img.save(out, "WEBP", quality=90)
        return out.getvalue(), False
    pad_x, pad_y = int(w * PAD), int(h * PAD)
    box = (max(xs.min() - pad_x, 0), max(ys.min() - pad_y, 0), min(xs.max() + pad_x + 1, w), min(ys.max() + pad_y + 1, h))
    out = io.BytesIO()
    Image.fromarray(rgba, "RGBA").crop(box).save(out, "WEBP", quality=88, method=4)
    return out.getvalue(), True
