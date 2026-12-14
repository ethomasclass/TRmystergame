"""Blockout kit for the Bull Moose Case isometric locations.

Shared builders used by every location script (gilpatrick.py is the first).
A location script describes its place as plain data (buildings, sidewalks,
lamps, props, camera) and calls build_location() and render_passes().

Conventions
  * metres, Z up, ground at z = 0
  * the iso camera looks toward -X/+Y, so the faces that read on screen are
    the -Y and +X faces of each building
  * walkable objects carry the custom property  obj["walkable"] = True ;
    the walkmask pass renders those white and everything else black
  * three passes: beauty.png, depth.png (near = white), walkmask.png
"""

import math
import os
import random
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

import painted_materials

UP = Vector((0, 0, 1))

# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------


def safe_set(obj, attr, value):
    """Set an RNA property only if this Blender build has it."""
    if hasattr(obj, attr):
        try:
            setattr(obj, attr, value)
            return True
        except (TypeError, ValueError, AttributeError):
            pass
    return False


def enum_keys(rna_struct, prop):
    return [i.identifier for i in rna_struct.bl_rna.properties[prop].enum_items]


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


def get_collection(name, parent=None):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(coll)
    return coll


def mesh_object(name, bm, coll, mat=None, matrix=None, walkable=False, shadow=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    if matrix is not None:
        obj.matrix_world = matrix
    if mat is not None:
        me.materials.append(mat)
    obj["walkable"] = bool(walkable)
    if not shadow:  # glowing glass must not block the light inside it
        safe_set(obj, "visible_shadow", False)
    coll.objects.link(obj)
    return obj


def box(name, size, coll, mat=None, matrix=None, center=(0, 0, 0), walkable=False,
        shadow=True):
    """Axis-aligned box of `size`, centred on `center` in the local frame."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    cx, cy, cz = center
    for v in bm.verts:
        v.co = Vector((v.co.x * sx + cx, v.co.y * sy + cy, v.co.z * sz + cz))
    return mesh_object(name, bm, coll, mat, matrix, walkable, shadow)


def box_minmax(name, lo, hi, coll, mat=None, walkable=False):
    size = [h - l for l, h in zip(lo, hi)]
    center = [(l + h) / 2 for l, h in zip(lo, hi)]
    return box(name, size, coll, mat, center=center, walkable=walkable)


def cylinder(name, radius, depth, coll, mat=None, matrix=None, segments=16,
             radius_top=None):
    """Cylinder along local Z, base at z = 0."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius,
                          radius2=radius if radius_top is None else radius_top,
                          depth=depth)
    for v in bm.verts:
        v.co.z += depth / 2
    return mesh_object(name, bm, coll, mat, matrix)


def prism(name, pts2d, y0, y1, coll, mat=None, matrix=None):
    """Extrude a convex (u, z) profile from local y0 to y1."""
    bm = bmesh.new()
    a = [bm.verts.new((u, y0, z)) for u, z in pts2d]
    b = [bm.verts.new((u, y1, z)) for u, z in pts2d]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, coll, mat, matrix)


def flat_profile(name, pts2d, y, coll, mat=None, matrix=None, shadow=False):
    bm = bmesh.new()
    vs = [bm.verts.new((u, y, z)) for u, z in pts2d]
    bm.faces.new(vs)
    return mesh_object(name, bm, coll, mat, matrix, shadow=shadow)


def arch_profile(u, z, w, h, arched=True, seg=10):
    """Window outline: rectangle w x h, bottom-centre (u, z), round top."""
    hw = w / 2
    if not arched or h <= hw:
        return [(u - hw, z), (u + hw, z), (u + hw, z + h), (u - hw, z + h)]
    spring = z + h - hw
    pts = [(u - hw, z), (u + hw, z)]
    for i in range(seg + 1):
        a = math.pi * i / seg
        pts.append((u + hw * math.cos(a), spring + hw * math.sin(a)))
    return pts


def frame_matrix(origin, outward):
    """Local frame on a wall: x runs along the wall, y points INTO the wall,
    z is up.  Proper rotation (det +1)."""
    n = Vector(outward).normalized()
    t = UP.cross(n)
    y = -n
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2] = t[r], y[r], UP[r]
    m.translation = Vector(origin)
    return m


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------


def _fresh_tree(mat):
    safe_set(mat, "use_nodes", True)
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    return nt, out


