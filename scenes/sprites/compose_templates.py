"""Lay each character's three template panels (front, side, back) on one 1920x1080 sheet.
  python compose_templates.py <panels_dir> <out_dir> [char ...]
Writes <out_dir>/<char>_template.png and <char>_template.json (copy of the camera data, for the 1:1 projection)."""
import json, os, shutil, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
chars = sys.argv[3:] or sorted(d for d in os.listdir(src) if os.path.exists(os.path.join(src, d, "template.json")))
for c in chars:
    m = json.load(open(os.path.join(src, c, "template.json")))
    sheet = Image.new("RGB", tuple(m["sheet"]), (128, 128, 128))
    for v, V in m["views"].items():
        sheet.paste(Image.open(os.path.join(src, c, f"panel_{v}.png")).convert("RGB"), (V["panel_x"], 0))
    sheet.save(os.path.join(dst, f"{c}_template.png"))
    shutil.copyfile(os.path.join(src, c, "template.json"), os.path.join(dst, f"{c}_template.json"))
    print(c)
