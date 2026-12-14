"""Character profiles for the painted sprites: one MPFB body + clothes +
our own coat skirt and hats per character.  The look comes from projecting
that character's Flow turnaround (flow/in/sprites/bmc_<name>_turnaround.png),
so geometry only has to give the right silhouette.

  BMC_CHAR=otto blender -b -P painted_sprites.py -- --anims idle,walk,talk
"""
import math

import bmesh
import bpy

import mpfb_detective as md
from bl_ext.user_default.mpfb.services.humanservice import HumanService

MALE = {"gender": 1.0, "age": 0.55, "muscle": 0.5, "weight": 0.55, "proportions": 0.6, "height": 0.72,
        "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}

# skirt: (waist frac, hem frac, flare) of body height, or None.  hat: fedora01 | cap | flatcap | bighat
PROFILES = {
    "detective": dict(macro={}, clothes=["male_elegantsuit01", "shoes02"], hat="fedora01", skirt=(0.56, 0.27, 1.0)),
    "otto": dict(macro={"age": 0.78, "weight": 0.75, "height": 0.62}, clothes=["male_elegantsuit01", "shoes02"],
                 hat="cap", skirt=(0.56, 0.40, 0.7)),
    "police": dict(macro={"age": 0.5, "muscle": 0.65, "height": 0.8}, clothes=["male_elegantsuit01", "shoes02"],
                   hat="cap", skirt=(0.56, 0.30, 0.9)),
    "worker": dict(macro={"age": 0.42, "weight": 0.4, "height": 0.66}, clothes=["male_elegantsuit01", "shoes02"],
                   hat="flatcap", skirt=None),
    "gent": dict(macro={"age": 0.75, "weight": 0.85, "height": 0.66}, clothes=["male_elegantsuit01", "shoes02"],
                 hat="fedora01", skirt=(0.56, 0.27, 1.1)),
    "clerk": dict(macro={"age": 0.6, "weight": 0.4, "height": 0.68}, clothes=["male_elegantsuit01", "shoes02"],
                  hat=None, skirt=None),
    "schrank": dict(macro={"age": 0.55, "weight": 0.85, "height": 0.62, "muscle": 0.45}, clothes=["male_elegantsuit01", "shoes02"],
                    hat=None, skirt=(0.56, 0.42, 1.0)),
    "taft": dict(macro={"age": 0.55, "weight": 1.0, "height": 0.7, "muscle": 0.4}, clothes=["male_elegantsuit01", "shoes02"],
                 hat=None, skirt=(0.56, 0.47, 0.15)),   # a sack suit jacket to the hip, not a frock coat
    "morgan": dict(macro={"age": 0.85, "weight": 0.75, "height": 0.62, "muscle": 0.4}, clothes=["male_elegantsuit01", "shoes02"],
                   hat="tophat", skirt=(0.56, 0.36, 1.05)),
    "baer": dict(macro={"age": 0.75, "weight": 0.3, "height": 0.72, "muscle": 0.4}, clothes=["male_elegantsuit01", "shoes02"],
                 hat=None, skirt=(0.56, 0.38, 1.0)),
    "armour": dict(macro={"age": 0.45, "weight": 0.8, "height": 0.64, "muscle": 0.45}, clothes=["male_elegantsuit01", "shoes02"],
                   hat="bowler", skirt=None),
    "sergeant": dict(macro={"age": 0.7, "weight": 0.9, "height": 0.66, "muscle": 0.6}, clothes=["male_elegantsuit01", "shoes02"],
                     hat="cap", skirt=(0.56, 0.28, 1.15)),
    "editor": dict(macro={"age": 0.62, "weight": 0.5, "height": 0.7}, clothes=["male_elegantsuit01", "shoes02"],
                   hat=None, skirt=None),
    "operator": dict(macro={"gender": 0.0, "age": 0.4, "weight": 0.45, "height": 0.48},
                     clothes=["female_elegantsuit01", "shoes02"], hat=None, skirt=(0.58, 0.1, 1.7)),
    "woman": dict(macro={"gender": 0.0, "age": 0.45, "weight": 0.45, "height": 0.45},
                  clothes=["female_elegantsuit01", "shoes02"], hat="bighat", skirt=(0.58, 0.035, 2.2)),
}


# per-character build on top of the MPFB macros: a lattice before the armature reshapes the rest body
# (width = whole-body x scale; belly/chest/hip = extra girth bumps; depth = front-back girth; head; stoop = forward lean of the upper body)
BODY = {
    "taft": dict(width=1.58, belly=0.7, chest=0.2, hip=0.25, depth=1.1, head=1.12),
    "morgan": dict(width=1.42, belly=0.3, chest=0.4, depth=0.6, head=1.1, stoop=0.05),
    "armour": dict(width=1.16, belly=0.15, chest=0.08, depth=0.2, head=1.04),
    "baer": dict(width=0.86, depth=-0.08, head=1.02, stoop=0.03),
    "clerk": dict(width=0.92, depth=-0.06),
    "sergeant": dict(width=1.2, chest=0.18, belly=0.12, depth=0.2, head=1.04),
    "editor": dict(width=1.08, belly=0.24, depth=0.25),
    "operator": dict(width=0.95),
    "police": dict(width=1.1, chest=0.12, depth=0.1),
    "worker": dict(width=0.94),
}


def shape_body(name):
    import math
    from mathutils import Vector
    B = BODY.get(name)
    if not B:
        return
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    pad = Vector((0.3, 0.3, 0.05))
    lo, hi = lo - pad, hi + pad
    lat = bpy.data.lattices.new("girth")
    lat.points_u, lat.points_v, lat.points_w = 5, 5, 14
    lo_ = bpy.data.objects.new("girth", lat)
    bpy.context.scene.collection.objects.link(lo_)
    lo_.location = (lo + hi) / 2
    lo_.scale = hi - lo
    H = hi.z - lo.z
    g = lambda h, c, s: math.exp(-((h - c) / s) ** 2)
    for pt in lat.points:
        x, y, z = pt.co
        h = ((z + 0.5) * (hi.z - lo.z) + lo.z - 0.0) / H      # 0 feet .. 1 crown (roughly)
        torso = B.get("belly", 0) * g(h, 0.55, 0.1) + B.get("chest", 0) * g(h, 0.7, 0.07) + B.get("hip", 0) * g(h, 0.48, 0.06)
        sx = B.get("width", 1.0) * (1 + torso)
        sy = (1 + B.get("depth", 0) * (g(h, 0.55, 0.12) + 0.4 * g(h, 0.7, 0.08)))
        if h > 0.86:   # the head: back toward 1x width (plus its own scale), so it is not stretched with the body
            k = min(1, (h - 0.86) / 0.04)
            hs = B.get("head", 1.0)
            sx = sx * (1 - k) + hs * k
            sy = sy * (1 - k) + hs * k
        nx, ny, nz = x * sx, y * sy, z
        st = B.get("stoop", 0)
        if st and h > 0.68:   # lean forward (MPFB faces -y) and drop a touch
            a = st * (h - 0.68) / 0.32
            dz = (h - 0.68) * H / lo_.scale.z
            ny -= math.sin(a) * dz * lo_.scale.z / lo_.scale.y
            nz -= (1 - math.cos(a)) * dz
        pt.co_deform = (nx, ny, nz)
    for o in objs:
        m = o.modifiers.new("girth", "LATTICE")
        m.object = lo_
        o.modifiers.move(o.modifiers.find("girth"), 0)
    print(f"[chars] body shaped: {name} {B}")


def build(name="detective"):
    P = PROFILES[name]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    macro = dict(MALE, **P["macro"])
    body = HumanService.create_human(macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    assets = [("clothes", c) for c in P["clothes"]] + [("eyebrows", "eyebrow001"), ("hair", "short02")]
    if P["hat"] == "fedora01":
        assets.append(("clothes", "fedora01"))
    for kind, a in assets:
        try:
            HumanService.add_mhclo_asset(md.asset(kind, a), body,
                                         asset_type=kind.capitalize().rstrip("s") if kind != "clothes" else "Clothes",
                                         subdiv_levels=0)
        except Exception as e:
            print("[chars] asset failed", a, e)
    if P["skirt"]:
        skirt(body, rig, *P["skirt"])
    if P["hat"] in ("cap", "flatcap", "bighat", "tophat", "bowler"):
        hat(body, rig, P["hat"])
    shape_body(name)
    return body, rig


def body_points(body):
    """The body as it really is (macro shape keys + masks applied), in object space."""
    off = [m for m in body.modifiers if m.name.startswith("Delete") and m.show_viewport]
    for m in off:
        m.show_viewport = False
    bpy.context.view_layer.update()
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    pts = [v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    for m in off:
        m.show_viewport = True
    return pts


def skirt(body, rig, waist_f, hem_f, flare):
    """md.coat_skirt generalised: waist/hem heights and how much it flares."""
    P = body_points(body)
    zs = [c.z for c in P]
    H = max(zs) - min(zs)
    waist, hem = waist_f * H, hem_f * H
    lo = max(hem, 0.27 * H)                       # fit to the hips/thighs, not the ankles
    band = [c for c in P if lo < c.z < waist and abs(c.x) < 0.2]
    cx = (max(c.x for c in band) + min(c.x for c in band)) / 2
    cy = (max(c.y for c in band) + min(c.y for c in band)) / 2
    hx = (max(c.x for c in band) - min(c.x for c in band)) / 2
    hy = (max(c.y for c in band) - min(c.y for c in band)) / 2
    bm = bmesh.new()
    seg, rings = 20, 8
    vs = []
    for r in range(rings):
        t = r / (rings - 1)
        z = waist + (hem - waist) * t
        rx = hx * 0.93 + 0.03 + 0.06 * t * flare
        ry = hy * 0.8 + 0.035 + 0.07 * t * flare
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
    ob.modifiers.new("thick", "SOLIDIFY").thickness = 0.012
    gp, gl, gr = (ob.vertex_groups.new(name=n) for n in ("pelvis", "thigh_l", "thigh_r"))
    long_ = hem_f < 0.15                          # a long skirt follows the legs less, or it tears
    for v in me.vertices:
        t = (waist - v.co.z) / (waist - hem)
        side = max(-1.0, min(1.0, (v.co.x - cx) / max(0.05, hx * 0.7)))
        leg = min(1.0, t * 1.1) * (0.35 + 0.65 * abs(side)) * (0.55 if long_ else 1.0)
        gp.add([v.index], 1.0 - leg, "REPLACE")
        (gl if side > 0 else gr).add([v.index], leg, "REPLACE")
    arm = ob.modifiers.new("rig", "ARMATURE")
    arm.object = rig
    ob.parent = rig
    return ob


def hat(body, rig, kind):
    """Peaked cap, flat cap or wide-brimmed hat, skinned to the head bone."""
    skin = body_points(body)
    top = max(c.z for c in skin)
    head = [c for c in skin if c.z > top - 0.06]
    cx = sum(c.x for c in head) / len(head)
    cy = sum(c.y for c in head) / len(head)
    ring_pts = [c for c in skin if top - 0.075 < c.z < top - 0.045]
    dists = sorted(((c.x - cx) ** 2 + (c.y - cy) ** 2) ** 0.5 for c in ring_pts)
    r = dists[int(0.9 * (len(dists) - 1))] if dists else 0.09
    print("[chars] head radius", round(r, 3))
    bm = bmesh.new()
    seg = 24

    def ring(rad_x, rad_y, z, oy=0.0):
        return [bm.verts.new((cx + rad_x * math.cos(2 * math.pi * k / seg), cy + oy + rad_y * math.sin(2 * math.pi * k / seg), z))
                for k in range(seg)]

    def bridge(a, b):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))

    def cap_top(a):
        bm.faces.new(a)

    z0 = top - 0.055
    if kind == "cap":           # band + flat crown a little wider at the top + visor at the front (-Y)
        r0 = ring(r * 1.05, r * 1.08, z0)
        r1 = ring(r * 1.05, r * 1.1, z0 + 0.05)
        r2 = ring(r * 1.22, r * 1.25, z0 + 0.085, -0.01)
        bridge(r0, r1)
        bridge(r1, r2)
        cap_top(r2)
        vis = [bm.verts.new((cx + r * 0.9 * math.cos(a), cy - r * 1.05 - 0.055 * math.sin(a) ** 0.5 * 0 - 0.06 * math.sin(a), z0 + 0.004 - 0.012 * math.sin(a)))
               for a in [math.pi * k / 10 for k in range(11)]]
        base = [bm.verts.new((cx + r * 0.9 * math.cos(a), cy - r * 1.02 * math.sin(a), z0 + 0.006)) for a in [math.pi * k / 10 for k in range(11)]]
        for k in range(10):
            bm.faces.new((base[k], base[k + 1], vis[k + 1], vis[k]))
    elif kind == "flatcap":     # low soft crown pulled forward over a short peak
        r0 = ring(r * 1.06, r * 1.1, z0)
        r1 = ring(r * 1.15, r * 1.25, z0 + 0.04, -0.02)
        r2 = ring(r * 0.7, r * 0.8, z0 + 0.065, -0.02)
        bridge(r0, r1)
        bridge(r1, r2)
        cap_top(r2)
        base = [bm.verts.new((cx + r * 0.85 * math.cos(a), cy - r * 1.05 * math.sin(a), z0 + 0.005)) for a in [math.pi * k / 10 for k in range(11)]]
        vis = [bm.verts.new((cx + r * 0.85 * math.cos(a), cy - r * 1.05 * math.sin(a) - 0.045 * math.sin(a), z0 - 0.008)) for a in [math.pi * k / 10 for k in range(11)]]
        for k in range(10):
            bm.faces.new((base[k], base[k + 1], vis[k + 1], vis[k]))
    elif kind == "bowler":      # bowler: firm round crown, clear narrow brim turned up at the sides
        rb = [bm.verts.new((cx + r * 1.5 * math.cos(2 * math.pi * k / seg), cy + 0.005 + r * 1.55 * math.sin(2 * math.pi * k / seg),
                            z0 + 0.012 + 0.012 * math.cos(2 * math.pi * k / seg) ** 2)) for k in range(seg)]
        r0 = ring(r * 1.06, r * 1.09, z0 + 0.012, 0.005)
        bridge(rb, r0)
        prev = r0
        for t in (0.35, 0.6, 0.8, 0.93, 1.0):   # dome: straight-ish sides, rounded top, about 13 cm tall
            a = t * math.pi / 2
            rr = math.cos(a) ** 0.6
            nxt = ring(r * 1.08 * rr + 0.004, r * 1.1 * rr + 0.004, z0 + 0.012 + 0.12 * math.sin(a), 0.005)
            bridge(prev, nxt)
            prev = nxt
        cap_top(prev)
    elif kind == "tophat":      # silk top hat: narrow curled brim, tall straight crown
        rb = ring(r * 1.32, r * 1.36, z0 + 0.025, 0.02)   # worn on the back of the head, so the face shows from above
        r0 = ring(r * 1.02, r * 1.05, z0 + 0.025, 0.02)
        r1 = ring(r * 1.08, r * 1.1, z0 + 0.19, 0.03)
        cap_top(rb)
        bridge(r0, r1)
        cap_top(r1)
    else:                       # bighat: wide brim + tall crown, tipped back a touch
        rb = ring(r * 2.3, r * 2.2, z0 + 0.02)
        r0 = ring(r * 1.1, r * 1.1, z0 + 0.02)
        r1 = ring(r * 1.15, r * 1.15, z0 + 0.13)
        cap_top(rb)
        bridge(r0, r1)
        cap_top(r1)
    me = bpy.data.meshes.new(kind)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(kind, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    g = ob.vertex_groups.new(name="head")
    g.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    arm = ob.modifiers.new("rig", "ARMATURE")
    arm.object = rig
    ob.parent = rig
    return ob
