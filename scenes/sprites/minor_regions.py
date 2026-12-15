"""Region maps (body part per pixel, for colour matching) for the minor figures; region_frames.py with the minor builds.
  BMC_STYLE=ink BMC_CHAR=newsboy blender -b -P minor_regions.py -- --out templates/regions/newsboy --anims idle,walk
(Built from minor_template.py.) Pose frames for the minor figures (townsfolk + the man in the grey coat), same as sprite_template.py
but with their builds added at run time, so characters.py itself is untouched.
  BMC_CHAR=newsboy blender -b -P minor_template.py -- --out <dir> --anim walk --scale 4
Adds: profiles + body builds, custodian helmet, pillbox cap, bib aprons, satchel.  Plain grey clay +
ink line (no Flow views needed).  minor_sheets.py runs it for every figure and lays out the sheets."""
import math
import os
import runpy
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import characters as C  # noqa: E402
import mpfb_detective as md  # noqa: E402
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402

SUIT, SHIRT = ["male_elegantsuit01", "shoes02"], ["male_casualsuit01", "shoes03"]
# apron: (top frac, hem frac) of body height.  extra: list of extra bits
MINOR = {
    "newsboy": dict(macro={"age": 0.25, "height": 0.85, "weight": 0.4, "muscle": 0.35, "proportions": 0.5},
                    clothes=["male_elegantsuit01", "shoes03"], hat="flatcap", skirt=None, extra=["satchel"]),
    "patrolman": dict(macro={"age": 0.5, "muscle": 0.62, "weight": 0.6, "height": 0.78}, clothes=SUIT,
                      hat="helmet", skirt=(0.56, 0.43, 0.6), extra=["belt"]),
    "bellhop": dict(macro={"age": 0.34, "weight": 0.4, "height": 0.66}, clothes=SUIT, hat="pillbox", skirt=None, extra=[]),
    "pullman_porter": dict(macro={"age": 0.68, "weight": 0.55, "height": 0.68, "race": {"asian": 0.0, "caucasian": 0.0, "african": 1.0}},
                           clothes=SUIT, hat="cap", skirt=None, extra=[]),
    "typesetter": dict(macro={"age": 0.78, "weight": 0.45, "height": 0.64}, clothes=SHIRT, hat="flatcap", skirt=None,
                       extra=[("apron", 0.72, 0.27)]),
    "packing_worker": dict(macro={"age": 0.45, "weight": 0.5, "muscle": 0.62, "height": 0.7}, clothes=SHIRT, hat="flatcap",
                           skirt=None, extra=[("apron", 0.74, 0.2)]),
    "greycoat": dict(macro={"age": 0.5, "weight": 0.4, "height": 0.74}, clothes=SUIT, hat="bowler", skirt=(0.56, 0.27, 1.0), extra=[]),
}
BODY = {"patrolman": dict(width=1.08, chest=0.1, depth=0.1), "bellhop": dict(width=0.94), "greycoat": dict(width=0.93),
        "typesetter": dict(width=0.95, stoop=0.04), "packing_worker": dict(width=1.04, chest=0.06), "newsboy": dict(width=0.95, head=1.1)}
C.PROFILES.update(MINOR)
C.BODY.update(BODY)


def _obj(name, bm, rig, groups):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for gname, fn in groups.items():
        g = ob.vertex_groups.new(name=gname)
        for v in me.vertices:
            w = fn(v.co)
            if w > 0:
                g.add([v.index], w, "REPLACE")
    a = ob.modifiers.new("rig", "ARMATURE"); a.object = rig; ob.parent = rig
    return ob


def head_ring(body):
    skin = C.body_points(body)
    top = max(c.z for c in skin)
    head = [c for c in skin if c.z > top - 0.06]
    cx = sum(c.x for c in head) / len(head); cy = sum(c.y for c in head) / len(head)
    ring = [c for c in skin if top - 0.075 < c.z < top - 0.045]
    d = sorted(((c.x - cx) ** 2 + (c.y - cy) ** 2) ** 0.5 for c in ring)
    return top, cx, cy, (d[int(0.9 * (len(d) - 1))] if d else 0.09)


