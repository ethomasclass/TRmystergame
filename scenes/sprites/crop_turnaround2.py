"""Turnaround crop, v2 (for the projection repair).

Differences from crop_turnaround.py:
  * the background is flood-filled from the image border, so pale clothes enclosed by the ink line
    (a white blouse or shirt on the light grey ground) stay figure instead of being smeared over;
  * outside the figure, each row is filled with the figure's own nearest edge colour (left of the
    figure with its left edge colour, right with its right edge colour), never diagonal smears;
  * writes <view>_fit.json: per height band, the left and right edge of the painted figure, so the
    projection can conform the model's silhouette to the painting band by band.

  python crop_turnaround2.py <turnaround.png> <out_dir>
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BANDS = 240
# per character, per view: (x0, x1, y0, y1 as fractions, darkness threshold[, body column x0, x1]) of a held prop to paint out
HELD = {'taft': {'front': (0.78, 1.0, 0.54, 0.75, 255, 0.0, 0.84), 'side': ('clone', 0.0, 0.62, 0.56, 0.73), 'back': (0.0, 0.25, 0.54, 0.75, 255, 0.12, 1.0)}}


def figure_mask(a):
    bg = np.median(np.concatenate([a[:40, :].reshape(-1, 3), a[:, :40].reshape(-1, 3), a[:, -40:].reshape(-1, 3)]), axis=0)
    near = np.linalg.norm(a - bg, axis=2) < 26
    H, W = near.shape
    pad = Image.new("L", (W + 2, H + 2), 255)
    pad.paste(Image.fromarray((near * 255).astype(np.uint8)), (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    bgm = np.asarray(pad)[1:-1, 1:-1] == 128
    # enclosed pockets of plain background (between a cane and the coat, between the legs): background too,
    # but only big, very background-like ones, so a white shirt or waistcoat stays figure
    from scipy import ndimage
    dd = np.linalg.norm(a - bg, axis=2)
    lab, n = ndimage.label(near & ~bgm)
    if n:
        idx = np.arange(1, n + 1)
        area = ndimage.sum(np.ones_like(dd), lab, idx)
        mean = ndimage.mean(dd, lab, idx)
        drop = idx[(area > 150) & (mean < 12)]
        bgm |= np.isin(lab, drop)
    fig = ~bgm
    fig = np.asarray(Image.fromarray((fig * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))) > 128
    return fig


def row_fill(crop, m):
    out = crop.copy()
    H, W, _ = crop.shape
    last = None
    for y in range(H):
        xs = np.where(m[y])[0]
        if len(xs) == 0:
            if last is not None:
                out[y] = last
            continue
        l, r = xs.min(), xs.max()
        lc = crop[y, min(l + 3, r)]
        rc = crop[y, max(r - 3, l)]
        out[y, :l] = lc
        out[y, r + 1:] = rc
        # gaps inside the row (between legs, arm and body): carry the nearer side's colour
        inside = ~m[y, l:r + 1]
        if inside.any():
            seg = out[y, l:r + 1]
            i = 0
            while i < len(seg):   # each gap takes the colour of the nearer of its two sides
                if inside[i]:
                    j = i
                    while j < len(seg) and inside[j]:
                        j += 1
                    lcol, rcol = seg[i - 1].copy(), seg[min(j, len(seg) - 1)].copy()
                    mid = (i + j) // 2
                    seg[i:mid], seg[mid:j] = lcol, rcol
                    i = j
                else:
                    i += 1
        last = out[y].copy()
    # soles: the painting's last rows are the floor line and shadow; repeat the shoe upper over them
    n = max(3, int(H * 0.02))
    out[H - n:] = out[H - n - 1]
    return out


def main(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    m = figure_mask(a)
    # the floor line: drop rows near the bottom where the mask is a long thin run
    cols = m.sum(0) > 6
    runs, start = [], None
    for x, c in enumerate(list(cols) + [False]):
        if c and start is None:
            start = x
        elif not c and start is not None:
            if x - start > 60:
                runs.append((start, x))
            start = None
    runs = sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:4]
    runs.sort()
    if len(runs) == 4:
        runs = [runs[0], runs[2], runs[3]]
    while len(runs) < 3:   # two figures touching: split the widest run at its thinnest column (middle third)
        w = max(runs, key=lambda r: r[1] - r[0]); x0, x1 = w; t = (x1 - x0) // 3
        cut = x0 + t + int(np.argmin(m[:, x0 + t:x1 - t].sum(0)))
        runs.remove(w); runs += [(x0, cut), (cut, x1)]; runs.sort()
    for name, (x0, x1) in zip(("front", "side", "back"), runs):
        sub = m[:, x0:x1]
        rows = np.where(sub.sum(1) > 4)[0]
        y0, y1 = rows.min(), rows.max()
        crop = a[y0:y1 + 1, x0:x1]
        cm = sub[y0:y1 + 1]
        # drop thin props held away from the body (a cane, a pencil): they were being wrapped round a leg
        k = max(5, int(round(cm.shape[0] / 110)) | 1)
        cm = np.asarray(Image.fromarray((cm * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))) > 128
        box = HELD.get(os.path.basename(os.path.normpath(outdir)), {}).get(name)
        if box and box[0] == 'clone':   # a held prop over the leg: clone the trouser paint from just below it
            H0, W0 = cm.shape
            x0, x1, ya, yb = int(box[1] * W0), int(box[2] * W0), int(box[3] * H0), int(box[4] * H0)
            crop = crop.copy(); hgt = yb - ya
            crop[ya:yb, x0:x1] = crop[yb:yb + hgt, x0:x1]; cm = cm.copy(); cm[ya:yb, x0:x1] = cm[yb:yb + hgt, x0:x1]
            box = None
        if box:   # an object held at the side (Taft's top hat): drop its dark pixels so the fill carries trouser/coat paint
            H0, W0 = cm.shape
            x0, x1, ya, yb = int(box[0] * W0), int(box[1] * W0), int(box[2] * H0), int(box[3] * H0)
            lum = crop[ya:yb, x0:x1].mean(axis=2)
            sub2 = cm[ya:yb, x0:x1].copy(); sub2[lum < box[4]] = False; cm = cm.copy(); cm[ya:yb, x0:x1] = sub2
            if len(box) > 5:   # and anything outside the body's own column there
                cm[ya:yb, :int(box[5] * W0)] = False; cm[ya:yb, int(box[6] * W0):] = False
        Image.fromarray(np.clip(row_fill(crop, cm), 0, 255).astype(np.uint8)).save(os.path.join(outdir, f"{name}.png"))
        Image.fromarray((cm * 255).astype(np.uint8)).save(os.path.join(outdir, f"{name}_mask.png"))
        H, W = cm.shape
        fit = []
        for b in range(BANDS):   # band 0 = soles, band BANDS-1 = hat top (v runs bottom to top)
            yb = H - 1 - int((b + 0.5) / BANDS * H)
            ys = slice(max(0, yb - 2), min(H, yb + 3))
            xs = np.where(cm[ys].any(0))[0]
            fit.append([float(xs.min()) / W, float(xs.max() + 1) / W] if len(xs) else None)
        json.dump(fit, open(os.path.join(outdir, f"{name}_fit.json"), "w"))
        print(name, "size", W, H)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
