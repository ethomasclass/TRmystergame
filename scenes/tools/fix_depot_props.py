"""Union Depot props from Flow (magenta): turn readable nonsense into illegible hand / newsprint, key, crop.
  python scenes/tools/fix_depot_props.py
Writes textures/flow_lobby/ud_*.png (Blender cards) and prototype/assets/depot/ (clue cards)."""
import os
import sys
import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scribble_text as st  # noqa: E402
sys.path.insert(0, os.path.join(HERE))
from fix_pfister_props import magkey, crop  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "flow", "in", "depot")
LOBBY = os.path.join(ROOT, "textures", "flow_lobby")
CARD = os.path.join(ROOT, "prototype", "assets", "depot")


def save(name, bgr):
    rgba = crop(magkey(bgr))
    cv2.imwrite(os.path.join(LOBBY, "ud_" + name + ".png"), rgba)
    h, w = rgba.shape[:2]
    s = 640 / max(h, w)
    cv2.imwrite(os.path.join(CARD, name + ".png"), cv2.resize(rgba, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA))


def ledger():
    img = Image.open(os.path.join(SRC, "settlement_ledger.png")).convert("RGB")
    cells = [(175, 192, 325, 228, None), (175, 383, 290, 416, None), (175, 563, 285, 596, None), (175, 638, 295, 673, None),
             (175, 696, 345, 729, None), (692, 226, 875, 258, None), (692, 250, 835, 286, None), (688, 462, 812, 512, None),
             (692, 588, 885, 621, None), (692, 698, 885, 731, None)]
    out, _ = st.redo_cells(img, cells, seed=7, drop=25, xh=9.0, width=2.0, min_ink=10)
    return cv2.cvtColor(np.asarray(out.convert("RGB")), cv2.COLOR_RGB2BGR)


def handbill():
    img = cv2.imread(os.path.join(SRC, "coal_handbill.png"))
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # the coal: one big dark blob
    dark = ((hsv[..., 1] < 50) & (grey < 225)).astype(np.uint8)   # the coal is grey (highlights too); paper is beige
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))     # thin type drops out, the coal stays
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(dark)
    coal = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    cs, _ = cv2.findContours(coal, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    coal = cv2.drawContours(np.zeros_like(coal), cs, -1, 1, -1)
    coal = cv2.morphologyEx(coal, cv2.MORPH_OPEN, np.ones((31, 31), np.uint8))   # shave off type that the closing glued on
    paper = (hsv[..., 1] < 120) & ~((hsv[..., 0] > 135) & (hsv[..., 1] > 80))   # not magenta
    body = np.zeros_like(grey, np.uint8)
    body[300:745, 225:690] = 1
    bg = cv2.morphologyEx(grey, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    ink = (((bg.astype(int) - grey) > 35) & body.astype(bool) & ~coal.astype(bool) & paper).astype(np.uint8) * 255
    ink = cv2.dilate(ink, np.ones((3, 3), np.uint8))
    out = cv2.inpaint(img, ink, 3, cv2.INPAINT_TELEA)
    # newsprint: grey bars of type, two columns, skipping the coal
    rng = np.random.default_rng(4)
    for (x0, x1) in ((258, 450), (462, 655)):
        y = 316
        while y < 735:
            if rng.random() < 0.08:
                y += 9
                continue
            xe = x1 - (rng.integers(20, 90) if rng.random() < 0.15 else 0)
            for x in range(x0, xe, 1):
                if coal[y:y + 4, x].any() or not paper[y + 2, x]:
                    continue
                out[y:y + 4, x] = (out[y:y + 4, x] * 0.62 + np.array([70, 70, 75]) * 0.38).astype(np.uint8)
            y += 11
    out[coal.astype(bool)] = img[coal.astype(bool)]
    return out


if __name__ == "__main__":
    os.makedirs(CARD, exist_ok=True)
    save("settlement_ledger", ledger())
    save("coal_handbill", handbill())
    save("divine_right_letter", cv2.imread(os.path.join(SRC, "divine_right_letter.png")))
    save("porters_log", cv2.imread(os.path.join(SRC, "porters_log.png")))
    print("ok")