def hat2(body, rig, kind):
    top, cx, cy, r = head_ring(body)
    bm = bmesh.new(); seg = 24
    ring = lambda rx, ry, z, oy=0.0: [bm.verts.new((cx + rx * math.cos(2 * math.pi * k / seg), cy + oy + ry * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]

    def bridge(a, b):
        for k in range(seg):
            j = (k + 1) % seg; bm.faces.new((a[k], a[j], b[j], b[k]))
    z0 = top - 0.06
    if kind == "helmet":      # custodian helmet: narrow brim, tall dome, small comb and badge plate at the front
        rb = ring(r * 1.38, r * 1.45, z0 - 0.005)
        prev = ring(r * 1.08, r * 1.12, z0)
        bridge(rb, prev)
        for t in (0.3, 0.55, 0.75, 0.88, 0.96, 1.0):
            a = t * math.pi / 2; rr = math.cos(a) ** 0.7
            nxt = ring(r * 1.1 * rr + 0.006, r * 1.16 * rr + 0.006, z0 + 0.05 + 0.2 * math.sin(a))
            bridge(prev, nxt); prev = nxt
        bm.faces.new(prev)
        bmesh.ops.create_cube(bm, size=1.0, matrix=__import__("mathutils").Matrix.LocRotScale(
            (cx, cy - r * 1.16, z0 + 0.075), None, (0.045, 0.012, 0.05)))
    else:                     # pillbox: short straight drum, flat top
        r0 = ring(r * 1.0, r * 1.04, z0 + 0.03, 0.0)
        r1 = ring(r * 1.0, r * 1.04, z0 + 0.105, 0.0)
        bridge(r0, r1); bm.faces.new(r1); bm.faces.new(list(reversed(r0)))
    ob = _obj(kind, bm, rig, {"head": lambda co: 1.0})
    ob.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    ob.modifiers.move(ob.modifiers.find("thick"), 0)
    return ob


def apron(body, rig, top_f, hem_f):
    """Bib apron: a front-only half shell from the chest to below the knee, skinned like the coat skirt."""
    P = C.body_points(body)
    zs = [c.z for c in P]; z_lo = min(zs); H = max(zs) - z_lo
    waist = z_lo + 0.56 * H
    bm = bmesh.new(); rows = []
    zt, zh = z_lo + top_f * H, z_lo + hem_f * H
    n = 10
    for i in range(n):
        t = i / (n - 1); z = zt + (zh - zt) * t
        band = [c for c in P if abs(c.z - z) < 0.03 and abs(c.x) < 0.22]
        if z < z_lo + 0.5 * H:   # below the hips the apron hangs straight from the hips
            band = [c for c in P if abs(c.z - (z_lo + 0.5 * H)) < 0.03 and abs(c.x) < 0.22]
        hx = (max(c.x for c in band) - min(c.x for c in band)) / 2
        front = min(c.y for c in band)
        bib = z > waist + 0.03
        half = (0.13 if bib else hx + 0.03)
        row = []
        for k in range(9):
            u = -1 + 2 * k / 8
            x = u * half
            y = front - 0.025 + (0.0 if bib else 0.06 * u * u) - (0.02 * t if not bib else 0.0)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(8):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    W = lambda co: max(0.0, min(1.0, (waist - co.z) / (waist - zh)))
    ob = _obj("apron_skirt", bm, rig, {
        "spine_03": lambda co: 1.0 if co.z > waist + 0.08 else 0.0,
        "pelvis": lambda co: 0.0 if co.z > waist + 0.08 else 1.0 - 0.8 * W(co),
        "thigh_l": lambda co: 0.4 * W(co) * (1 if co.x > 0 else 0.25),
        "thigh_r": lambda co: 0.4 * W(co) * (1 if co.x < 0 else 0.25)})
    ob.modifiers.new("thick", "SOLIDIFY").thickness = 0.01
    ob.modifiers.move(ob.modifiers.find("thick"), 0)
    return ob


def satchel(body, rig):
    """Newspaper bag on the left hip (the strap is left to the painter)."""
    P = C.body_points(body)
    zs = [c.z for c in P]; z_lo = min(zs); H = max(zs) - z_lo
    hip = [c for c in P if abs(c.z - (z_lo + 0.5 * H)) < 0.03]
    x = max(c.x for c in hip) + 0.05
    bm = bmesh.new()
    from mathutils import Matrix
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale((x, 0.0, z_lo + 0.47 * H), None, (0.07, 0.26, 0.24)))
    return _obj("satchel", bm, rig, {"pelvis": lambda co: 1.0})


def belt(body, rig):
    P = C.body_points(body)
    zs = [c.z for c in P]; z_lo = min(zs); H = max(zs) - z_lo
    z = z_lo + 0.565 * H
    band = [c for c in P if abs(c.z - z) < 0.02 and abs(c.x) < 0.22]
    cx = (max(c.x for c in band) + min(c.x for c in band)) / 2; cy = (max(c.y for c in band) + min(c.y for c in band)) / 2
    hx = (max(c.x for c in band) - min(c.x for c in band)) / 2 + 0.045; hy = (max(c.y for c in band) - min(c.y for c in band)) / 2 + 0.045
    bm = bmesh.new(); seg = 20
    a = [bm.verts.new((cx + hx * math.cos(2 * math.pi * k / seg), cy + hy * math.sin(2 * math.pi * k / seg), z - 0.025)) for k in range(seg)]
    b = [bm.verts.new((cx + hx * math.cos(2 * math.pi * k / seg), cy + hy * math.sin(2 * math.pi * k / seg), z + 0.025)) for k in range(seg)]
    for k in range(seg):
        j = (k + 1) % seg; bm.faces.new((a[k], a[j], b[j], b[k]))
    return _obj("belt", bm, rig, {"pelvis": lambda co: 1.0})


_build = C.build


def build(name="detective"):
    if name not in MINOR:
        return _build(name)
    P = C.PROFILES[name]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    macro = dict(C.MALE, **P["macro"])
    body = HumanService.create_human(macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    for kind, a in [("clothes", c) for c in P["clothes"]] + [("eyebrows", "eyebrow001"), ("hair", "short02")]:
        try:
            HumanService.add_mhclo_asset(md.asset(kind, a), body, asset_type=kind.capitalize().rstrip("s") if kind != "clothes" else "Clothes",
                                         subdiv_levels=0)
        except Exception as e:
            print("[minor] asset failed", a, e)
    if P["skirt"]:
        C.skirt(body, rig, *P["skirt"])
    if P["hat"] in ("cap", "flatcap", "bowler"):
        C.hat(body, rig, P["hat"])
    elif P["hat"]:
        hat2(body, rig, P["hat"])
    for e in P["extra"]:
        if isinstance(e, tuple) and e[0] == "apron":
            apron(body, rig, e[1], e[2])
        elif e == "satchel":
            satchel(body, rig)
        elif e == "belt":
            belt(body, rig)
    C.shape_body(name)
    return body, rig


C.build = build


def clay(body, rig):
    """Grey clay + ink line, as paint_template.clay, without the painted-view projection."""
    import painted_sprites as ps
    import template_sheet as ts
    for o in bpy.data.objects:
        if o.type == "MESH" and ("eyebrow" in o.name or "short02" in o.name):
            o.hide_render = True
    ps.smooth_face()
    c = bpy.data.materials.new("clay"); c.use_nodes = True
    nt = c.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.62, 0.62, 0.62, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs["Surface"])
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.materials.clear(); o.data.materials.append(c)
            for poly in o.data.polygons:
                poly.use_smooth = True
    ps.ink_outline(float(os.environ.get("BMC_INKW", "0.022")))
    nb = ts.notebook(rig, c); nb.hide_render = True
    return nb


import paint_template as pt  # noqa: E402
pt.clay = clay
runpy.run_path(os.path.join(HERE, "region_frames.py"), run_name="__main__")
