"""Newspaper clippings from Flow (magenta): grey out the readable nonsense in Northern Securities, key, crop.
  python scenes/tools/fix_news_props.py
Writes textures/flow_lobby/nw_*.png (Blender cards) and prototype/assets/news/ (clue cards)."""
import os
import sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fix_pfister_props import magkey, crop  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "flow", "in", "news")
LOBBY = os.path.join(ROOT, "textures", "flow_lobby")
CARD = os.path.join(ROOT, "prototype", "assets", "news")


def save(name, bgr):
    rgba = crop(magkey(bgr))
    cv2.imwrite(os.path.join(LOBBY, "nw_" + name + ".png"), rgba)
    h, w = rgba.shape[:2]
    s = 640 / max(h, w)
    cv2.imwrite(os.path.join(CARD, name + ".png"), cv2.resize(rgba, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA))


def northern():
    img = cv2.imread(os.path.join(SRC, "clip_northern_securities.png"))
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    keep = np.zeros(grey.shape, bool)
    keep[282:388, 343:448] = True     # the engraving
    keep[284:300, 190:232] = True     # "1904"
    cols = ((128, 229), (236, 341), (450, 562))
    body = np.zeros(grey.shape, bool)
    for a, b in cols:
        body[300:805, a:b] = True
    body[388:805, 343:448] = True
    body[300:388, 130:229] |= False
    bg = cv2.morphologyEx(grey, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
    ink = (((bg.astype(int) - grey) > 30) & body & ~keep).astype(np.uint8) * 255
    rules = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((45, 1), np.uint8))     # keep the column rules
    ink = cv2.subtract(ink, cv2.dilate(rules, np.ones((3, 3), np.uint8)))
    out = cv2.inpaint(img, cv2.dilate(ink, np.ones((3, 3), np.uint8)), 3, cv2.INPAINT_TELEA)
    rng = np.random.default_rng(9)
    for a, b in cols + ((347, 445),):
        y = 300 if (a, b) != (347, 445) else 395
        while y < 795:
            if rng.random() < 0.07:
                y += 8
                continue
            xe = b - 6 - (rng.integers(15, 60) if rng.random() < 0.12 else 0)
            seg = out[y:y + 3, a + 6:xe].astype(float)
            out[y:y + 3, a + 6:xe] = (seg * 0.6 + np.array([60, 62, 66]) * 0.4).astype(np.uint8)
            y += 9
    return out


if __name__ == "__main__":
    os.makedirs(CARD, exist_ok=True)
    save("clip_northern_securities", northern())
    for n in ("clip_us_steel", "clip_rat_in_corner", "clip_pinchot"):
        save(n, cv2.imread(os.path.join(SRC, n + ".png")))
    print("ok")
