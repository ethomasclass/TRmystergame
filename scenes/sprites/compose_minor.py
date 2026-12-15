"""compose_sheets2d.py with one change: every figure in a row stands on the same ground line
(the row is placed by the union of its frames' heights, not each frame's own box).  Same JSON mapping.
  python compose_minor.py <frames_dir> <templates_dir> <char> [sheet,sheet]"""
import json, os, sys
from PIL import Image
src, out, char = sys.argv[1:4]
W, H, F, BG = 1920, 1080, 240, (128, 128, 128)
FACE = [("S", 6), ("SW", 5), ("W", 4), ("NW", 3), ("N", 2)]
SHEETS = {"idle": [("idle", 0)], "walk_a": [("walk", 0), ("walk", 2)], "walk_b": [("walk", 4), ("walk", 6)], "talk": [("talk", 1), ("talk", 4)]}
for sheet in (sys.argv[4].split(",") if len(sys.argv) > 4 else SHEETS):
    rows = SHEETS[sheet]
    cw, ch = W // 5, H // len(rows)
    fr = {}
    for r, (an, i) in enumerate(rows):
        for c, (nm, d) in enumerate(FACE):
            im = Image.open(os.path.join(src, f"{an}_{d}_{i}.png")).convert("RGBA")
            fr[r, c] = (im, im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    s = im.width / F
    vy = {r: (min(fr[r, c][1][1] for c in range(5)), max(fr[r, c][1][3] for c in range(5))) for r in range(len(rows))}
    k = min(min((cw - 40) / ((b[2] - b[0]) / s), (ch - 50) / ((vy[r][1] - vy[r][0]) / s)) for (r, c), (_, b) in fr.items())
    img, cells = Image.new("RGB", (W, H), BG), []
    for (r, c), (im, b) in fr.items():
        im2 = im.resize((round(F * k),) * 2, Image.LANCZOS)
        q = k / s
        ox = round(c * cw + cw / 2 - (b[0] + b[2]) / 2 * q); oy = round(r * ch + ch / 2 - (vy[r][0] + vy[r][1]) / 2 * q)
        cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); cell.paste(im2, (ox - c * cw, oy - r * ch))
        img.paste(cell, (c * cw, r * ch), cell)
        cells.append(dict(facing=FACE[c][0], dir=FACE[c][1], anim=rows[r][0], frame=rows[r][1], row=r, col=c,
                          box=[c * cw, r * ch, (c + 1) * cw, (r + 1) * ch], origin=[ox + 16 * k, oy + 12 * k]))
    name = f"{char}_sheet_{sheet}_template"
    img.save(os.path.join(out, name + ".png"))
    json.dump(dict(char=char, sheet=sheet, size=[W, H], game_frame=208, k=k, cells=cells), open(os.path.join(out, name + ".json"), "w"), indent=1)
    print(name, "k=%.2f" % k)
