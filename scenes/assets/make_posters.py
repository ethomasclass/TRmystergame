"""Letter the Flow poster/sign art (flow/in/posters/, art only, no text) in
period typefaces, then pull it into the painted palette.
Output: textures/posters/*.png.  Run with plain Python (PIL + numpy)."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "flow", "in", "posters")
OUT = os.path.join(ROOT, "textures", "posters")
F = "C:/Windows/Fonts/"
INK = (38, 26, 20)
RED = (122, 30, 24)


def font(name, px):
    return ImageFont.truetype(F + name, px)


def fit(draw, text, fname, max_w, px):
    while px > 10:
        f = font(fname, px)
        if draw.textlength(text, font=f) <= max_w:
            return f
        px -= 2
    return font(fname, px)


def lines(im, items, x0, x1):
    """items: (text, font file, size px, y centre fraction, colour)"""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    W, H = im.size
    for text, fname, px, yf, col in items:
        f = fit(d, text, fname, (x1 - x0) * W, px)
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, yf * H), text, font=f, fill=(*col, 235), anchor="lm")
    # printed ink: slightly soft, a little uneven
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(layer).astype(np.float32)
    rng = np.random.default_rng(3)
    a[..., 3] *= np.clip(0.82 + rng.normal(0, 0.12, a.shape[:2]), 0.4, 1.0)
    im = Image.alpha_composite(im.convert("RGBA"), Image.fromarray(a.astype(np.uint8)))
    return im


def palette(im, sat=0.78, dark=0.9, warm=(1.0, 0.95, 0.86)):
    im = ImageEnhance.Color(im.convert("RGB")).enhance(sat)
    a = np.asarray(im).astype(np.float32) * np.array(warm) * dark
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def save(im, name, size):
    os.makedirs(OUT, exist_ok=True)
    im.resize(size, Image.LANCZOS).save(os.path.join(OUT, name))
    print(name)


def main():
    p = lambda n: Image.open(os.path.join(SRC, n))
    # 1  Progressive campaign poster
    im = lines(p("bmc_poster_moose.png"), [
        ("PROGRESSIVE PARTY", "ROCKB.TTF", 150, 0.075, RED),
        ("VOTE FOR", "PLAYBILL.TTF", 190, 0.165, INK),
        ("ROOSEVELT", "PLAYBILL.TTF", 330, 0.835, INK),
        ("AND JOHNSON", "ROCKB.TTF", 120, 0.905, RED),
        ("NOV. 5, 1912", "BOOKOSB.TTF", 90, 0.955, INK)], 0.08, 0.92)
    save(palette(im), "poster_moose.png", (832, 1248))
    # 2  rally handbill (Roosevelt was booked at the Milwaukee Auditorium, 14 Oct 1912)
    im = lines(p("bmc_poster_rally.png"), [
        ("GRAND RALLY", "PLAYBILL.TTF", 300, 0.30, RED),
        ("COL. THEODORE", "ROCKB.TTF", 140, 0.49, INK),
        ("ROOSEVELT", "PLAYBILL.TTF", 280, 0.565, INK),
        ("WILL SPEAK", "ROCKB.TTF", 110, 0.635, RED),
        ("AUDITORIUM", "ROCKB.TTF", 150, 0.74, INK),
        ("MONDAY, OCT. 14", "BOOKOSB.TTF", 100, 0.805, INK),
        ("8 O'CLOCK P.M.", "BOOKOSB.TTF", 90, 0.86, RED)], 0.14, 0.86)
    save(palette(im), "poster_rally.png", (832, 1248))
    # 3  vaudeville
    im = lines(p("bmc_poster_theater.png"), [
        ("THE MAJESTIC", "PLAYBILL.TTF", 230, 0.085, RED),
        ("HIGH CLASS VAUDEVILLE", "ROCKB.TTF", 110, 0.9, INK),
        ("TWICE DAILY", "BOOKOSB.TTF", 70, 0.938, RED)], 0.1, 0.9)
    save(palette(im), "poster_theater.png", (832, 1248))
    # 4  WANTED
    im = lines(p("bmc_poster_wanted.png"), [
        ("WANTED", "PLAYBILL.TTF", 420, 0.13, INK),
        ("FOR ROBBERY", "ROCKB.TTF", 140, 0.77, INK),
        ("$50 REWARD", "PLAYBILL.TTF", 250, 0.845, INK),
        ("INFORM THE CHIEF OF POLICE", "BOOKOSB.TTF", 80, 0.92, INK)], 0.1, 0.9)
    save(palette(im, sat=0.6), "poster_wanted.png", (832, 1248))
    # 5  hotel sign board: gilt letters with a dark drop shadow
    im = p("bmc_sign_hotel.png").convert("RGBA")
    W, H = im.size
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    text = "HOTEL GILPATRICK"
    f = fit(d, text, "BOOKOSB.TTF", 0.72 * W, 420)
    w = d.textlength(text, font=f)
    x, y = (W - w) / 2, H * 0.5
    d.text((x + 10, y + 12), text, font=f, fill=(10, 14, 8, 200), anchor="lm")
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    gold = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(gold).text((x, y), text, font=f, fill=(206, 160, 72, 255), anchor="lm")
    hi = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(hi).text((x - 3, y - 4), text, font=f, fill=(248, 214, 128, 150), anchor="lm")
    im = Image.alpha_composite(Image.alpha_composite(Image.alpha_composite(im, sh), gold), hi)
    save(palette(im, sat=0.85, dark=0.92), "sign_hotel.png", (2048, 512))
    # 6  roof pennant: white bunting, dark letters, as in the 1910s print
    W, H = 1450, 600
    im = Image.new("RGB", (W, H), (226, 220, 200))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 34), fill=(122, 30, 24))
    d.rectangle((0, H - 34, W, H), fill=(122, 30, 24))
    f = fit(d, "HOTEL GILPATRICK", "ROCKB.TTF", W * 0.88, 200)
    d.text((W / 2, H / 2), "HOTEL GILPATRICK", font=f, fill=INK, anchor="mm")
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    save(palette(im, sat=0.8, dark=0.85), "pennant.png", (1450, 600))


if __name__ == "__main__":
    main()
