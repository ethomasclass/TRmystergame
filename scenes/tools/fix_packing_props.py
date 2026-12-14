"""Clean the packing-house Flow props so only the words we mean can be read (Dec 10, 2026)."""
import os, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scribble_text import ink_mask, words, redo_cells, line_cells

SRC, OUT = "flow/in/packinghouse/", "textures/flow_packing/"
F = "C:/Windows/Fonts/"


def magkey(im):
    a = np.asarray(im.convert("RGB")).astype(int)
    mag = (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 110)
    sh = (a[..., 0] - a[..., 1] > 60) & (a[..., 2] - a[..., 1] > 60)
    al = Image.fromarray((~(mag | sh) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    o = im.convert("RGBA"); o.putalpha(al); return o.crop(o.getbbox())


def lift(rgb, box, drop=30, grow=5):
    """Inpaint every dark mark inside box (x0, y0, x1, y1)."""
    ink = ink_mask(rgb, drop, 31); m = np.zeros_like(ink)
    x0, y0, x1, y1 = box; m[y0:y1, x0:x1] = ink[y0:y1, x0:x1]
    m = cv2.dilate(m, np.ones((grow, grow), np.uint8))
    return cv2.inpaint(rgb, m * 255, 6, cv2.INPAINT_TELEA)


# 1. work rules: lift the nonsense, set six period rules in a newspaper serif
im = Image.open(SRC + "work_rules.png").convert("RGB")
rgb = lift(np.asarray(im).copy(), (165, 372, 520, 700))
im = Image.fromarray(rgb); d = ImageDraw.Draw(im)
RULES = ["Work begins at the 6 o'clock whistle. Late men lose the hour.",
         "No talking on the killing floor.",
         "Knives are the workman's own and must be kept sharp.",
         "Injured men report to the foreman. The company is not responsible for accidents.",
         "Boys under 16 must show a certificate of age.",
         "Wages are paid Saturday. Absent men forfeit the week's bonus."]
num, body = ImageFont.truetype(F + "BOD_B.TTF", 30), ImageFont.truetype(F + "CENSCBK.TTF", 15)
y = 385
for k, r in enumerate(RULES):
    d.text((180, y - 4), f"{k + 1}.", font=num, fill=(38, 30, 26))
    for i, line in enumerate(textwrap.wrap(r, 44)):
        d.text((214, y + i * 19), line, font=body, fill=(40, 32, 28))
    y += 54
magkey(im).save(OUT + "work_rules.png")

# 2. the Jungle clipping: lift all body type, then set grey "greeked" lines of newsprint
#    in the same four columns. The headline and the engraving stay.
import random
im = Image.open(SRC + "jungle_clipping.png").convert("RGB"); rgb = np.asarray(im).copy()
ink = ink_mask(rgb, 26, 25)
ENG = (218, 445, 466, 598)
keep = np.zeros(ink.shape, bool); keep[:300] = True; keep[ENG[1]:ENG[3], ENG[0]:ENG[2]] = True
keep[752:] = True
a = np.asarray(im.convert("RGB")).astype(int); keep |= ((a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 110))
m = (ink.astype(bool) & ~keep).astype(np.uint8)
rgb = cv2.inpaint(rgb, cv2.dilate(m, np.ones((3, 3), np.uint8)) * 255, 4, cv2.INPAINT_TELEA)
im = Image.fromarray(rgb); d = ImageDraw.Draw(im); rnd = random.Random(5)
for (x0, x1) in ((110, 214), (229, 335), (347, 454), (467, 580)):
    y = 318.0
    while y < 748:
        if not (x1 > ENG[0] and x0 < ENG[2] and ENG[1] - 8 < y < ENG[3] + 4):
            end = x1 if rnd.random() > 0.1 else x0 + rnd.uniform(0.3, 0.8) * (x1 - x0)
            x = x0 + (8 if rnd.random() < 0.1 else 0)
            while x < end - 4:
                w = min(rnd.uniform(6, 26), end - x)
                d.rectangle((x, y - 1.0, x + w, y + 1.0), fill=(120, 110, 95)); x += w + 3.5
        y += 10.9
magkey(im).save(OUT + "jungle_clipping.png")

# 3. inspector's logbook: only "Oct 14" and "condemned" read
im = Image.open(SRC + "inspector_logbook.png").convert("RGB"); W, H = im.size
prot = np.zeros((H, W), bool); prot[220:256, 230:312] = True; prot[430:466, 312:440] = True
cells = line_cells(im, [(312, 600), (700, 990)], 215, 720, drop=22, min_gap=18)
res, n = redo_cells(im, cells, prot, seed=21, drop=22, xh=8, min_ink=60, width=2.2)
magkey(res.convert("RGB")).save(OUT + "inspector_logbook.png")

# 4. company letter: all scrawl under the cattle-head letterhead
im = Image.open(SRC + "company_letter.png").convert("RGB"); W, H = im.size
prot = np.zeros((H, W), bool); prot[:262] = True; prot[680:] = True
cells = line_cells(im, [(130, 570)], 268, 680, drop=22, min_gap=20)
res, n = redo_cells(im, cells, prot, seed=22, drop=22, xh=9, min_ink=60, width=2.2)
magkey(res.convert("RGB")).save(OUT + "company_letter.png")

for f in ("pay_ledger", "inspected_stamp"):
    magkey(Image.open(SRC + f + ".png").convert("RGB")).save(OUT + f + ".png")
print("ok")

# 5. the last three: time clock (keyed), plant sign (as painted), carcass sides cut apart and dimmed
magkey(Image.open(SRC + "time_clock.png").convert("RGB")).save(OUT + "time_clock.png")
sg = Image.open(SRC + "plant_sign.png").convert("RGB"); sg.resize((1024, sg.height * 1024 // sg.width), Image.LANCZOS).save(OUT + "plant_sign.png")
cs = Image.open(SRC + "carcass_sheet.png").convert("RGB")
for k, (x0, x1) in enumerate(((70, 330), (325, 585), (580, 840))):
    part = magkey(cs.crop((x0, 40, x1, 860)))
    rgbp = np.asarray(part).astype(float); rgbp[..., :3] *= 0.72        # cold storage, in shadow
    Image.fromarray(rgbp.clip(0, 255).astype(np.uint8)).save(OUT + f"carcass_{k}.png")
import shutil
for f in os.listdir(OUT):
    shutil.copy(OUT + f, "textures/flow_lobby/pk_" + f)
print("copied")
