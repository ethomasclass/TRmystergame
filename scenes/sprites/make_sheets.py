"""Lay rendered frames out as sheets.
  python make_sheets.py template   -> out/template_sheet.png (labelled, for Flow and the look-dev page)
  python make_sheets.py game <dir> -> prototype/assets/<name>/detective.png + .json (rows = anim x dir)
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANIMS = [("idle", 6), ("walk", 8), ("examine", 6), ("talk", 6), ("notes", 6)]
DIRS = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]
FRAME, SCALE = 208, 2


def template(src, out):
    F = FRAME * SCALE // 2       # 208 px cells on the sheet
    lab, top = 150, 60
    W, H = lab + 8 * F, top + 40 * F + 30 * 5
    S = Image.new("RGB", (W, H), (236, 232, 222))
    d = ImageDraw.Draw(S)
    f1 = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 34)
    f2 = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 22)
    d.text((20, 12), "THE BULL MOOSE CASE  -  detective sprite template  (rows: animation x facing, columns: frames)",
           font=f1, fill=(40, 30, 25))
    for i in range(8):
        d.text((lab + i * F + F // 2, top - 4), str(i + 1), font=f2, fill=(90, 80, 70), anchor="mb")
    y = top
    for a, n in ANIMS:
        d.rectangle((0, y, W, y + 28), fill=(60, 48, 40))
        d.text((12, y + 2), f"{a.upper()}  ({n} frames)", font=f2, fill=(236, 226, 205))
        y += 30
        for k, dn in enumerate(DIRS):
            if k % 2:
                d.rectangle((lab, y, W, y + F), fill=(226, 221, 210))
            d.text((14, y + F // 2), f"{dn}", font=f1, fill=(70, 60, 50), anchor="lm")
            for i in range(n):
                im = Image.open(os.path.join(src, f"{a}_{k}_{i}.png")).resize((F, F), Image.LANCZOS)
                S.paste(im, (lab + i * F, y), im)
            for i in range(9):
                d.line((lab + i * F, y, lab + i * F, y + F), fill=(200, 194, 182))
            y += F
    S.save(out)
    print(out, S.size)


def game(src, name, frame=FRAME, scale=SCALE, who="detective"):
    """rows: for each anim, 8 directions; cols: up to 8 frames.  Downsampled to game scale."""
    F = frame
    have = [(a, n) for a, n in ANIMS if os.path.exists(os.path.join(src, f"{a}_0_0.png"))]
    S = Image.new("RGBA", (8 * F, 8 * len(have) * F), (0, 0, 0, 0))
    rows = {}
    r = 0
    for a, n in have:
        rows[a] = r
        for k in range(8):
            for i in range(n):
                im = Image.open(os.path.join(src, f"{a}_{k}_{i}.png"))
                if im.width != F:
                    im = im.resize((F, F), Image.LANCZOS)
                S.paste(im, (i * F, (r + k) * F))
        r += 8
    dst = os.path.join(ROOT, "prototype", "assets", name)
    os.makedirs(dst, exist_ok=True)
    S.save(os.path.join(dst, f"{who}.png"), optimize=True)
    meta = {"frame": F, "anchor": [F // 2, F - 14], "anims": {a: {"row": rows[a], "frames": n} for a, n in have},
            "directions": list(range(8)), "fps": {"idle": 5, "walk": 10, "examine": 8, "talk": 6, "notes": 6},
            "pixels_per_metre": 1920 / 22.0, "height_m": 1.82, "view": {"rot_x": 60, "rot_z": 45},
            # older single-row format the game also reads: idle col 0 + walk cols
            "cols": 9, "rows": 8, "idle_col": 0, "walk_cols": list(range(1, 9))}
    json.dump(meta, open(os.path.join(dst, f"{who}.json"), "w"), indent=1)
    print(dst)


if __name__ == "__main__":
    if sys.argv[1] == "template":
        template(os.path.join(HERE, "out", "template_frames"), os.path.join(HERE, "out", "template_sheet.png"))
    else:
        game(sys.argv[2], sys.argv[3], who=sys.argv[4] if len(sys.argv) > 4 else "detective")
