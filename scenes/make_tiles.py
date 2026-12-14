"""Cut a map render into 1024 px JPEG tiles for the follow camera and note
them in scene.json (the game streams tiles instead of one huge PNG).
  python make_tiles.py prototype/assets/gilpatrick5_map_night
"""
import json
import math
import os
import sys

from PIL import Image


def main(dst, size=1024, quality=86):
    im = Image.open(os.path.join(dst, "beauty.png")).convert("RGB")
    cols, rows = math.ceil(im.width / size), math.ceil(im.height / size)
    os.makedirs(os.path.join(dst, "tiles"), exist_ok=True)
    for r in range(rows):
        for c in range(cols):
            im.crop((c * size, r * size, min(im.width, (c + 1) * size), min(im.height, (r + 1) * size))) \
              .save(os.path.join(dst, "tiles", f"{r}_{c}.jpg"), quality=quality)
    sj = os.path.join(dst, "scene.json")
    data = json.load(open(sj))
    data["tiles"] = {"size": size, "cols": cols, "rows": rows, "ext": "jpg"}
    json.dump(data, open(sj, "w"), indent=1)
    os.remove(os.path.join(dst, "beauty.png"))     # the game only reads the tiles
    print(dst, cols, "x", rows)


if __name__ == "__main__":
    main(sys.argv[1])
