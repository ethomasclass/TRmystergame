"""Key Flow item paintings off a flat backdrop (sage by default), crop and save as transparent PNG.
python tools/key_items.py <painted.jpg> <out.png> [r g b]"""
import sys
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
src, out = sys.argv[1], sys.argv[2]
bg = np.array([int(v) for v in sys.argv[3:6]] if len(sys.argv) > 5 else None, dtype=float) if len(sys.argv) > 5 else None
im = np.asarray(Image.open(src).convert('RGB')).astype(float)
if bg is None:  # sample the border
    e = np.concatenate([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)])
    bg = np.median(e, axis=0)
d = np.sqrt(((im - bg) ** 2).sum(-1))
a = np.clip((d - 18) / 30, 0, 1)
A = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
a = np.asarray(A).astype(float) / 255
# remove green spill at the edges: pull pixels towards their own neutral where alpha is partial
g = im.copy(); spill = np.clip(g[..., 1] - np.maximum(g[..., 0], g[..., 2]), 0, None) * (1 - a)
g[..., 1] -= spill
# unmix the backdrop from partly transparent pixels
aa = np.maximum(a, 1e-3)[..., None]
g = np.where(a[..., None] > 0.02, np.clip((g - bg * (1 - aa)) / aa, 0, 255), 0)
# shadows on the backdrop (pixel ~ k * backdrop, k < 1): keep as a soft black shadow, not a green fringe
k = (im * bg).sum(-1) / (bg * bg).sum()
resid = np.sqrt(((im - k[..., None] * bg) ** 2).sum(-1))
sh = (resid < 14) & (k < 0.97) & (k > 0.45)
# only outside the object itself: object = solid pixels with their holes filled (flood the backdrop from the border)
solid = Image.fromarray((((a > 0.5) & ~sh) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
fl = solid.copy(); ImageDraw.floodfill(fl, (0, 0), 128)
inside = np.asarray(fl) != 128
sh &= ~inside
a = np.where(sh, np.clip((1 - k) * 0.9, 0, 0.6), a)
g = np.where(sh[..., None], 0, g)
rgba = np.dstack([g, a * 255]).astype(np.uint8)
o = Image.fromarray(rgba, 'RGBA'); bb = o.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
o = o.crop(bb); o.thumbnail((640, 640), Image.LANCZOS); o.save(out, optimize=True)
print(out, o.size, 'bg', bg.round())
