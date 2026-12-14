"""Lay the pose frames out as Flow paint-over sheets.  python compose_sheets2d.py <frames_dir> <templates_dir> <char>
Each cell in the JSON: facing, dir (game number), anim, frame, box (cell), and the mapping
sheet_px = origin + k * game_frame_px, where game_frame_px is in the 208 px game frame."""
import json, os, sys
from PIL import Image
src, out, char = sys.argv[1:4]
W, H, F, BG = 1920, 1080, 240, (128, 128, 128)
FACE = [("S", 6), ("SW", 5), ("W", 4), ("NW", 3), ("N", 2)]
SHEETS = {"idle": [("idle", 0)], "walk_a": [("walk", 0), ("walk", 2)], "walk_b": [("walk", 4), ("walk", 6)], "walk_c": [("walk", 1), ("walk", 3)],
          "walk_d": [("walk", 5), ("walk", 7)], "examine": [("examine", 3)], "talk": [("talk", 1), ("talk", 4)], "notes": [("notes", 2)]}
for sheet in (sys.argv[4].split(",") if len(sys.argv) > 4 else SHEETS):
    rows = SHEETS[sheet]
    cw, ch = W // 5, H // len(rows)
    fr = {}
    for r, (an, i) in enumerate(rows):
        for c, (nm, d) in enumerate(FACE):
            im = Image.open(os.path.join(src, f"{an}_{d}_{i}.png")).convert("RGBA")
            fr[r, c] = (im, im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    s = im.width / F
    k = min(min((cw - 40) / ((b[2] - b[0]) / s), (ch - 50) / ((b[3] - b[1]) / s)) for _, b in fr.values())
    img, cells = Image.new("RGB", (W, H), BG), []
    for (r, c), (im, b) in fr.items():
        im2 = im.resize((round(F * k),) * 2, Image.LANCZOS)
        q = k / s
        ox = round(c * cw + cw / 2 - (b[0] + b[2]) / 2 * q); oy = round(r * ch + ch / 2 - (b[1] + b[3]) / 2 * q)
        cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); cell.paste(im2, (ox - c * cw, oy - r * ch))
        img.paste(cell, (c * cw, r * ch), cell)
        cells.append(dict(facing=FACE[c][0], dir=FACE[c][1], anim=rows[r][0], frame=rows[r][1], row=r, col=c,
                          box=[c * cw, r * ch, (c + 1) * cw, (r + 1) * ch], origin=[ox + 16 * k, oy + 12 * k]))
    name = f"{char}_sheet_{sheet}_template"
    img.save(os.path.join(out, name + ".png"))
    json.dump(dict(char=char, sheet=sheet, size=[W, H], game_frame=208, k=k, cells=cells), open(os.path.join(out, name + ".json"), "w"), indent=1)
    print(name, "k=%.2f" % k)
