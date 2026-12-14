"""Disco Elysium look-dev: individually modelled assets, painted-stroke
materials, no ink, moody light, and a geometry-nodes brushstroke layer.

  blender -b -P BullMooseCase/scenes/assets/assettest.py -- [--variant all|base|strokes|strong]

Variants (renders/assettest/):
  base.png     painted materials only
  strokes.png  + brushstroke cards (colour sampled from base.png at each card)
  strong.png   + bigger, looser, more varied strokes
The stroke pass samples the base render, so 'base' always renders first.
"""
import argparse
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.dirname(HERE)
ROOT = os.path.dirname(SCENES)
sys.path.insert(0, SCENES)
sys.path.insert(0, HERE)
import blockout_kit as kit  # noqa: E402
from painted_materials import G  # noqa: E402
import painted_assets as pa  # noqa: E402
import brushstrokes as bs  # noqa: E402

OUT = os.path.join(ROOT, "renders", "assettest")
CAM = {"target": (0.9, 1.2, 3.6), "ortho_scale": 22.0, "rot_x": 60, "rot_z": 45,
       "resolution": (1920, 1080), "distance": 60}
CAM2 = dict(CAM, target=(1.62, 0.5, 3.4), ortho_scale=24.0)
CAM3 = dict(CAM, target=(1.65, 0.5, 3.47))   # back to game scale (22 m)


def build(rnd=1):
    kit.reset_scene()
    scene = bpy.context.scene
    rng = random.Random(1912)
    if rnd >= 2:
        pa.SIMPLE.update({"small": 0.08, "scale_mul": 0.45 if rnd == 2 else 0.3, "joints": 0.45})
    M = pa.materials()
    if rnd >= 2:
        pa.r2_materials(M)
    coll = kit.get_collection("Painted")
    props = kit.get_collection("Props") if rnd >= 2 else coll
    pa.ground(coll, M)
    for i, x0 in enumerate((-15.0, -10.0, -5.0, 0.0, 5.0, 10.0)):
        pa.facade_module(coll, M, x0, door=(i == 3), lit=rng)
        if rnd >= 2:
            pa.roof(coll, M, x0, rng)
    pa.gas_lamp(props, M, (1.6, 0.55))
    pa.crates_and_barrel(props, M, (-0.9, 1.15), rng)
    if rnd >= 2:
        # mirror puddle where the lantern's reflection lands for this camera
        pa.mirror_puddle(coll, M, (4.9, -2.75), 1.25, 2.3)
        pa.lighting_r2(M)
        # glass, lantern and the mirror puddle stay crisp: no strokes on them
        keep = kit.get_collection("NoStroke")
        glassy = {M[k].name for k in ("glass_lit", "glass_dark", "skyglass", "lantern", "mirror")}
        for c in (coll, props):
            for o in list(c.objects):
                if o.type == "MESH" and o.data.materials and o.data.materials[0].name in glassy:
                    c.objects.unlink(o)
                    keep.objects.link(o)
    else:
        pa.lighting(M)
    cam = kit.setup_camera({1: CAM, 2: CAM2, 3: CAM3}[rnd])
    kit.setup_render(64)
    vs = scene.view_settings
    if not kit.safe_set(vs, "view_transform", "AgX"):
        vs.view_transform = "Filmic"
    kit.safe_set(vs, "look", "AgX - Base Contrast")
    vs.exposure = 0.6
    return cam, coll, props


def compositor(grain=0.05):
    import npr_look
    npr_look.setup_compositor({"kuwahara": None, "bloom": {"threshold": 1.0, "strength": 0.35, "size": 0.8},
                               "grade": None, "grain": grain})


