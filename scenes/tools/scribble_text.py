"""Turn readable fake words in Flow paintings into illegible handwriting.

Finds ink words (dark strokes against the local paper), lifts the ink out with inpainting,
and pens a cursive scrawl of the same size and colour in its place. Used on the hotel
register, the police ledger and Schrank's papers so only the words we mean can be read.
"""
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw


def ink_mask(rgb, drop=40, win=25):
    lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    bg = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (win, win)))
    ink = ((bg.astype(int) - lum) > drop).astype(np.uint8)
    # printed rules and column lines are not handwriting: take long straight runs out
    rules = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (60, 1))) | \
            cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 45)))
    return ink & (1 - cv2.dilate(rules, np.ones((3, 3), np.uint8)))


def words(ink, join=(15, 5)):
    d = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_RECT, join))
    n, lab, st, _ = cv2.connectedComponentsWithStats(d)
    return [tuple(st[i][:4]) for i in range(1, n)]


def scrawl(draw, x0, x1, base, xh, col, rnd, s):
    """A run of cursive humps with the odd tall or low loop: reads as hand, not as letters."""
    pts, x, ph = [], x0, rnd.uniform(0, 3)
    while x < x1:
        tall = rnd.random() < 0.16
        low = (not tall) and rnd.random() < 0.08
        w = rnd.uniform(0.45, 0.8) * xh
        h = xh * (rnd.uniform(1.9, 2.4) if tall else rnd.uniform(0.75, 1.05))
        for k in range(7):
            t = k / 6
            yy = base - h * np.sin(np.pi * t) ** (0.8 if tall else 1.2)
            if low and t > 0.5:
                yy = base + xh * 0.9 * np.sin(np.pi * (t - 0.5) * 2)
            pts.append(((x + w * t) * s, (yy + rnd.uniform(-0.4, 0.4)) * s))
        x += w * rnd.uniform(0.9, 1.25)
        if rnd.random() < 0.12 and x < x1 - xh * 2:   # gap between words
            draw.line(pts, fill=col, width=int(s * 1.9), joint="curve"); pts = []; x += xh * 0.9
    if len(pts) > 1:
        draw.line(pts, fill=col, width=int(s * 1.9), joint="curve")


def scribble(img, keep, seed=1, drop=40, join=(15, 5), min_w=18, min_h=7, max_h=60, stroke=1.0, log=None):
    """img: PIL image. keep(x, y, w, h) -> True to leave a word alone."""
    rgba = img.convert("RGBA"); rgb = np.asarray(rgba.convert("RGB")).copy()
    ink = ink_mask(rgb, drop)
    boxes = [b for b in words(ink, join) if b[2] >= min_w and min_h <= b[3] <= max_h and not keep(*b)]
    lift = np.zeros_like(ink)
    for (x, y, w, h) in boxes:
        lift[y:y + h, x:x + w] = ink[y:y + h, x:x + w]
    lift = cv2.dilate(lift, np.ones((3, 3), np.uint8))
    out = cv2.inpaint(rgb, lift * 255, 5, cv2.INPAINT_TELEA)
    rnd, S = random.Random(seed), 4
    H, W = out.shape[:2]
    layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); dr = ImageDraw.Draw(layer)
    for (x, y, w, h) in boxes:
        sel = ink[y:y + h, x:x + w].astype(bool)
        col = tuple(int(v) for v in np.median(rgb[y:y + h, x:x + w][sel], 0)) + (235,)
        rows = np.where(sel.sum(1) > 0)[0]
        prof = sel.sum(1); body = np.where(prof > prof.max() * 0.45)[0]   # the x-height band
        base = y + (body.max() if len(body) else rows.max()) + 1
        xh = max(3.0, (body.max() - body.min() + 1) * 0.9 if len(body) else h * 0.45)
        scrawl(dr, x + 2, x + w - 2, base, xh, col, rnd, S)
        if log is not None: log.append((x, y, w, h))
    pen = layer.resize((W, H), Image.LANCZOS)
    res = Image.fromarray(out).convert("RGBA"); res.alpha_composite(pen)
    res.putalpha(rgba.getchannel("A"))
    return res, boxes


def cursive(draw, x0, x1, base, xh, col, rnd, s=4, width=1.8, slant=0.3):
    """Joined, slanted, looping handwriting that never forms a letter you can read."""
    pts, t, x = [], 0.0, x0
    amp, loop, step = xh, 0.3, 0.05 * xh
    while x < x1:
        if t % (2 * np.pi) < 0.35:                      # new letter stroke: its height, loop and width
            r = rnd.random()
            amp = xh * (rnd.uniform(1.9, 2.4) if r < 0.2 else rnd.uniform(0.55, 0.75) if r < 0.3 else rnd.uniform(0.85, 1.05))
            loop = rnd.choice((0.5, 0.35, 0.05, -0.15, -0.15, 0.2))
            step = 0.05 * xh * rnd.uniform(0.7, 1.6)
        y = base - amp * (1 - np.cos(t)) / 2
        xx = x - loop * xh * np.sin(t) + slant * (base - y)
        pts.append((xx * s, y * s))
        t += 0.35; x += step
        if rnd.random() < 0.008 and x < x1 - 3 * xh and t % (2 * np.pi) > 5.6:    # lift the pen between words
            draw.line(pts, fill=col, width=int(s * width), joint="curve"); pts = []
            x += xh * 1.1; t = 0.0
    if len(pts) > 1:
        draw.line(pts, fill=col, width=int(s * width), joint="curve")


