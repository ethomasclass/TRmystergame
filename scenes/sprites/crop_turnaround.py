"""Find the three figures in the Flow turnaround (front, side, back) and crop
each tight (hat top to shoe sole), so the 3D model can be painted from them.
Writes out/views/{front,side,back}.png.  Plain Python (PIL + numpy)."""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "flow", "in", "sprites", "bmc_detective_turnaround.png")
OUT = os.path.join(HERE, "out", "views")


def bleed_fill(rgb, mask, steps=60):
    """Spread the figure's own colours outward over the background, so a model
    slightly wider than the painting picks up coat or trouser paint, not grey."""
    col = rgb * mask[..., None]
    w = mask.astype(np.float32)

    def blur(x):
        acc = np.zeros_like(x)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                acc += np.roll(np.roll(x, dy, 0), dx, 1)
        return acc

    for _ in range(steps):
        cb = blur(col * w[..., None])
        wb = blur(w)
        grow = (w < 0.5) & (wb > 0.01)
        col[grow] = cb[grow] / wb[grow][:, None]
        w = np.where(grow, 1.0, w).astype(np.float32)
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))


def main(src=SRC, out=OUT, erode=5):
    erode = int(erode)
    OUT = out
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    bg = np.median(np.concatenate([a[:40, :].reshape(-1, 3), a[:, :40].reshape(-1, 3)]), axis=0)
    d = np.linalg.norm(a - bg, axis=2)
    m = d > 30
    from PIL import ImageFilter
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))) > 128
    # drop thin horizontal guide lines / long floor shadows: rows where the mask is a long thin run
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
    if len(runs) == 4:   # front, three-quarter, side, back: skip the three-quarter view
        runs = [runs[0], runs[2], runs[3]]
    os.makedirs(OUT, exist_ok=True)
    for name, (x0, x1) in zip(("front", "side", "back"), runs):
        sub = m[:, x0:x1]
        rows = np.where(sub.sum(1) > 4)[0]
        y0, y1 = rows.min(), rows.max()
        crop = a[y0:y1 + 1, x0:x1].copy()
        cm = m[y0:y1 + 1, x0:x1]
        # fill holes: pale parts inside the figure (a white waistcoat, a shirt front) are figure, not background
        from PIL import ImageDraw
        hm = Image.fromarray((np.pad(cm, 1) * 255).astype(np.uint8)).convert("L").copy()
        ImageDraw.floodfill(hm, (0, 0), 128)
        holes = (np.asarray(hm)[1:-1, 1:-1] != 128) & ~cm
        cm = cm | (holes & (d[y0:y1 + 1, x0:x1] > 12))   # only holes that are not background grey (a gap by a cane stays empty)
        if erode > 5:   # inked art: drop the black contour so the bleed carries the fill colour, not the ink
            cm = np.asarray(Image.fromarray((cm * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(erode | 1))) > 128
        bleed_fill(crop, cm).save(os.path.join(OUT, f"{name}.png"))
        print(name, x0, x1, y0, y1, "size", x1 - x0, y1 - y0)


if __name__ == "__main__":
    main(*sys.argv[1:])
