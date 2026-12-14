"""Close-up check renders: one character, built and painted exactly as for the game sprites
(painted_sprites.painted: projected Flow turnaround + ink outline + the same key light),
idle pose frame 0, straight-on orthographic camera, front, three-quarter and side (facing right) views.
Transparent PNGs; the contact-sheet step puts them on plain mid-grey.

  BMC_STYLE=ink BMC_CHAR=taft blender -b -P closeup.py -- --out <dir>
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import template_sheet as ts  # noqa: E402
import painted_sprites as ps  # noqa: E402
from rigpose import Poser  # noqa: E402


def bounds():
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--out") + 1]
    os.makedirs(out, exist_ok=True)
    char = os.environ.get("BMC_CHAR", "detective")
    body, rig, nb = ts.setup(2, painted=ps.painted)
    nb.hide_render = True
    Poser(rig).pose("idle", 0, 6)
    sc = bpy.context.scene
    W, H = 600, 800
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    cd = bpy.data.cameras.new("closecam"); cd.type = "ORTHO"
    cam = bpy.data.objects.new("closecam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.rotation_euler = (math.radians(90), 0, 0)
    for view, rz in (("front", 0), ("threequarter", 40), ("side", 90)):
        rig.rotation_euler = (0, 0, math.radians(rz))
        bpy.context.view_layer.update()
        lo, hi = bounds()
        h = hi.z - max(lo.z, -0.05)
        cd.ortho_scale = h * 1.06 * (1 if H >= W else W / H)
        cam.location = ((lo.x + hi.x) / 2, -12, (hi.z + max(lo.z, -0.05)) / 2)
        sc.render.filepath = os.path.join(out, f"{char}_{view}.png")
        bpy.ops.render.render(write_still=True)
    print("[closeup] done", char)


if __name__ == "__main__":
    main()
