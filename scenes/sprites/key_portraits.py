"""Key the flat grey background out of the Flow dialogue portraits.
Background = pixels near the border colour that connect to the image edge.
Writes prototype/assets/dialog/<name>.png (RGBA, 1100 px tall)."""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "flow", "in", "sprites")
DST = os.path.join(ROOT, "prototype", "assets", "dialog")


def key(src, dst, height=1100):
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    border = np.concatenate([a[:8].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    d = np.linalg.norm(a - bg, axis=2)
    near = d < 30
    lab, n = ndimage.label(near)
    edge = set(np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1]]))) - {0}   # not the bottom: figure is cut there
    bgm = np.isin(lab, list(edge))
    alpha = (~bgm).astype(np.float32)
    alpha = ndimage.binary_opening(alpha > 0.5, iterations=2).astype(np.float32)
    # soft edge: ramp by colour distance in a thin band
    band = ndimage.binary_dilation(alpha > 0.5, iterations=3) & ~ndimage.binary_erosion(alpha > 0.5, iterations=3)
    alpha[band] = np.clip((d[band] - 10) / 30, 0, 1)
    A = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    out = im.convert("RGBA")
    out.putalpha(A)
    return out


def save_aligned(ims, dsts, height=1100):
    """One shared crop so the expressions swap without the figure jumping."""
    boxes = [i.getbbox() for i in ims]
    bb = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    for im, dst in zip(ims, dsts):
        out = im.crop(bb)
        out = out.resize((round(out.width * height / out.height), height), Image.LANCZOS)
        out.save(dst, optimize=True)
        print(dst, out.size)


if __name__ == "__main__":
    style = sys.argv[1] if len(sys.argv) > 1 else ""      # "" = painted, "ink" = inked cast
    dst = os.path.join(DST, style) if style else DST
    os.makedirs(dst, exist_ok=True)
    vs = ("neutral", "worried", "point")
    tag = f"_{style}" if style else ""
    save_aligned([key(os.path.join(SRC, f"bmc_otto{tag}_portrait_{v}.png"), None) for v in vs],
                 [os.path.join(dst, f"otto_{v}.png") for v in vs])
