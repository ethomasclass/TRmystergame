"""Ink-only pass for the painted look: the Line Art strokes on a transparent
background, same camera as the beauty.  Used by hybrid_paint.py to keep our
lines (and so our geometry) on top of a Flow paint-over.

  blender -b -P BullMooseCase/scenes/npr_lines.py -- [--preset v3] [--out PATH]
"""
import argparse
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blockout_kit as kit  # noqa: E402
import gilpatrick as loc  # noqa: E402
import npr_look  # noqa: E402

ROOT = os.path.dirname(HERE)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", default="v3")
    ap.add_argument("--out", default=os.path.join(ROOT, "renders", "gilpatrick", "npr3", "lines.png"))
    a = ap.parse_args(argv)
    L = loc.LOCATION
    L["camera"] = dict(L["cameras"]["close"])
    cam = kit.build_location(L)
    npr_look.apply(L, preset=a.preset)
    scene = bpy.context.scene
    kit.setup_render(1)
    hold = bpy.data.materials.new("PASS_holdout")
    hold.use_nodes = True
    nt = hold.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], out.inputs["Surface"])
    for o in scene.objects:
        if o.type in ("MESH", "CURVE", "FONT"):
            if o.get("is_fog"):
                o.hide_render = True
                continue
            for slot in o.material_slots:
                slot.material = hold
            if not o.material_slots:
                o.data.materials.append(hold)
    scene.camera = cam
    scene.render.film_transparent = True
    scene.render.use_compositing = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = os.path.abspath(a.out)
    bpy.ops.render.render(write_still=True)
    print("[lines]", a.out)


main()