def render(path):
    scene = bpy.context.scene
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t
    print(f"[render] {os.path.basename(path)}  {dt:.1f}s")
    return dt


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="all")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--save-blend", default=None)
    ap.add_argument("--round", type=int, default=1)
    a = ap.parse_args(argv)
    if a.round == 2:
        return round2(a)
    if a.round == 3:
        return round3(a)
    if a.round in (4, 5):
        return round3(a, dressed=a.round)
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    cam, coll, _ = build()
    bpy.context.scene.eevee.taa_render_samples = a.samples
    compositor()
    print(f"[build] {time.time() - t0:.1f}s")
    times = {}
    base = os.path.join(OUT, "base.png")
    if a.variant in ("all", "base") or not os.path.exists(base):
        times["base"] = render(base)
    if a.variant in ("all", "strokes", "strong"):
        strokes = bs.add_strokes(coll, cam, base, bs.STYLES["normal"])
        for name in ("strokes", "strong"):
            if a.variant not in ("all", name):
                continue
            st = bs.STYLES["normal" if name == "strokes" else "strong"]
            bs.restyle(strokes, st)
            layer = os.path.join(OUT, f"{name}_layer.png")
            times[name] = render(layer)
            bs.over(base, layer, os.path.join(OUT, f"{name}.png"), st["keep_edges"])
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    print("[done] " + "  ".join(f"{k}={v:.1f}s" for k, v in times.items()))


def round2(a):
    out = os.path.join(OUT, "r2")
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    cam, coll, props = build(2)
    bpy.context.scene.eevee.taa_render_samples = a.samples
    vs = bpy.context.scene.view_settings
    vs.exposure = 0.85
    kit.safe_set(vs, "look", "AgX - Punchy")
    compositor()
    import npr_look  # noqa: F401  (a touch more saturation, Disco's colour is rich)
    ng = bpy.context.scene.compositing_node_group
    hs = ng.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 1.18
    rl = [n for n in ng.nodes if n.bl_idname == "CompositorNodeRLayers"][0]
    link = [l for l in ng.links if l.from_node == rl][0]
    to = link.to_socket
    ng.links.new(rl.outputs["Image"], hs.inputs["Image"])
    ng.links.new(hs.outputs["Image"], to)
    print(f"[build] {time.time() - t0:.1f}s")
    times = {}
    base = os.path.join(out, "base.png")
    times["base"] = render(base)
    bs.add_strokes(coll, cam, base, bs.STYLES["r2"], extra=[(props, bs.STYLES["r2_props"])])
    layer = os.path.join(out, "strokes_layer.png")
    times["strokes"] = render(layer)
    bs.over(base, layer, os.path.join(out, "r2.png"), bs.STYLES["r2"]["keep_edges"])
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    print("[done] " + "  ".join(f"{k}={v:.1f}s" for k, v in times.items()))


def round3(a, dressed=False):
    """Round 2 without strokes (Ellis's pick), refined. dressed=True is round 4:
    + free CC0 assets (restyled), posters, moss, dirt, litter."""
    tag = f"r{dressed}" if dressed else "r3"
    out = os.path.join(OUT, tag)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    pa.SIMPLE_R3 = True
    cam, coll, props = build(3)
    pa.round3_polish({"glass_lit": bpy.data.materials["A_glass_lit"]})
    pa.round3_extras(None, coll)
    if dressed:
        import dressing
        dressing.ROUND = dressed
        names = {"brick": "A_brick", "cobble": "A_cobble", "stone": "A_stone", "wood": "A_wood",
                 "wood_dark": "A_wood_dark", "teal": "A_teal_paint", "flags": "A_flags",
                 "roof": "A_roof_r2", "iron": "A_iron"}
        dressing.dress({k: bpy.data.materials[v] for k, v in names.items()}, coll)
    bpy.context.scene.eevee.taa_render_samples = a.samples
    vs = bpy.context.scene.view_settings
    vs.exposure = 0.85
    kit.safe_set(vs, "look", "AgX - Punchy")
    compositor()
    ng = bpy.context.scene.compositing_node_group
    hs = ng.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 1.18
    rl = [n for n in ng.nodes if n.bl_idname == "CompositorNodeRLayers"][0]
    to = [l for l in ng.links if l.from_node == rl][0].to_socket
    ng.links.new(rl.outputs["Image"], hs.inputs["Image"])
    ng.links.new(hs.outputs["Image"], to)
    print(f"[build] {time.time() - t0:.1f}s")
    t = render(os.path.join(out, tag + ".png"))
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    print(f"[done] r3={t:.1f}s")


main()