def redo_cells(img, cells, protect=None, seed=1, drop=25, xh=7.0, min_ink=40, width=1.8):
    """cells: (x0, y0, x1, y1, base). Lift the ink in each cell and pen a cursive scrawl.
    protect: bool array (H, W) of pixels never touched (a pen lying on the page)."""
    rgba = img.convert("RGBA"); rgb = np.asarray(rgba.convert("RGB")).copy()
    ink = ink_mask(rgb, drop)
    H, W = ink.shape
    prot = protect if protect is not None else np.zeros((H, W), bool)
    n, lab, st, cen = cv2.connectedComponentsWithStats(ink)
    lift = np.zeros_like(ink); jobs = []
    for (x0, y0, x1, y1, base) in cells:
        ids = [i for i in range(1, n) if x0 <= cen[i][0] < x1 and y0 <= cen[i][1] < y1 and st[i][3] < (y1 - y0) * 2.5]
        sub = np.isin(lab, ids) & ~prot if ids else np.zeros((H, W), bool)
        # tall, open chains of joined handwriting (not blots): take just the part inside this cell
        yi0, yi1 = int(round(y0)), int(round(y1))
        for i in range(1, n):
            x, y, w, h, area = st[i]
            if h >= (y1 - y0) * 2.5 and area < 0.4 * w * h and x < x1 and x + w > x0 and y < y1 and y + h > y0:
                part = np.zeros((H, W), bool); part[yi0:yi1, int(x0):int(x1)] = lab[yi0:yi1, int(x0):int(x1)] == i
                sub |= part & ~prot
        ys, xs = np.where(sub)
        if len(xs) < min_ink:
            continue
        lift |= sub.astype(np.uint8)
        col = tuple(int(v) for v in np.percentile(rgb[sub], 20, axis=0)) + (240,)
        jobs.append((xs.min(), xs.max(), base if base is not None else float(np.percentile(ys, 88)), col))
    for _ in ():
        sub = ink[y0:y1, x0:x1] * (~prot[y0:y1, x0:x1])
        if sub.sum() < min_ink:
            continue
        lift[y0:y1, x0:x1] |= sub.astype(np.uint8)
        cols = np.where(sub.sum(0) > 0)[0]
        sel = sub.astype(bool)
        col = tuple(int(v) for v in np.percentile(rgb[y0:y1, x0:x1][sel], 20, axis=0)) + (240,)
        jobs.append((x0 + cols.min(), x0 + cols.max(), base, col))
    lift = cv2.dilate(lift, np.ones((7, 7), np.uint8)) * (~prot)
    out = cv2.inpaint(rgb, (lift * 255).astype(np.uint8), 4, cv2.INPAINT_TELEA)
    rnd, S = random.Random(seed), 4
    layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); dr = ImageDraw.Draw(layer)
    for (a, b, base, col) in jobs:
        cursive(dr, a + 1, max(a + 3 * xh, b - 2), base, xh * rnd.uniform(0.9, 1.1), col, rnd, S, width)
    pen = np.asarray(layer.resize((W, H), Image.LANCZOS)).copy()
    pen[..., 3][prot] = 0
    res = Image.fromarray(out).convert("RGBA"); res.alpha_composite(Image.fromarray(pen))
    res.putalpha(rgba.getchannel("A"))
    return res, len(jobs)


def line_cells(img, cols, y0, y1, drop=16, min_gap=14, smooth=9):
    """Find the written lines in each column from the ink itself: cells run midway between lines."""
    ink = ink_mask(np.asarray(img.convert("RGB")), drop)
    cells = []
    for (a, b) in cols:
        prof = ink[int(y0):int(y1), a:b].sum(1).astype(float)
        prof = np.convolve(prof, np.ones(smooth) / smooth, "same")
        peaks = [i for i in range(1, len(prof) - 1) if prof[i] >= prof[i - 1] and prof[i] > prof[i + 1] and prof[i] > (b - a) * 0.04]
        keep = []
        for p in sorted(peaks, key=lambda i: -prof[i]):
            if all(abs(p - q) >= min_gap for q in keep):
                keep.append(p)
        keep.sort()
        for k, p in enumerate(keep):
            top = (keep[k - 1] + p) / 2 if k else p - 11
            bot = (p + keep[k + 1]) / 2 if k + 1 < len(keep) else p + 11
            cells.append((a, y0 + top, b, y0 + bot, None))
    return cells
