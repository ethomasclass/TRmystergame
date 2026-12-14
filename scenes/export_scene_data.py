"""Export a location's game data for the browser prototype.

Run after the location's renders exist:
  blender -b -P BullMooseCase/scenes/export_scene_data.py -- --location gilpatrick --camera close

Writes to BullMooseCase/prototype/assets/<location>/:
  beauty.png, walkmask.png   copied from the renders folder
  depth16.png                16-bit linear camera depth packed in an 8-bit RGB
                             PNG: value = R * 256 + G, 65535 = near ... 0 = far.
                             (Plain PNG with no colour chunks, so browsers
                             read the bytes back unchanged.)
  scene.json                 size, depth near/far in metres, pixels per metre,
                             camera angles, and every story point in pixels
"""

import argparse
import json
import os
import shutil
import struct
import sys
import zlib

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blockout_kit as kit  # noqa: E402

ROOT = os.path.dirname(HERE)


def write_png_rgb(path, rgb):
    """Minimal 8-bit RGB PNG writer: no gamma / sRGB / ICC chunks."""
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--location", default="gilpatrick")
    ap.add_argument("--camera", default="close")
    a = ap.parse_args(argv)

    mod = __import__(a.location)
    loc = mod.LOCATION
    loc["camera"] = dict(loc["cameras"][a.camera])
    cam = kit.build_location(loc)
    bpy.context.view_layer.update()  # so the camera's matrix_world is current
    scene = bpy.context.scene
    W, H = scene.render.resolution_x, scene.render.resolution_y
    near, far = kit.camera_depth_range(cam)
    near = loc.get("depth_near") or near
    far = loc.get("depth_far") or far

    src = os.path.join(ROOT, "renders", a.location, "" if a.camera == "close" else a.camera)
    out = os.path.join(ROOT, "prototype", "assets", a.location)
    os.makedirs(out, exist_ok=True)
    for f in ("beauty.png", "walkmask.png"):
        shutil.copyfile(os.path.join(src, f), os.path.join(out, f))

    img = bpy.data.images.load(os.path.join(src, "depth.png"))
    img.colorspace_settings.name = "Non-Color"
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    d = px.reshape(H, W, 4)[::-1, :, 0]
    v = np.round(np.clip(d, 0, 1) * 65535).astype(np.uint16)
    rgb = np.zeros((H, W, 3), dtype=np.uint8)
    rgb[..., 0] = v >> 8
    rgb[..., 1] = v & 255
    write_png_rgb(os.path.join(out, "depth16.png"), rgb)
    old = os.path.join(out, "depth.bin")
    if os.path.exists(old):
        os.remove(old)

    inv = cam.matrix_world.inverted()
    pts = {}
    for name, p in loc.get("story_points", {}).items():
        v = world_to_camera_view(scene, cam, Vector(p))
        depth = -(inv @ Vector(p)).z
        pts[name] = {"x": round(v.x * W, 1), "y": round((1 - v.y) * H, 1),
                     "depth_m": round(depth, 3), "world": list(p)}
    data = {
        "location": a.location, "camera": a.camera, "width": W, "height": H,
        "depth_near_m": near, "depth_far_m": far,
        "pixels_per_metre": W / cam.data.ortho_scale,
        "rot_x": loc["camera"].get("rot_x", 60), "rot_z": loc["camera"].get("rot_z", 45),
        "points": pts,
    }
    with open(os.path.join(out, "scene.json"), "w") as f:
        json.dump(data, f, indent=1)
    print(f"[export] {out}  near={near:.2f} far={far:.2f}  points={list(pts)}")


if __name__ == "__main__":
    main()
