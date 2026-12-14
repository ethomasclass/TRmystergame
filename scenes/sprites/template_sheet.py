"""Grey-mannequin pose template for the detective: every animation, direction
and frame, at the game camera angle and scale, plus a front / side / back
turnaround.  This is the guide sheet for Flow and the base for the painted sprites.

  blender -b -P BullMooseCase/scenes/sprites/template_sheet.py -- [--scale 2] [--anims idle,walk] [--dirs 0-7]
Writes sprites/out/template_frames/<anim>_<dir>_<i>.png and template_turnaround_<view>.png;
make_sheets.py lays them out.
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, SCENES)
import blockout_kit as kit  # noqa: E402
import character_sprites as cs  # noqa: E402
import gilpatrick as loc  # noqa: E402
import mpfb_detective  # noqa: E402
from rigpose import ANIMS, Poser  # noqa: E402

OUT = os.path.join(HERE, "out")
FRAME = 208   # px at game scale (87.27 px/m): 2.38 m, room for the hat and gestures


def clay():
    m = bpy.data.materials.new("clay")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.5, 0.5, 0.52, 1)
    p.inputs["Roughness"].default_value = 0.9
    return m


def notebook(rig, mat):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.09, v.co.y * 0.14, v.co.z * 0.015))
    me = bpy.data.meshes.new("notebook")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("notebook", me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = rig
    ob.parent_type = "BONE"
    ob.parent_bone = "hand_l"
    ob.location = (0.0, -0.06, 0.04)   # bone space: along the hand, a little off the palm
    return ob


def setup(scale, painted=None):
    import characters
    body, rig = characters.build(os.environ.get("BMC_CHAR", "detective"))
    scene = bpy.context.scene
    kit.setup_render(16)
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    if painted is None:
        m = clay()
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(m)
                for mod in o.modifiers:
                    if mod.type == "MASK":
                        pass
        nb = notebook(rig, m)
        sun = bpy.data.lights.new("key", "SUN")
        sun.energy = 3.5
        so = bpy.data.objects.new("key", sun)
        so.rotation_euler = (math.radians(50), 0, math.radians(-20))
        scene.collection.objects.link(so)
        w = bpy.data.worlds.new("w")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.35, 0.38, 1)
        scene.world = w
    else:
        nb = painted(body, rig)
    return body, rig, nb


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--anims", default=",".join(a for a, _ in ANIMS))
    ap.add_argument("--dirs", default="0-7")
    ap.add_argument("--out", default=os.path.join(OUT, "template_frames"))
    ap.add_argument("--turnaround", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    body, rig, nb = setup(a.scale)
    run(a, rig, nb)


def run(a, rig, nb):
    poser = Poser(rig)
    view = loc.LOCATION["cameras"]["close"]
    fp = FRAME * a.scale
    anchor = (fp // 2, fp - 14 * a.scale)
    view2 = dict(view, resolution=(view["resolution"][0] * a.scale, view["resolution"][1] * a.scale))
    cs.setup_sprite_camera(view2, fp, anchor)
    right, up, _ = cs.screen_frame(view["rot_x"], view["rot_z"])
    d0, d1 = (int(v) for v in a.dirs.split("-"))
    anims = dict(ANIMS)
    for name in a.anims.split(","):
        n = anims[name]
        nb.hide_render = name != "notes"
        for d in range(d0, d1 + 1):
            th = math.radians(45 * d)
            face = right * math.cos(th) + up * math.sin(th)
            rig.rotation_euler = (0, 0, math.atan2(face.y, face.x) + math.pi / 2)
            for i in range(n):
                poser.pose(name, i, n)
                render(os.path.join(a.out, f"{name}_{d}_{i}.png"))
    if a.turnaround:   # flat front / side / back, straight on, idle pose
        poser.pose("idle", 0, 6)
        nb.hide_render = True
        cam = bpy.context.scene.camera
        cam.rotation_euler = (math.radians(90), 0, 0)
        cam.data.ortho_scale = 2.1
        cam.location = (0, -10, 0.95)
        bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = 512 * a.scale // 2
        for v, rz in (("front", 0), ("side", 90), ("back", 180)):
            rig.rotation_euler = (0, 0, math.radians(rz))
            render(os.path.join(a.out, f"turnaround_{v}.png"))
    print("[template] done", a.out)


if __name__ == "__main__":
    main()
