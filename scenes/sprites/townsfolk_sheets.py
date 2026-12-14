"""Background townsfolk: cut the three-quarter view out of each painted turnaround (light grey ground),
key out the grey and the ground line, and lay out a small idle sheet (8 breathing frames, 2 facings)
in the same 208px frame as the ink sheets.  Usage: python townsfolk_sheets.py <src_dir> <out_dir>"""
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FRAME, ANCHOR = 208, (104, 194)
HEIGHT = {"newsboy": 132}          # boys are smaller; adults default
ADULT = 156

def key(im):
    a = np.asarray(im.convert("RGB")).astype(int)
    H, W, _ = a.shape
    bg = np.median(np.concatenate([a[:20].reshape(-1, 3), a[-20:].reshape(-1, 3)]), 0)
    dist = np.abs(a - bg).sum(2)
    near = dist < 34
    # the ground line: a long thin dark row near the feet
    dark = a.sum(2) < 300
    rows = dark.sum(1)
    line = [y for y in range(int(H * 0.8), H) if rows[y] > W * 0.35]
    # flood the background from the border through near-grey pixels
    m = Image.fromarray((near * 255).astype(np.uint8)).convert("L").copy()
    pad = Image.new("L", (W + 2, H + 2), 255); pad.paste(m, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    bgm = np.asarray(pad)[1:-1, 1:-1] == 128
    fig = ~bgm
    if line:
        y0, y1 = min(line) - 2, max(line) + 3
        for x in range(W):   # clear the line wherever the column just above it is background
            if bgm[max(0, y0 - 6), x]:
                fig[y0:y1, x] = False
    # enclosed grey gaps (between the legs, under an arm) are background too
    from scipy import ndimage
    lab, n = ndimage.label(fig & (dist < 22))
    if n:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        for i, sz in enumerate(sizes, 1):
            if sz > 120: fig[lab == i] = False
    return a, fig

def runs(fig):
    cols = fig.any(0); out = []; x = 0; W = len(cols)
    while x < W:
        if cols[x]:
            s = x
            while x < W and cols[x]: x += 1
            if x - s > 40: out.append((s, x))
        x += 1
    return out

def main(src, dst):
    import os
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.endswith("_turnaround.png"): continue
        name = f.replace("_turnaround.png", "")
        im = Image.open(os.path.join(src, f))
        a, fig = key(im)
        r = runs(fig)
        x0, x1 = r[1] if len(r) >= 4 else r[min(1, len(r) - 1)]
        sub = fig[:, x0:x1]; ys = np.where(sub.any(1))[0]; y0, y1 = ys.min(), ys.max() + 1
        rgba = np.dstack([a[y0:y1, x0:x1], (sub[y0:y1] * 255)]).astype(np.uint8)
        cut = Image.fromarray(rgba, "RGBA")
        # soften the key edge by one pixel
        al = cut.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6)); cut.putalpha(al)
        h = HEIGHT.get(name, ADULT); w = round(cut.width * h / cut.height)
        cut = cut.resize((w, h), Image.LANCZOS)
        sheet = Image.new("RGBA", (FRAME * 8, FRAME * 2), (0, 0, 0, 0))
        for row, flip in ((0, False), (1, True)):
            c = cut.transpose(Image.FLIP_LEFT_RIGHT) if flip else cut
            for k in range(8):
                ph = 2 * math.pi * k / 8
                hh = round(h * (1 + 0.012 * math.sin(ph)))       # breathing
                sway = 1.4 * math.sin(ph + 0.8)                  # weight shifting
                fr = c.resize((w, hh), Image.LANCZOS)
                # shear: the head drifts by `sway` px, the feet stay planted
                fr = fr.transform(fr.size, Image.AFFINE, (1, -sway / hh, sway, 0, 1, 0), Image.BICUBIC)
                ox = k * FRAME + ANCHOR[0] - w // 2; oy = row * FRAME + ANCHOR[1] - hh
                sheet.alpha_composite(fr, (ox, oy))
        sheet.save(os.path.join(dst, name + ".png"))
        meta = {"frame": FRAME, "anchor": list(ANCHOR), "anims": {"idle": {"row": 0, "frames": 8}, "walk": {"row": 0, "frames": 8}, "talk": {"row": 0, "frames": 8}},
                "directions": [0, 1], "fps": {"idle": 3}, "townsfolk": True}
        json.dump(meta, open(os.path.join(dst, name + ".json"), "w"), indent=1)
        print(name, (x0, x1), cut.size)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
