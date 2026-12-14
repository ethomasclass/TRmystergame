"""Pfister props from Flow (magenta backgrounds): key, crop, paint out readable nonsense on the telegram.
  python scenes/tools/fix_pfister_props.py
Writes textures/flow_pfister/, textures/flow_lobby/pf_*.png (for Blender cards) and prototype/assets/pfister/ (clue cards)."""
import os
import shutil
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "flow", "in", "pfister")
OUT = os.path.join(ROOT, "textures", "flow_pfister")
LOBBY = os.path.join(ROOT, "textures", "flow_lobby")
CARD = os.path.join(ROOT, "prototype", "assets", "pfister")


def magkey(img):
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    mag = ((r > 180) & (b > 180) & (g < 110)) | ((r - g > 35) & (b - g > 25))
    a = np.where(mag, 0, 255).astype(np.uint8)
    a = cv2.erode(a, np.ones((5, 5), np.uint8))
    return np.dstack([img, a])


def crop(rgba, pad=2):
    ys, xs = np.where(rgba[..., 3] > 0)
    return rgba[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]


def save(name, rgba, card=True):
    cv2.imwrite(os.path.join(OUT, name + ".png"), rgba)
    cv2.imwrite(os.path.join(LOBBY, "pf_" + name + ".png"), rgba)
    if card:
        h, w = rgba.shape[:2]
        s = 640 / max(h, w)
        cv2.imwrite(os.path.join(CARD, name + ".png"), cv2.resize(rgba, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA))


def telegram():
    img = cv2.imread(os.path.join(SRC, "perkins_telegram.png"))
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # readable nonsense: small boxed paragraph, subtitle, column labels (all but "Date"), corner box, footer
    rects = [(195, 176, 340, 246), (560, 242, 790, 260), (186, 272, 280, 292), (300, 272, 400, 292),
             (530, 272, 670, 292), (350, 780, 1000, 803)]
    mask = np.zeros(grey.shape, np.uint8)
    for x0, y0, x1, y1 in rects:
        ink = (grey[y0:y1, x0:x1] < 150).astype(np.uint8) * 255
        lines = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, 25), np.uint8)) | cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((15, 1), np.uint8))
        ink = cv2.subtract(ink, cv2.dilate(lines, np.ones((3, 3), np.uint8)))
        mask[y0:y1, x0:x1] |= cv2.dilate(ink, np.ones((3, 3), np.uint8))
    paper = cv2.medianBlur(grey, 31).astype(int)
    dark = ((paper - grey.astype(int)) > 22).astype(np.uint8) * 255
    lines = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((1, 40), np.uint8)) | cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((20, 1), np.uint8))
    dark = cv2.subtract(dark, cv2.dilate(lines, np.ones((3, 3), np.uint8)))
    for x0, y0, x1, y1 in ((1038, 122, 1135, 148), (1036, 167, 1135, 193), (1024, 211, 1146, 235), (991, 273, 1144, 294)):
        mask[y0:y1, x0:x1] |= cv2.dilate(dark[y0:y1, x0:x1], np.ones((3, 3), np.uint8))   # faint text near the box rules
    img = cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
    save("perkins_telegram", crop(magkey(img)))


def painting(name, brown_bg=False):
    img = cv2.imread(os.path.join(SRC, name + ".png"))
    if brown_bg:   # the brewer portrait: give it a dark painted ground instead of a cut-out
        rgba = magkey(img)
        a = cv2.GaussianBlur(rgba[..., 3], (5, 5), 0).astype(float)[..., None] / 255
        h, w = img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        v = 1 - 0.6 * np.hypot((xx - w * 0.45) / w, (yy - h * 0.3) / h)
        ground = np.dstack([18 * v, 32 * v, 48 * v]).astype(float) + np.random.default_rng(3).normal(0, 3, (h, w, 1))
        out = (img * a + ground * (1 - a)).clip(0, 255).astype(np.uint8)
        out = np.dstack([out, np.full((h, w), 255, np.uint8)])
    else:
        out = crop(magkey(img), pad=-6)
    save(name, out, card=False)


if __name__ == "__main__":
    for d in (OUT, CARD):
        os.makedirs(d, exist_ok=True)
    telegram()
    for n in ("banquet_program", "stock_certificate"):
        save(n, crop(magkey(cv2.imread(os.path.join(SRC, n + ".png")))))
    painting("painting_lake")
    painting("painting_cattle")
    painting("painting_brewer", brown_bg=True)
    print("ok")
