# Draws assets/intrigue/notebook.png: the rival reporter's notebook page (invented clue), flat card style like note_740.png.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, os
random.seed(7)
W, H = 760, 560
pg = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(pg)
x0, y0, x1, y1 = 40, 60, W - 40, H - 30
d.rounded_rectangle((x0 + 6, y0 + 8, x1 + 6, y1 + 8), 10, fill=(20, 14, 8, 90))          # soft shadow
d.rounded_rectangle((x0, y0, x1, y1), 10, fill=(240, 230, 204, 255), outline=(150, 128, 92, 255), width=2)
for y in range(y0 + 70, y1 - 10, 46): d.line((x0 + 10, y, x1 - 10, y), fill=(150, 170, 200, 255), width=2)   # ruled lines
d.line((x0 + 84, y0 + 30, x0 + 84, y1 - 6), fill=(196, 92, 80, 255), width=2)                                # margin
for k in range(13):                                                                                     # spiral wire
    cx = x0 + 40 + k * ((x1 - x0 - 80) / 12)
    d.ellipse((cx - 9, y0 - 22, cx + 9, y0 + 20), outline=(70, 70, 76, 255), width=5)
    d.ellipse((cx - 5, y0 + 4, cx + 5, y0 + 14), fill=(60, 48, 36, 255))
pg = pg.filter(ImageFilter.SMOOTH)
d = ImageDraw.Draw(pg)
F = 'C:/Windows/Fonts/Inkfree.ttf'
big, mid = ImageFont.truetype(F, 34), ImageFont.truetype(F, 29)
ink = (36, 34, 44, 255)
lines = [('8:10 PM  (the shot)', big), ('Morgan - Pfister, long-distance tel. to N.Y.', mid), ('Taft - Pfister, head of the banquet table', mid),
         ('Armour - pkg house office, signing pay', mid), ('Baer - Gilpatrick lobby, hat in hand', mid), ('Schrank - sidewalk outside the Gilpatrick', mid),
         ("Can't place any w/ S. Can't rule it out.", mid)]
y = y0 + 70 + 46   # the time sits above the first ruled line, each entry on its own line
for t, f in lines:
    d.text((x0 + 98 + random.randint(-3, 3), y - 7), t, font=f, fill=ink, anchor='ls'); y += 46
out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(pg.rotate(-1.5, resample=Image.BICUBIC, center=(W / 2, H / 2)))
dst = os.path.join(os.path.dirname(__file__), '..', 'prototype', 'assets', 'intrigue', 'notebook.png'); out.save(dst); print('wrote', dst)