def flat_mat(name, rgb, rough=0.85, emit=None, emit_strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, out = _fresh_tree(mat)
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    if emit is not None:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(p.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (*rgb, 1)
    return mat


def emission_mat(name, rgb, strength=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, out = _fresh_tree(mat)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*rgb, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs["Emission"], out.inputs["Surface"])
    return mat


def volume_mat(name, rgb, density, anisotropy=0.3):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, out = _fresh_tree(mat)
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*rgb, 1)
    v.inputs["Density"].default_value = density
    v.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(v.outputs["Volume"], out.inputs["Volume"])
    return mat


def depth_mat(near, far):
    """Emission = 1 at `near` camera depth, 0 at `far` (linear)."""
    mat = bpy.data.materials.new("PASS_depth")
    nt, out = _fresh_tree(mat)
    cam = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = near
    mr.inputs["From Max"].default_value = far
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(cam.outputs["View Z Depth"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


class Palette:
    """Flat colours for the blockout (linear RGB)."""

    def __init__(self, p):
        self.m = {}
        for key, spec in p.items():
            kind = spec.get("kind", "flat")
            if kind == "flat":
                self.m[key] = flat_mat("M_" + key, spec["rgb"], spec.get("rough", 0.85),
                                       spec.get("emit"), spec.get("emit_strength", 0.0))
            elif kind == "emit":
                self.m[key] = emission_mat("M_" + key, spec["rgb"], spec.get("strength", 1.0))
            elif kind == "volume":
                self.m[key] = volume_mat("M_" + key, spec["rgb"], spec["density"],
                                         spec.get("anisotropy", 0.3))
            elif kind in painted_materials.MAKERS:
                self.m[key] = painted_materials.MAKERS[kind]("M_" + key, spec)
            else:
                raise ValueError(f"palette {key}: unknown kind {kind!r}")

    def __getitem__(self, k):
        return self.m[k]


# --------------------------------------------------------------------------
# buildings
# --------------------------------------------------------------------------

FACES = {
    # face: (outward normal, origin corner as a function of (x0, y0, x1, y1))
    "-Y": ((0, -1, 0), lambda x0, y0, x1, y1: (x0, y0)),
    "+X": ((1, 0, 0), lambda x0, y0, x1, y1: (x1, y0)),
    "+Y": ((0, 1, 0), lambda x0, y0, x1, y1: (x1, y1)),
    "-X": ((-1, 0, 0), lambda x0, y0, x1, y1: (x0, y1)),
}


def face_frame(b, face):
    x0, y0 = b["origin"]
    sx, sy, _ = b["size"]
    normal, corner = FACES[face]
    ox, oy = corner(x0, y0, x0 + sx, y0 + sy)
    length = sx if face in ("-Y", "+Y") else sy
    return frame_matrix((ox, oy, 0), normal), length


def build_building(b, pal, coll, rng):
    """b: dict with name, origin (x0, y0), size (sx, sy, sz), floors, wall,
    windows {face: {...}}, doors [...], cornice, bands, awnings [...]."""
    name = b["name"]
    x0, y0 = b["origin"]
    sx, sy, sz = b["size"]
    bcoll = get_collection(name, coll)
    cut_coll = get_collection(name + "_cutters", bcoll)

    shell = box_minmax(name + "_shell", (x0, y0, 0), (x0 + sx, y0 + sy, sz), bcoll, pal[b["wall"]])

    floors = b.get("floors", 1)
    floor_h = (sz - b.get("parapet", 0.0)) / floors
    inset = b.get("inset", 0.25)
    sill_mat = pal[b.get("trim", "stone")]

    for face, spec in b.get("windows", {}).items():
        m, length = face_frame(b, face)
        cols = spec["cols"]
        margin = spec.get("margin", 1.2)
        step = (length - 2 * margin) / max(cols - 1, 1)
        skip = set(map(tuple, spec.get("skip", [])))  # (floor, col)
        for fl in range(spec.get("from_floor", 0), floors):
            w = spec.get("w", 1.1)
            h = spec.get("h", 1.9) if fl > 0 else spec.get("h0", spec.get("h", 1.9))
            z = fl * floor_h + spec.get("sill", 0.9)
            for c in range(cols):
                if (fl, c) in skip:
                    continue
                u = margin + c * step
                prof = arch_profile(u, z, w, h, spec.get("arched", True))
                prism(f"{name}_cut_{face}_{fl}_{c}", prof, -0.5, inset, cut_coll, matrix=m)
                lit = rng.random() < spec.get("lit", 0.35)
                flat_profile(f"{name}_pane_{face}_{fl}_{c}", prof, inset - 0.02, bcoll,
                             pal["window_lit" if lit else "window_dark"], m)
                box(f"{name}_sill_{face}_{fl}_{c}", (w + 0.3, 0.3, 0.12), bcoll, sill_mat,
                    m, center=(u, -0.1, z - 0.06))

    for d in b.get("doors", []):
        m, _ = face_frame(b, d["face"])
        prof = arch_profile(d["u"], 0.0, d.get("w", 2.2), d.get("h", 3.2), d.get("arched", True))
        prism(f"{name}_cut_door_{d['u']}", prof, -0.5, d.get("depth", 0.8), cut_coll, matrix=m)
        flat_profile(f"{name}_door_{d['u']}", prof, d.get("depth", 0.8) - 0.02, bcoll,
                     pal[d.get("mat", "door")], m)
        if d.get("step", True):
            box(f"{name}_step_{d['u']}", (d.get("w", 2.2) + 0.8, 0.8, 0.15), bcoll,
                sill_mat, m, center=(d["u"], -0.3, d.get("step_z", 0.26)))

    _cut(shell, cut_coll)

    # string courses between floors and a cornice
    bands = b.get("bands", True)
    ov = 0.12
    if bands:
        for fl in range(1, floors):
            z = fl * floor_h
            box_minmax(f"{name}_band_{fl}", (x0 - ov, y0 - ov, z - 0.12),
                       (x0 + sx + ov, y0 + sy + ov, z + 0.08), bcoll, sill_mat)
    c = b.get("cornice")
    if c:
        o, hgt = c.get("overhang", 0.6), c.get("height", 0.7)
        box_minmax(f"{name}_cornice", (x0 - o, y0 - o, sz - hgt), (x0 + sx + o, y0 + sy + o, sz),
                   bcoll, pal[c.get("mat", "stone")])
        box_minmax(f"{name}_frieze", (x0 - o * 0.4, y0 - o * 0.4, sz - hgt - 0.5),
                   (x0 + sx + o * 0.4, y0 + sy + o * 0.4, sz - hgt), bcoll, pal[c.get("mat", "stone")])

    for i, a in enumerate(b.get("awnings", [])):
        build_awning(f"{name}_awning{i}", b, a, pal, bcoll)

    if b.get("sign"):
        s = b["sign"]
        m, _ = face_frame(b, s["face"])
        box(f"{name}_sign", (s["w"], 0.15, s["h"]), bcoll, pal[s.get("mat", "sign")], m,
            center=(s["u"], -0.1, s["z"]))
        if s.get("text"):
            text_label(f"{name}_signtext", s["text"], s.get("text_size", s["h"] * 0.6),
                       m @ Matrix.Translation((s["u"], -0.18, s["z"]))
                       @ Matrix.Rotation(math.radians(90), 4, "X"),
                       pal[s.get("text_mat", "sign_text")], bcoll)

    for i, p in enumerate(b.get("pilasters", [])):
        # stone columns either side of an entrance
        m, _ = face_frame(b, p["face"])
        box(f"{name}_pilaster{i}", (p.get("w", 0.45), 0.35, p["h"]), bcoll, sill_mat, m,
            center=(p["u"], -0.12, p["h"] / 2))
        box(f"{name}_pilcap{i}", (p.get("w", 0.45) + 0.2, 0.5, 0.18), bcoll, sill_mat, m,
            center=(p["u"], -0.17, p["h"] + 0.09))

    for i, sc in enumerate(b.get("sconces", [])):
        # wall lanterns with their own warm light
        m, _ = face_frame(b, sc["face"])
        box(f"{name}_sconce_arm{i}", (0.06, 0.4, 0.06), bcoll, pal["iron"], m,
            center=(sc["u"], -0.2, sc["z"] - 0.2), shadow=False)
        box(f"{name}_sconce{i}", (0.24, 0.24, 0.34), bcoll, pal["lantern"], m,
            center=(sc["u"], -0.4, sc["z"]), shadow=False)
        ld = bpy.data.lights.new(f"{name}_sconce{i}", "POINT")
        ld.energy = sc.get("power", 80.0)
        ld.shadow_soft_size = 0.08
        ld.color = lamp_rgb_from_kelvin(sc.get("kelvin", 2600))
        lo = bpy.data.objects.new(f"{name}_sconce{i}", ld)
        lo.matrix_world = m @ Matrix.Translation((sc["u"], -0.4, sc["z"]))
        bcoll.objects.link(lo)
    return bcoll


def text_label(name, body, size, matrix, mat, coll):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.015
    cu.materials.append(mat)
    obj = bpy.data.objects.new(name, cu)
    obj.matrix_world = matrix
    obj["walkable"] = False
    coll.objects.link(obj)
    return obj


def _cut(target, cut_coll):
    """Boolean-subtract every object of cut_coll from target, bake, clean up."""
    if not cut_coll.objects:
        bpy.data.collections.remove(cut_coll)
        return
    mod = target.modifiers.new("cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.operand_type = "COLLECTION"
    mod.collection = cut_coll
    solvers = enum_keys(mod, "solver")
    mod.solver = "MANIFOLD" if "MANIFOLD" in solvers else "EXACT"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.remove(mod)
    target.data = baked
    bpy.data.meshes.remove(old)
    for o in list(cut_coll.objects):
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.collections.remove(cut_coll)


def build_awning(name, b, a, pal, coll):
    """Striped sloping awning over an opening on a face."""
    m, _ = face_frame(b, a["face"])
    width, proj, z_top = a["w"], a.get("proj", 1.8), a["z"]
    slope = math.radians(a.get("slope", 22))
    stripes = a.get("stripes", 8)
    sw = width / stripes
    L = proj / math.cos(slope)
    cols = [pal[k] for k in a.get("mats", ("awning_a", "awning_b"))]
    for i in range(stripes):
        u = a["u"] - width / 2 + sw * (i + 0.5)
        mat = cols[i % len(cols)]
        rot = Matrix.Rotation(slope, 4, "X")
        loc = Matrix.Translation((u, -proj / 2, z_top - proj * math.tan(slope) / 2))
        box(f"{name}_s{i}", (sw, L, 0.05), coll, mat, m @ loc @ rot)
        # valance flap at the front edge
        box(f"{name}_v{i}", (sw, 0.04, 0.35), coll, mat, m,
            center=(u, -proj, z_top - proj * math.tan(slope) - 0.17))
    # iron side rods
    for side in (-1, 1):
        u = a["u"] + side * width / 2
        box(f"{name}_rod{side}", (0.04, proj, 0.04), coll, pal["iron"], m,
            center=(u, -proj / 2, z_top - proj * math.tan(slope) - 0.02))


# --------------------------------------------------------------------------
# ground
# --------------------------------------------------------------------------


def build_ground(g, pal, coll):
    """Street plane + raised sidewalk slabs with curb strips."""
    gc = get_collection("Ground", coll)
    (gx0, gy0), (gx1, gy1) = g["street_extent"]
    box_minmax("street", (gx0, gy0, -0.1), (gx1, gy1, 0.0), gc, pal["cobble"], walkable=True)
    h = g.get("curb_h", 0.18)
    cw = g.get("curb_w", 0.3)
    for i, s in enumerate(g["sidewalks"]):
        (x0, y0), (x1, y1) = s["rect"]
        box_minmax(f"sidewalk_{i}", (x0, y0, 0), (x1, y1, h), gc, pal["sidewalk"], walkable=True)
        for edge in s.get("curbs", []):
            lo, hi = {
                "-Y": ((x0, y0, 0), (x1, y0 + cw, h + 0.005)),
                "+Y": ((x0, y1 - cw, 0), (x1, y1, h + 0.005)),
                "-X": ((x0, y0, 0), (x0 + cw, y1, h + 0.005)),
                "+X": ((x1 - cw, y0, 0), (x1, y1, h + 0.005)),
            }[edge]
            box_minmax(f"curb_{i}{edge}", lo, hi, gc, pal["curb"], walkable=True)
    for i, (lo, hi) in enumerate(g.get("blocks", [])):
        # unwalkable lots / yards behind the buildings
        box_minmax(f"lot_{i}", (*lo, 0), (*hi, g.get("lot_h", 0.2)), gc, pal["lot"])


# --------------------------------------------------------------------------
# street furniture & props
# --------------------------------------------------------------------------


def lamp_rgb_from_kelvin(k):
    """Rough blackbody -> linear RGB (good enough for 1900-3500 K)."""
    t = k / 100.0
    r = 255.0
    g = 99.47 * math.log(t) - 161.12
    b = 0.0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04
    srgb = [max(0.0, min(255.0, c)) / 255.0 for c in (r, g, b)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def build_gas_lamp(name, pos, lamp, pal, coll):
    x, y = pos
    base_z = lamp.get("base_z", 0.18)
    h = lamp.get("height", 3.6)
    lc = get_collection("Lamps", coll)
    m = Matrix.Translation((x, y, base_z))
    cylinder(f"{name}_base", 0.16, 0.5, lc, pal["iron"], m, radius_top=0.1)
    cylinder(f"{name}_post", 0.06, h, lc, pal["iron"], m, segments=12)
    box(f"{name}_arm", (0.7, 0.05, 0.05), lc, pal["iron"], m, center=(0, 0, h - 0.6), shadow=False)
    # lantern: glowing box with an iron cap
    box(f"{name}_glass", (0.32, 0.32, 0.45), lc, pal["lantern"], m, center=(0, 0, h + 0.22),
        shadow=False)
    cylinder(f"{name}_cap", 0.28, 0.22, lc, pal["iron"],
             m @ Matrix.Translation((0, 0, h + 0.45)), segments=4, radius_top=0.04)
    box(f"{name}_foot", (0.36, 0.36, 0.06), lc, pal["iron"], m, center=(0, 0, h - 0.01),
        shadow=False)

    ld = bpy.data.lights.new(name + "_light", "POINT")
    ld.energy = lamp.get("power", 180.0)
    ld.shadow_soft_size = 0.12
    k = lamp.get("kelvin", 2700)
    if not (safe_set(ld, "use_temperature", True) and safe_set(ld, "temperature", k)):
        ld.color = lamp_rgb_from_kelvin(k)
    lo = bpy.data.objects.new(name + "_light", ld)
    lo.location = (x, y, base_z + h + 0.2)
    lc.objects.link(lo)


def build_touring_car(name, pos, heading_deg, pal, coll):
    """1912-ish open touring car, ~4.4 m long.  Local +X = front."""
    cc = get_collection(name, coll)
    m = Matrix.Translation((*pos, 0)) @ Matrix.Rotation(math.radians(heading_deg), 4, "Z")
    body, trim, seat, iron = pal["car_body"], pal["car_trim"], pal["car_seat"], pal["iron"]
    wr = 0.45
    # chassis + body tub
    box(f"{name}_frame", (4.0, 1.5, 0.18), cc, iron, m, center=(0, 0, wr + 0.05))
    box(f"{name}_tub", (2.6, 1.55, 0.75), cc, body, m, center=(-0.55, 0, wr + 0.5))
    box(f"{name}_hood", (1.25, 1.0, 0.6), cc, body, m, center=(1.35, 0, wr + 0.45))
    box(f"{name}_radiator", (0.12, 1.0, 0.8), cc, trim, m, center=(2.02, 0, wr + 0.5))
    box(f"{name}_cowl", (0.25, 1.4, 0.75), cc, body, m, center=(0.7, 0, wr + 0.5))
    # windshield (thin glass + frame) and steering column
    box(f"{name}_windshield", (0.04, 1.3, 0.6), cc, pal["car_glass"], m, center=(0.62, 0, wr + 1.2))
    box(f"{name}_wheel", (0.05, 0.4, 0.4), cc, iron, m, center=(0.25, 0.35, wr + 1.05))
    # seats (front bench + tonneau rear bench)
    box(f"{name}_seat_f", (0.55, 1.35, 0.3), cc, seat, m, center=(-0.05, 0, wr + 0.85))
    box(f"{name}_back_f", (0.15, 1.35, 0.5), cc, seat, m, center=(-0.35, 0, wr + 1.1))
    box(f"{name}_seat_r", (0.6, 1.45, 0.35), cc, seat, m, center=(-1.2, 0, wr + 0.9))
    box(f"{name}_back_r", (0.18, 1.45, 0.6), cc, seat, m, center=(-1.75, 0, wr + 1.2))
    # running boards + fenders
    for side in (-1, 1):
        box(f"{name}_board{side}", (2.2, 0.32, 0.05), cc, iron, m, center=(0.1, side * 0.95, wr - 0.05))
        for fx in (1.45, -1.45):
            box(f"{name}_fender{side}{fx}", (1.0, 0.32, 0.06), cc, body, m,
                center=(fx, side * 0.92, 2 * wr + 0.05))
    # wheels (cylinders along local Y)
    rot = Matrix.Rotation(math.radians(90), 4, "X")
    for fx in (1.45, -1.45):
        for side in (-1, 1):
            wm = m @ Matrix.Translation((fx, side * 0.92 + side * 0.07, wr)) @ rot
            cylinder(f"{name}_tyre{fx}{side}", wr, 0.14, cc, pal["tyre"],
                     wm @ Matrix.Translation((0, 0, -0.07)), segments=20)
            cylinder(f"{name}_hub{fx}{side}", 0.16, 0.16, cc, trim,
                     wm @ Matrix.Translation((0, 0, -0.08)), segments=12)
    # brass headlamps
    for side in (-1, 1):
        cylinder(f"{name}_headlamp{side}", 0.11, 0.2, cc, trim,
                 m @ Matrix.Translation((2.1, side * 0.55, wr + 0.75)) @ Matrix.Rotation(math.radians(90), 4, "Y"),
                 segments=12)
    # spare tyre at the back
    cylinder(f"{name}_spare", 0.42, 0.14, cc, pal["tyre"],
             m @ Matrix.Translation((-1.95, 0, wr + 0.75)) @ Matrix.Rotation(math.radians(90), 4, "Y"),
             segments=20)
    return cc


def blob(name, radius, scale, coll, mat=None, matrix=None, subdiv=2, rng=None, lumpy=0.15):
    """Lumpy ellipsoid: sacks, bushes, heaps."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    sx, sy, sz = scale
    for v in bm.verts:
        k = 1.0 + (rng.uniform(-lumpy, lumpy) if rng else 0.0)
        v.co = Vector((v.co.x * sx * k, v.co.y * sy * k, v.co.z * sz * k + radius * sz))
    return mesh_object(name, bm, coll, mat, matrix)


def _wheel(name, r, w, coll, mat, m):
    cylinder(name, r, w, coll, mat,
             m @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((0, 0, -w / 2)),
             segments=16)


# Each prop builder: (name, p, pal, coll, m, rng).  m = placement matrix,
# local +Z up, base at z = 0, local +X = the prop's "front/long" direction.

def _crate(n, p, pal, c, m, rng):
    s = p.get("size", 0.7)
    box(n, (s, s, s), c, pal["wood"], m, center=(0, 0, s / 2))
    for k in (-1, 1):
        box(f"{n}_band{k}", (s + 0.02, 0.06, s + 0.02), c, pal["wood_dark"], m,
            center=(0, k * s * 0.38, s / 2))


def _barrel(n, p, pal, c, m, rng):
    r, h = p.get("r", 0.32), p.get("h", 0.9)
    cylinder(n, r * 0.9, h, c, pal["wood"], m, segments=14)
    cylinder(f"{n}_belly", r, h * 0.6, c, pal["wood"], m @ Matrix.Translation((0, 0, h * 0.2)),
             segments=14)
    for hz in (0.12, h - 0.17):
        cylinder(f"{n}_hoop{hz:.2f}", r * 0.92 + 0.012, 0.05, c, pal["iron"],
                 m @ Matrix.Translation((0, 0, hz)), segments=14)


def _sack(n, p, pal, c, m, rng):
    blob(n, 0.3, (1.0, 0.75, 0.55), c, pal["burlap"], m, rng=rng)


def _bench(n, p, pal, c, m, rng):
    L = p.get("len", 1.8)
    box(f"{n}_seat", (L, 0.42, 0.06), c, pal["wood"], m, center=(0, 0, 0.45))
    box(f"{n}_back", (L, 0.05, 0.4), c, pal["wood"], m, center=(0, 0.22, 0.75))
    for k in (-1, 1):
        box(f"{n}_leg{k}", (0.06, 0.45, 0.45), c, pal["iron"], m, center=(k * (L / 2 - 0.15), 0, 0.22))
        box(f"{n}_arm{k}", (0.06, 0.45, 0.06), c, pal["iron"], m, center=(k * (L / 2 - 0.05), 0, 0.68))


def _trash_can(n, p, pal, c, m, rng):
    cylinder(n, 0.26, 0.8, c, pal["iron_light"], m, segments=14)
    cylinder(f"{n}_lid", 0.28, 0.05, c, pal["iron"], m @ Matrix.Translation((0, 0, 0.8)), segments=14)
    cylinder(f"{n}_knob", 0.05, 0.06, c, pal["iron"], m @ Matrix.Translation((0, 0, 0.85)), segments=8)


def _newsstand(n, p, pal, c, m, rng):
    box(f"{n}_body", (1.4, 0.7, 1.0), c, pal["wood_paint"], m, center=(0, 0, 0.5))
    box(f"{n}_rack", (1.3, 0.5, 0.06), c, pal["wood"], m @ Matrix.Translation((0, -0.35, 1.05))
        @ Matrix.Rotation(math.radians(-25), 4, "X"))
    for k in range(5):  # stacked papers
        box(f"{n}_paper{k}", (0.22, 0.3, 0.05), c, pal["paper"],
            m @ Matrix.Translation((-0.5 + k * 0.25, -0.38, 1.1))
            @ Matrix.Rotation(math.radians(-25), 4, "X"))
    box(f"{n}_roof", (1.6, 0.9, 0.06), c, pal["awning_a"], m, center=(0, 0, 1.9))
    for k in (-1, 1):
        box(f"{n}_post{k}", (0.05, 0.05, 0.9), c, pal["iron"], m, center=(k * 0.75, -0.4, 1.45))


def _column(n, p, pal, c, m, rng):
    """Round advertising column with posters."""
    cylinder(f"{n}_base", 0.55, 0.3, c, pal["stone"], m, segments=20)
    cylinder(n, 0.48, 2.4, c, pal["poster"], m @ Matrix.Translation((0, 0, 0.3)), segments=20)
    cylinder(f"{n}_band", 0.5, 0.12, c, pal["iron"], m @ Matrix.Translation((0, 0, 1.5)), segments=20)
    cylinder(f"{n}_cap", 0.62, 0.35, c, pal["iron"], m @ Matrix.Translation((0, 0, 2.7)),
             segments=20, radius_top=0.12)


def _handcart(n, p, pal, c, m, rng):
    box(f"{n}_bed", (1.6, 0.9, 0.08), c, pal["wood"], m, center=(0, 0, 0.6))
    for k in (-1, 1):
        box(f"{n}_side{k}", (1.6, 0.05, 0.3), c, pal["wood"], m, center=(0, k * 0.45, 0.78))
        _wheel(f"{n}_wheel{k}", 0.48, 0.07, c, pal["wood_dark"], m @ Matrix.Translation((0.2, k * 0.53, 0.48)))
        box(f"{n}_handle{k}", (1.0, 0.05, 0.05), c, pal["wood_dark"], m @ Matrix.Translation((-1.2, k * 0.35, 0.45))
            @ Matrix.Rotation(math.radians(-15), 4, "Y"))
    box(f"{n}_prop", (0.05, 0.05, 0.4), c, pal["wood_dark"], m, center=(-0.75, 0, 0.3))
    blob(f"{n}_load", 0.3, (1.0, 0.75, 0.55), c, pal["burlap"], m @ Matrix.Translation((0.2, 0.1, 0.64)), rng=rng)
    blob(f"{n}_load2", 0.28, (1.0, 0.75, 0.55), c, pal["burlap"], m @ Matrix.Translation((-0.35, -0.15, 0.64)), rng=rng)


def _trunk(n, p, pal, c, m, rng):
    w, d, h = p.get("dims", (0.9, 0.5, 0.5))
    box(n, (w, d, h), c, pal[p.get("mat", "leather")], m, center=(0, 0, h / 2))
    box(f"{n}_lid", (w + 0.03, d + 0.03, 0.08), c, pal["leather_dark"], m, center=(0, 0, h - 0.04))
    for k in (-1, 1):
        box(f"{n}_strap{k}", (0.06, d + 0.04, h + 0.02), c, pal["leather_dark"], m,
            center=(k * w * 0.3, 0, h / 2))


def _planter(n, p, pal, c, m, rng):
    box(n, (0.7, 0.7, 0.55), c, pal["stone"], m, center=(0, 0, 0.275))
    blob(f"{n}_bush", 0.42, (1.0, 1.0, 1.1), c, pal["bush"], m @ Matrix.Translation((0, 0, 0.45)),
         rng=rng, lumpy=0.25)


def _sandwich_board(n, p, pal, c, m, rng):
    for k in (-1, 1):
        box(f"{n}_{k}", (0.6, 0.04, 1.0), c, pal["board"],
            m @ Matrix.Translation((0, k * 0.15, 0.48)) @ Matrix.Rotation(math.radians(k * 10), 4, "X"))


def _paper(n, p, pal, c, m, rng):
    box(n, (0.3, 0.22, 0.005), c, pal["paper"], m, center=(0, 0, 0.003))


def _puddle(n, p, pal, c, m, rng):
    s = p.get("size", 1.6)
    blob(n, s / 2, (1.0, rng.uniform(0.5, 0.8), 0.004), c, pal["water"], m, subdiv=2, rng=rng, lumpy=0.2)


def _manhole(n, p, pal, c, m, rng):
    cylinder(n, 0.38, 0.012, c, pal["iron"], m, segments=20)


def _trough(n, p, pal, c, m, rng):
    box(n, (2.0, 0.6, 0.6), c, pal["wood_dark"], m, center=(0, 0, 0.3))
    box(f"{n}_water", (1.85, 0.48, 0.02), c, pal["water"], m, center=(0, 0, 0.55))


def _pole(n, p, pal, c, m, rng):
    h = p.get("h", 9.0)
    cylinder(n, 0.13, h, c, pal["wood_dark"], m, segments=10, radius_top=0.1)
    for k, zz in enumerate((h - 0.6, h - 1.4)):
        box(f"{n}_bar{k}", (0.12, 2.2, 0.12), c, pal["wood_dark"], m, center=(0, 0, zz))


def _hydrant(n, p, pal, c, m, rng):
    cylinder(n, 0.13, 0.7, c, pal["hydrant"], m, segments=10)
    cylinder(f"{n}_cap", 0.15, 0.12, c, pal["hydrant"], m @ Matrix.Translation((0, 0, 0.7)),
             segments=10, radius_top=0.05)
    box(f"{n}_nozzles", (0.42, 0.1, 0.1), c, pal["hydrant"], m, center=(0, 0, 0.5))


def _hitching_post(n, p, pal, c, m, rng):
    cylinder(n, 0.06, 1.0, c, pal["iron"], m, segments=8)
    cylinder(f"{n}_ring", 0.09, 0.08, c, pal["iron"], m @ Matrix.Translation((0, 0, 1.0)), segments=8)


def _spectacle_case(n, p, pal, c, m, rng):
    """Small steel spectacle case lying flat, slightly open."""
    box(n, (0.17, 0.065, 0.035), c, pal["steel"], m, center=(0, 0, 0.018))
    box(f"{n}_lid", (0.17, 0.065, 0.012), c, pal["steel"],
        m @ Matrix.Translation((0, 0.03, 0.04)) @ Matrix.Rotation(math.radians(25), 4, "X"))


PROPS = {
    "spectacle_case": _spectacle_case,
    "crate": _crate, "barrel": _barrel, "sack": _sack, "bench": _bench,
    "trash_can": _trash_can, "newsstand": _newsstand, "column": _column,
    "handcart": _handcart, "trunk": _trunk, "planter": _planter,
    "sandwich_board": _sandwich_board, "paper": _paper, "puddle": _puddle,
    "manhole": _manhole, "trough": _trough, "pole": _pole, "hydrant": _hydrant,
    "hitching_post": _hitching_post,
}


# flat things a character can step on: white in the walkmask
WALKABLE_PROPS = {"paper", "puddle", "manhole"}


def scatter(specs, rng):
    """Expand {"kind", "rect": ((x0,y0),(x1,y1)), "count", "z"} into props."""
    out = []
    for s in specs:
        (x0, y0), (x1, y1) = s["rect"]
        for _ in range(s["count"]):
            out.append({"kind": s["kind"], "pos": (rng.uniform(x0, x1), rng.uniform(y0, y1)),
                        "z": s.get("z", 0.18), "rot": rng.uniform(0, 360)})
    return out


def build_props(props, pal, coll, rng):
    pc = get_collection("Props", coll)
    for i, p in enumerate(props):
        x, y = p["pos"]
        z = p.get("z", 0.18)
        rot = Matrix.Rotation(math.radians(p.get("rot", rng.uniform(-20, 20))), 4, "Z")
        m = Matrix.Translation((x, y, z)) @ rot
        before = set(pc.objects.keys())
        PROPS[p["kind"]](f"{p['kind']}_{i}", p, pal, pc, m, rng)
        if p.get("walkable", p["kind"] in WALKABLE_PROPS):
            for name in set(pc.objects.keys()) - before:
                pc.objects[name]["walkable"] = True


# --------------------------------------------------------------------------
# lights, world, camera, render settings
# --------------------------------------------------------------------------


def build_lighting(cfg):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Night")
    safe_set(world, "use_nodes", True)
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*cfg["world_rgb"], 1)
    bg.inputs["Strength"].default_value = cfg.get("world_strength", 1.0)
    scene.world = world

    sun = bpy.data.lights.new("Moon", "SUN")
    sun.energy = cfg["moon_strength"]
    sun.color = cfg["moon_rgb"]
    sun.angle = math.radians(cfg.get("moon_angle", 2.0))
    so = bpy.data.objects.new("Moon", sun)
    so.rotation_euler = [math.radians(a) for a in cfg["moon_rot"]]
    scene.collection.objects.link(so)
    return world


def build_fog(f, pal, coll):
    (x0, y0), (x1, y1) = f["extent"]
    o = box_minmax("fog", (x0, y0, 0.0), (x1, y1, f["height"]), coll, pal["fog"])
    o["is_fog"] = True
    return o


def setup_camera(c):
    scene = bpy.context.scene
    cam = bpy.data.cameras.new("IsoCam")
    cam.type = "ORTHO"
    cam.ortho_scale = c["ortho_scale"]
    cam.clip_start = 0.1
    cam.clip_end = c.get("distance", 80) * 3
    obj = bpy.data.objects.new("IsoCam", cam)
    rx, rz = math.radians(c.get("rot_x", 60)), math.radians(c.get("rot_z", 45))
    obj.rotation_euler = (rx, 0.0, rz)
    back = obj.rotation_euler.to_matrix() @ Vector((0, 0, 1))
    obj.location = Vector(c["target"]) + back * c.get("distance", 80)
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = c.get("resolution", (1920, 1080))
    scene.render.resolution_percentage = 100
    return obj


def pick_engine():
    engines = enum_keys(bpy.context.scene.render, "engine")
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        if e in engines:
            return e
    return "CYCLES"


def setup_render(samples=64):
    scene = bpy.context.scene
    eng = pick_engine()
    scene.render.engine = eng
    if eng == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    else:
        ee = scene.eevee
        safe_set(ee, "taa_render_samples", samples)
        safe_set(ee, "use_shadows", True)
        safe_set(ee, "use_volumetric_shadows", True)
        safe_set(ee, "volumetric_tile_size", "4")
        safe_set(ee, "volumetric_samples", 96)
        safe_set(ee, "volumetric_start", 1.0)
        safe_set(ee, "volumetric_end", 400.0)
        safe_set(ee, "volumetric_light_clamp", 0.0)
        safe_set(ee, "use_gtao", True)
        safe_set(ee, "use_raytracing", True)  # glossy puddles / wet cobbles
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    return eng


def _view_transform(name):
    vs = bpy.context.scene.view_settings
    # dynamic enum: bl_rna does not list its items, so just try
    if not safe_set(vs, "view_transform", name):
        vs.view_transform = "Standard"
    safe_set(vs, "look", "None")
    vs.exposure = 0.0
    vs.gamma = 1.0


# --------------------------------------------------------------------------
# passes
# --------------------------------------------------------------------------


def camera_depth_range(cam_obj, margin=0.5):
    """Near/far camera Z depth of the scene inside the frame.
    near: closest bounding-box corner of any mesh.  far: deepest point where
    a frame corner ray meets the ground plane (z = 0)."""
    cam = cam_obj.data
    sc = bpy.context.scene.render
    aspect = sc.resolution_y / sc.resolution_x
    half_w = cam.ortho_scale / 2
    half_h = half_w * aspect
    mw = cam_obj.matrix_world
    inv = mw.inverted()
    fwd = (mw.to_3x3() @ Vector((0, 0, -1))).normalized()
    # ground depth at the four frame corners
    ground = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = mw @ Vector((sx * half_w, sy * half_h, 0))
            if fwd.z < 0:
                ground.append(-p.z / fwd.z)
    far, near = max(ground), min(ground)
    # anything taller than the ground that sits inside the frame
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("is_fog") or o.get("walkable"):
            continue
        for c in o.bound_box:
            lc = inv @ (o.matrix_world @ Vector(c))
            if abs(lc.x) <= half_w and abs(lc.y) <= half_h:
                near = min(near, -lc.z)
    return max(near - margin, 0.01), far + margin


def render_to(path):
    scene = bpy.context.scene
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[render] {os.path.basename(path)}  {dt:.1f}s")
    return dt


def render_beauty(out_dir, samples):
    scene = bpy.context.scene
    setup_render(samples)
    _view_transform(scene.get("beauty_view", "AgX"))
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    return render_to(os.path.join(out_dir, "beauty.png"))


def _data_pass_setup():
    scene = bpy.context.scene
    setup_render(1)  # one sample: hard, un-antialiased edges for data passes
    safe_set(scene.render, "filter_size", 0.0)
    _view_transform("Raw")
    black = bpy.data.worlds.new("PASS_black")
    safe_set(black, "use_nodes", True)
    black.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    black.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    scene.world = black
    scene.render.use_compositing = False  # no painted-look filters on data
    for o in bpy.data.objects:
        if o.get("is_fog") or o.type == "GREASEPENCIL":  # no fog, no ink lines
            o.hide_render = True


def render_depth(out_dir, cam_obj, near=None, far=None):
    scene = bpy.context.scene
    _data_pass_setup()
    n, f = camera_depth_range(cam_obj)
    near = n if near is None else near
    far = f if far is None else far
    print(f"[depth] near={near:.2f} far={far:.2f} (camera Z depth, metres)")
    vl = bpy.context.view_layer
    vl.material_override = depth_mat(near, far)
    scene.render.image_settings.color_mode = "BW"
    scene.render.image_settings.color_depth = "16"
    dt = render_to(os.path.join(out_dir, "depth.png"))
    vl.material_override = None
    return dt, near, far


def render_walkmask(out_dir, ground_touch=0.7):
    """White = floor a character can stand on, black = not.

    The mask is about the FLOOR, not about what the camera sees: things
    standing on the floor are squashed flat onto it (their footprint), and
    everything that doesn't touch the ground (awnings, signs, lamp heads,
    upper storeys' trim) is hidden.  So the sidewalk behind the car or a lamp
    still counts as walkable; the depth map handles hiding the character."""
    scene = bpy.context.scene
    _data_pass_setup()
    white = emission_mat("PASS_white", (1, 1, 1), 1.0)
    black = emission_mat("PASS_black", (0, 0, 0), 0.0)
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE", "FONT") or o.get("is_fog"):
            continue
        if not o.get("walkable"):
            if o.type != "MESH":
                o.hide_render = True
                continue
            zmin = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
            if zmin > ground_touch:
                o.hide_render = True
                continue
            # squash onto its own base, a hair above the floor it stands on
            h = max(zmin, 0.0) + 0.012
            o.matrix_world = (Matrix.Translation((0, 0, h)) @ Matrix.Diagonal((1, 1, 0.001, 1))
                              @ Matrix.Translation((0, 0, -h))) @ o.matrix_world
        mat = white if o.get("walkable") else black
        if not o.data.materials:
            o.data.materials.append(mat)
        for i in range(len(o.data.materials)):
            o.data.materials[i] = mat
    scene.render.image_settings.color_mode = "BW"
    scene.render.image_settings.color_depth = "8"
    return render_to(os.path.join(out_dir, "walkmask.png"))


# --------------------------------------------------------------------------
# one call to build a whole location from its data
# --------------------------------------------------------------------------


def build_location(loc):
    reset_scene()
    rng = random.Random(loc.get("seed", 1912))
    pal = Palette(loc["palette"])
    root = get_collection(loc["name"])
    build_ground(loc["ground"], pal, root)
    for b in loc["buildings"]:
        build_building(b, pal, get_collection("Buildings", root), rng)
    for i, pos in enumerate(loc.get("lamps", [])):
        build_gas_lamp(f"lamp{i}", pos, loc.get("lamp", {}), pal, root)
    for i, car in enumerate(loc.get("cars", [])):
        build_touring_car(f"car{i}", car["pos"], car.get("heading", 0), pal, root)
    build_props(loc.get("props", []) + scatter(loc.get("scatter", []), rng), pal, root, rng)
    build_lighting(loc["lighting"])
    if loc.get("fog"):
        build_fog(loc["fog"], pal, root)
    cam = setup_camera(loc["camera"])
    bpy.context.scene["beauty_view"] = loc.get("beauty_view", "AgX")
    return cam


def render_passes(loc, cam, out_dir, passes=("beauty", "depth", "walkmask"), samples=64):
    times = {}
    # walkmask replaces materials, so it always runs last
    order = [p for p in ("beauty", "depth", "walkmask") if p in passes]
    for p in order:
        if p == "beauty":
            times[p] = render_beauty(out_dir, samples)
        elif p == "depth":
            times[p], *_ = render_depth(out_dir, cam, loc.get("depth_near"), loc.get("depth_far"))
        elif p == "walkmask":
            times[p] = render_walkmask(out_dir)
    return times
