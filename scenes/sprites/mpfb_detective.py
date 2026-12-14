"""Build the detective as an MPFB (MakeHuman) body: 1912-ish suit, hat, shoes,
game-engine rig, plus a long overcoat skirt of our own skinned to the legs.
Imported by template_sheet.py / painted_sprites.py; run alone for a test still:
  blender -b -P BullMooseCase/scenes/sprites/mpfb_detective.py
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

from bl_ext.user_default.mpfb.services.humanservice import HumanService

DATA = os.path.join(os.environ["APPDATA"], "Blender Foundation", "Blender", "5.3", "extensions", ".user",
                    "user_default", "mpfb", "data")


def asset(kind, name, ext="mhclo"):
    return os.path.join(DATA, kind, name, f"{name}.{ext}")


def build(height=0.6):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    macro = {"gender": 1.0, "age": 0.55, "muscle": 0.5, "weight": 0.55, "proportions": 0.6, "height": height,
             "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}
    body = HumanService.create_human(macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    for kind, name in (("clothes", "male_elegantsuit01"), ("clothes", "shoes02"), ("clothes", "fedora01"),
                       ("eyebrows", "eyebrow001"), ("hair", "short02")):
        try:
            HumanService.add_mhclo_asset(asset(kind, name), body, asset_type=kind.capitalize().rstrip("s") if kind != "clothes" else "Clothes",
                                         subdiv_levels=0)
        except Exception as e:
            print("[mpfb] asset failed", name, e)
    coat_skirt(body, rig)
    return body, rig


def coat_skirt(body, rig):
    """Overcoat skirt: a flared tube from the waist to below the knee, weighted from the body."""
    zs = [v.co.z for v in body.data.vertices]
    H = max(zs) - min(zs)
    waist, hem = 0.56 * H, 0.27 * H
    # fit the coat around the hips/thighs as they are: centre and half-widths of the body there
    band = [v.co for v in body.data.vertices if hem < v.co.z < waist and abs(v.co.x) < 0.2]
    cx = (max(c.x for c in band) + min(c.x for c in band)) / 2
    cy = (max(c.y for c in band) + min(c.y for c in band)) / 2
    hx = (max(c.x for c in band) - min(c.x for c in band)) / 2
    hy = (max(c.y for c in band) - min(c.y for c in band)) / 2
    bm = bmesh.new()
    seg, rings = 20, 6
    vs = []
    for r in range(rings):
        t = r / (rings - 1)
        z = waist + (hem - waist) * t
        rx, ry = hx * 0.93 + 0.03 + 0.06 * t, hy * 0.8 + 0.035 + 0.07 * t
        vs.append([bm.verts.new((cx + rx * math.cos(2 * math.pi * k / seg), cy + ry * math.sin(2 * math.pi * k / seg), z))
                   for k in range(seg)])
    for a, b in zip(vs, vs[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    me = bpy.data.meshes.new("coat_skirt")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("coat_skirt", me)
    bpy.context.scene.collection.objects.link(ob)
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.012
    # hand weights: front/back centre follows the pelvis, the sides follow each thigh, more so lower down
    gp, gl, gr = (ob.vertex_groups.new(name=n) for n in ("pelvis", "thigh_l", "thigh_r"))
    for v in me.vertices:
        t = (waist - v.co.z) / (waist - hem)               # 0 at the waist, 1 at the hem
        side = max(-1.0, min(1.0, (v.co.x - cx) / max(0.05, hx * 0.7)))           # +1 = character's left (+X)
        leg = min(1.0, t * 1.1) * (0.35 + 0.65 * abs(side))
        gp.add([v.index], 1.0 - leg, "REPLACE")
        if side > 0:
            gl.add([v.index], leg, "REPLACE")
        else:
            gr.add([v.index], leg, "REPLACE")
    arm = ob.modifiers.new("rig", "ARMATURE")
    arm.object = rig
    ob.parent = rig
    return ob


if __name__ == "__main__":
    body, rig = build()
    print("[mpfb] bones:", [b.name for b in rig.data.bones][:60])
    print("[mpfb] objects:", [o.name for o in bpy.data.objects])
    zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]
    print("[mpfb] height", max(zs) - min(zs))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "_detective_test.blend"))
