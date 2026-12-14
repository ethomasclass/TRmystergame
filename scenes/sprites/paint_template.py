"""Paint templates for Flow: the 3D character as a flat clay figure with ink outline and guide lines,
seen by the same orthographic front / side / back cameras the 1:1 template projection uses.

Writes, per character, into <out>/<char>/:
  panel_front.png, panel_side.png, panel_back.png   (640x1080 each, opaque mid-grey)
  template.json   (the camera of each panel: world centre, axis, metres per pixel, the face box)
compose_templates.py then lays the three panels on one 1920x1080 sheet and adds the face guide marks.

  BMC_STYLE=ink BMC_CHAR=taft blender -b -P paint_template.py -- --out <dir>
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import template_sheet as ts  # noqa: E402
import painted_sprites as ps  # noqa: E402

PW, PH = 640, 1080


def clay(body, rig):
    nb = ps.painted(body, rig)          # same geometry steps as the sprites (face smoothing, head stand-in, outline)
    nb.hide_render = True
    c = bpy.data.materials.new("clay")
    c.use_nodes = True
    nt = c.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.62, 0.62, 0.62, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        for k, m in enumerate(o.data.materials):
            if m and m.name.startswith("painted_proj"):
                o.data.materials[k] = c
    return nb


def bounds():
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            w = ev.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        ev.to_mesh_clear()
    return lo, hi


def face_box():
    """front-view box of the face: chin to top of skull, cheek to cheek (skin verts only)"""
    o = next(o for o in bpy.data.objects if o.type == "MESH" and "body" in o.vertex_groups and not o.hide_render and o.name == "Human")
    gi = o.vertex_groups["body"].index
    pts = [o.matrix_world @ v.co for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    zt, zb = max(p.z for p in pts), min(p.z for p in pts)
    chin = zb + (zt - zb) * 0.87
    head = [p for p in pts if p.z > chin]
    return {"x0": min(p.x for p in head), "x1": max(p.x for p in head), "z0": chin, "z1": max(p.z for p in head)}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.join(argv[argv.index("--out") + 1], os.environ.get("BMC_CHAR", "detective"))
    os.makedirs(out, exist_ok=True)
    body, rig, nb = ts.setup(2, painted=clay)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = PW, PH, 100
    sc.render.film_transparent = False
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.215, 0.215, 0.215, 1)   # mid-grey on screen
    sc.view_settings.view_transform = "Standard"
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 1.6
    fs = bpy.context.view_layer.freestyle_settings
    fs.crease_angle = math.radians(128)
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("guides")
    ls.select_by_visibility = True
    ls.select_silhouette, ls.select_border, ls.select_crease = False, True, True
    ls.linestyle.color = (0.16, 0.15, 0.14)
    ls.linestyle.thickness = 1.6
    bpy.context.view_layer.update()
    lo, hi = bounds()
    lo.z = max(lo.z, -0.02)
    mpp = (hi.z - lo.z) * 1.08 / PH
    cz = (hi.z + lo.z) / 2
    cd = bpy.data.cameras.new("tplcam"); cd.type = "ORTHO"; cd.ortho_scale = PH * mpp
    cam = bpy.data.objects.new("tplcam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    # each view: camera position, rotation, and the world axis that runs left-to-right on screen
    views = {
        "front": ((cx, -30, cz), (90, 0, 0), "x", cx),
        "side": ((-30, cy, cz), (90, 0, -90), "-y", -cy),
        "back": ((cx, 30, cz), (90, 0, 180), "-x", -cx),
    }
    meta = {"char": os.environ.get("BMC_CHAR"), "panel": [PW, PH], "sheet": [3 * PW, PH], "m_per_px": mpp, "z_centre": cz, "views": {}}
    for k, (name, (loc, rot, axis, hc)) in enumerate(views.items()):
        cam.location = loc
        cam.rotation_euler = tuple(math.radians(a) for a in rot)
        sc.render.filepath = os.path.join(out, f"panel_{name}.png")
        bpy.ops.render.render(write_still=True)
        meta["views"][name] = {"axis": axis, "h_centre": hc, "panel_x": k * PW}
    meta["face"] = face_box()
    meta["box"] = {"lo": list(lo), "hi": list(hi)}
    json.dump(meta, open(os.path.join(out, "template.json"), "w"), indent=1)
    print("[template] done", meta["char"], round(mpp * 1000, 3), "mm/px")


if __name__ == "__main__":
    main()
