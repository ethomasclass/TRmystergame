"""Individually modelled assets for the Disco Elysium look-dev set, with
painted-stroke materials (no image textures, no ink).

Materials: soft dabs of three muted tones, streaked along the form like a
loaded brush, darker in crevices (AO), cooler and lighter on up-facing edges.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import blockout_kit as kit
from painted_materials import G

# round 2 ("Disco"): bigger, simpler colour shapes; set by assettest --round 2
SIMPLE = {"small": 0.3, "scale_mul": 1.0, "joints": 1.0}

# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------


def _noise(g, vec, scale, detail=2.0, rough=0.5, distort=0.0):
    n = g.node("ShaderNodeTexNoise")
    g.link(vec, g.i(n, "Vector"))
    g.i(n, "Scale").default_value = scale
    g.i(n, "Detail").default_value = detail
    g.i(n, "Roughness").default_value = rough
    g.i(n, "Distortion").default_value = distort
    return g.o(n, "Factor")


def _vmul(g, vec, s):
    n = g.node("ShaderNodeVectorMath", operation="MULTIPLY")
    g.link(vec, n.inputs[0])
    n.inputs[1].default_value = s
    return n.outputs[0]


def painted(name, dark, mid, light, stretch=(1, 4, 4), scale=1.6, rough=0.8, pattern=None,
            top=0.25, grime=0.55, spec=0.25, emit=None):
    """pattern(g, objvec, worldvec) -> (factor socket, rgb) laid over the dabs."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    tc = g.node("ShaderNodeTexCoord")
    obj = g.o(tc, "Object")
    geo = g.node("ShaderNodeNewGeometry")
    vec = _vmul(g, obj, tuple(s * scale * SIMPLE["scale_mul"] for s in stretch))
    big = _noise(g, vec, 1.0, 2.0, 0.45, 0.6)
    small = _noise(g, _vmul(g, vec, (3.5, 3.5, 3.5)), 1.0, 1.0, 0.5, 0.3)
    v = g.math("ADD", g.math("MULTIPLY", big, 1.0 - SIMPLE["small"]), g.math("MULTIPLY", small, SIMPLE["small"]))
    v = g.maprange(v, 0.32, 0.68, 0.0, 1.0)
    col = g.ramp(v, [(0.12, dark), (0.5, mid), (0.88, light)])
    if pattern:
        fac, rgb = pattern(g, obj, g.o(geo, "Position"))
        col = g.mix(g.math("MULTIPLY", fac, SIMPLE["joints"]), col, rgb)
    # crevices: umber grime
    ao = g.node("ShaderNodeAmbientOcclusion")
    g.i(ao, "Distance").default_value = 0.45
    aof = g.maprange(g.o(ao, "AO"), 0.2, 1.0, grime, 1.0)
    col = g.mix(1.0, col, g.gray(aof), "MULTIPLY")
    # up-facing surfaces catch the cool sky: lighter, bluer (painted edge light)
    nz = g.node("ShaderNodeSeparateXYZ")
    g.link(g.o(geo, "Normal"), g.i(nz, "Vector"))
    upf = g.maprange(g.o(nz, "Z"), 0.4, 1.0, 0.0, top)
    col = g.mix(upf, col, g.mix(1.0, col, (1.25, 1.35, 1.6), "MULTIPLY"))
    p = g.finish(col, rough)
    try:
        g.i(p, "Specular IOR Level").default_value = spec
    except Exception:
        pass
    if emit:
        g.i(p, "Emission Color").default_value = (*emit[0], 1)
        g.i(p, "Emission Strength").default_value = emit[1]
    mat.diffuse_color = (*mid, 1)
    return mat


def _bricks(mortar):
    def pat(g, obj, pos):
        sep = g.node("ShaderNodeSeparateXYZ")
        g.link(pos, g.i(sep, "Vector"))
        com = g.node("ShaderNodeCombineXYZ")
        g.link(g.math("ADD", g.o(sep, "X"), g.o(sep, "Y")), g.i(com, "X"))
        g.link(g.o(sep, "Z"), g.i(com, "Y"))
        b = g.node("ShaderNodeTexBrick")
        g.link(g.o(com, "Vector"), g.i(b, "Vector"))
        g.i(b, "Scale").default_value = 1.0
        g.i(b, "Mortar Size").default_value = 0.012
        g.i(b, "Mortar Smooth").default_value = 0.6
        g.i(b, "Brick Width").default_value = 0.25
        g.i(b, "Row Height").default_value = 0.085
        # only hint the bricks: mortar shows in patches, like a painter's suggestion
        patch = g.maprange(_noise(g, _vmul(g, g.o(com, "Vector"), (0.5, 0.9, 1)), 1.0, 2.0), 0.48, 0.62, 0.0, 0.55)
        return g.math("MULTIPLY", g.o(b, "Factor"), patch), mortar
    return pat


def _flags(joint):
    def pat(g, obj, pos):
        b = g.node("ShaderNodeTexBrick", offset=0.5)
        g.link(pos, g.i(b, "Vector"))
        g.i(b, "Scale").default_value = 1.0
        g.i(b, "Mortar Size").default_value = 0.02
        g.i(b, "Mortar Smooth").default_value = 0.5
        g.i(b, "Brick Width").default_value = 0.9
        g.i(b, "Row Height").default_value = 0.9
        return g.math("MULTIPLY", g.o(b, "Factor"), 0.7), joint
    return pat


def _cobbles(grout):
    def pat(g, obj, pos):
        v = _vmul(g, pos, (1.0, 1.5, 1.0))
        e = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
        g.link(v, g.i(e, "Vector"))
        g.i(e, "Scale").default_value = 3.4
        f = g.maprange(g.o(e, "Distance"), 0.0, 0.08, 0.8, 0.0)
        return f, grout
    return pat


def materials():
    M = {}
    M["brick"] = painted("A_brick", (0.075, 0.04, 0.03), (0.15, 0.08, 0.055), (0.25, 0.15, 0.10),
                         pattern=_bricks((0.13, 0.11, 0.09)), top=0.2)
    M["stone"] = painted("A_stone", (0.15, 0.135, 0.11), (0.26, 0.235, 0.19), (0.38, 0.35, 0.29),
                         stretch=(1, 3, 3), top=0.35)
    M["iron"] = painted("A_iron", (0.008, 0.011, 0.012), (0.025, 0.033, 0.035), (0.06, 0.075, 0.075),
                        stretch=(4, 4, 1), scale=3.0, rough=0.5, spec=0.5, top=0.4)
    M["wood"] = painted("A_wood", (0.09, 0.05, 0.025), (0.19, 0.11, 0.05), (0.30, 0.19, 0.09),
                        stretch=(1, 6, 6), scale=2.0, top=0.25)
    M["wood_dark"] = painted("A_wood_dark", (0.045, 0.026, 0.014), (0.09, 0.055, 0.03), (0.15, 0.09, 0.05),
                             stretch=(1, 6, 6), scale=2.0)
    M["teal"] = painted("A_teal_paint", (0.022, 0.045, 0.045), (0.05, 0.09, 0.085), (0.09, 0.15, 0.13),
                        stretch=(4, 4, 1), scale=2.0, top=0.3)
    M["cobble"] = painted("A_cobble", (0.035, 0.035, 0.04), (0.08, 0.075, 0.07), (0.14, 0.12, 0.10),
                          stretch=(1, 2.5, 1), scale=2.2, rough=0.38, spec=0.5,
                          pattern=_cobbles((0.012, 0.012, 0.014)), top=0.0, grime=0.7)
    M["flags"] = painted("A_flags", (0.09, 0.088, 0.085), (0.16, 0.15, 0.135), (0.24, 0.22, 0.19),
                         stretch=(1, 3, 1), scale=1.4, rough=0.55, spec=0.35,
                         pattern=_flags((0.04, 0.038, 0.035)), top=0.0)
    M["roof"] = painted("A_roof", (0.02, 0.022, 0.026), (0.04, 0.042, 0.048), (0.07, 0.07, 0.075))
    M["glass_lit"] = kit.emission_mat("A_glass_lit", (1.0, 0.33, 0.07), 1.25)
    M["glass_dark"] = kit.flat_mat("A_glass_dark", (0.008, 0.01, 0.016), rough=0.12)
    M["lantern"] = kit.emission_mat("A_lantern", (1.0, 0.62, 0.3), 9.0)
    M["water"] = kit.flat_mat("A_water", (0.035, 0.04, 0.05), rough=0.08)
    return M


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------

def bevel(obj, w=0.015, seg=2):
    m = obj.modifiers.new("bevel", "BEVEL")
    m.width = w
    m.segments = seg
    m.limit_method = "ANGLE"
    return obj


def bx(name, lo, hi, coll, mat, bev=0.015):
    o = kit.box_minmax(name, lo, hi, coll, mat)
    return bevel(o, bev) if bev else o


def arch_ring(name, u, z, w, h, t, y0, y1, coll, mat, seg=12):
    """Stone surround of an arched opening: band of width t around the arch,
    extruded y0..y1 (local x = u, world x offset by matrix)."""
    bm = bmesh.new()
    hw = w / 2
    spring = z + h - hw
    inner, outer = [], []
    for i in range(seg + 1):
        a = math.pi * i / seg
        inner.append((u + hw * math.cos(a), spring + hw * math.sin(a)))
        outer.append((u + (hw + t) * math.cos(a), spring + (hw + t) * math.sin(a)))
    # straight legs down to the spring line are covered by pilaster boxes
    for i in range(seg):
        quad = [inner[i], outer[i], outer[i + 1], inner[i + 1]]
        a = [bm.verts.new((p[0], y0, p[1])) for p in quad]
        b = [bm.verts.new((p[0], y1, p[1])) for p in quad]
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.mesh_object(name, bm, coll, mat)


def lathe(name, profile, coll, mat, seg=20, at=(0, 0, 0)):
    """Spin a (r, z) profile around Z."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = kit.mesh_object(name, bm, coll, mat)
    o.location = at
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# --------------------------------------------------------------------------
# ground
# --------------------------------------------------------------------------

def ground(coll, M):
    st = bx("street", (-30, -30, -0.05), (30, 0.0, 0.0), coll, M["cobble"], bev=0)
    bx("curb", (-30, 0.0, -0.05), (30, 0.26, 0.16), coll, M["stone"], bev=0.02)
    bx("sidewalk", (-30, 0.26, -0.05), (30, 2.0, 0.15), coll, M["flags"], bev=0)
    for i, (x, y, r) in enumerate(((0.2, -1.4, 0.8), (3.6, -2.6, 1.1), (-4.5, -1.0, 0.6))):
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=18, radius=r)
        rng = random.Random(i)
        for v in bm.verts:
            a = math.atan2(v.co.y, v.co.x)
            k = 1 + 0.12 * math.sin(2 * a + i) + 0.08 * math.sin(3 * a + 2 * i)
            v.co.x *= k * 1.4
            v.co.y *= k * 0.8
        o = kit.mesh_object(f"puddle{i}", bm, coll, M["water"])
        o.location = (x, y, 0.004)


# --------------------------------------------------------------------------
# facade module: two bays, two floors
# --------------------------------------------------------------------------

def facade_module(coll, M, x0, door=False, lit=None, Y=2.0, depth_to=12.0):
    W = 5.0
    m = Matrix.Translation((x0, 0, 0))
    wall = bx(f"wall_{x0}", (x0, Y, 0.0), (x0 + W, Y + 0.5, 7.4), coll, M["brick"], bev=0)
    bx(f"mass_{x0}", (x0, Y + 0.5, 0.0), (x0 + W, depth_to, 7.9), coll, M["roof"], bev=0)
    openings = []
    if door:
        openings.append((1.25, 0.6, 1.4, 2.9, "door"))
    else:
        openings.append((1.25, 1.1, 1.3, 2.3, "win"))
    openings.append((3.75, 1.1, 1.3, 2.3, "win"))
    openings += [(1.25, 4.7, 1.15, 2.05, "win"), (3.75, 4.7, 1.15, 2.05, "win")]
    cut = kit.get_collection(f"cut_{x0}")
    for k, (u, z, w, h, kind) in enumerate(openings):
        kit.prism(f"cutter_{x0}_{k}", kit.arch_profile(u, z, w, h), Y - 0.3, Y + 0.25, cut, None, m)
    kit._cut(wall, cut)
    for k, (u, z, w, h, kind) in enumerate(openings):
        X = x0 + u
        hw = w / 2
        spring = z + h - hw
        is_lit = kind == "door" or (lit is not None and lit.random() < 0.45)
        if kind == "win":
            pane = kit.flat_profile(f"glass_{x0}_{k}", kit.arch_profile(u, z, w, h), Y + 0.2, coll,
                                    M["glass_lit"] if is_lit else M["glass_dark"], m)
            kit.safe_set(pane, "visible_shadow", False)
            bx(f"mull_{x0}_{k}", (X - 0.03, Y + 0.14, z), (X + 0.03, Y + 0.2, z + h - 0.05), coll, M["teal"], 0.006)
            bx(f"tran_{x0}_{k}", (X - hw, Y + 0.14, spring - 0.03), (X + hw, Y + 0.2, spring + 0.03), coll, M["teal"], 0.006)
            bx(f"sill_{x0}_{k}", (X - hw - 0.16, Y - 0.14, z - 0.12), (X + hw + 0.16, Y + 0.05, z), coll, M["stone"])
            if is_lit:
                ld = bpy.data.lights.new(f"room_{x0}_{k}", "POINT")
                ld.energy = 55
                ld.color = (1.0, 0.6, 0.3)
                ld.shadow_soft_size = 0.4
                lo = bpy.data.objects.new(ld.name, ld)
                lo.location = (X, Y + 0.9, z + h * 0.6)
                bpy.context.scene.collection.objects.link(lo)
        else:   # door: leaves, panels, lit fanlight, steps
            pane = kit.flat_profile(f"fan_{x0}_{k}", kit.arch_profile(u, spring - 0.02, w, hw + 0.02), Y + 0.2,
                                    coll, M["glass_lit"], m)
            kit.safe_set(pane, "visible_shadow", False)
            bx(f"door_{x0}", (X - hw, Y + 0.16, z), (X + hw, Y + 0.22, spring - 0.02), coll, M["teal"], 0.008)
            for s in (-1, 1):
                cx = X + s * hw / 2
                bx(f"panel_{x0}_{s}_a", (cx - 0.22, Y + 0.13, z + 0.25), (cx + 0.22, Y + 0.16, z + 0.95), coll, M["teal"], 0.01)
                bx(f"panel_{x0}_{s}_b", (cx - 0.22, Y + 0.13, z + 1.15), (cx + 0.22, Y + 0.16, spring - 0.2), coll, M["teal"], 0.01)
            bx(f"split_{x0}", (X - 0.02, Y + 0.12, z), (X + 0.02, Y + 0.16, spring - 0.02), coll, M["wood_dark"], 0.004)
            for s, (yy, zz) in enumerate(((Y - 0.65, 0.3), (Y - 0.4, 0.45), (Y - 0.15, 0.6))):
                bx(f"step_{x0}_{s}", (X - hw - 0.35, yy, 0.0), (X + hw + 0.35, Y + 0.05, zz), coll, M["stone"], 0.02)
            ld = bpy.data.lights.new(f"hall_{x0}", "POINT")
            ld.energy = 90
            ld.color = (1.0, 0.58, 0.28)
            ld.shadow_soft_size = 0.5
            lo = bpy.data.objects.new(ld.name, ld)
            lo.location = (X, Y + 1.2, spring + 0.3)
            bpy.context.scene.collection.objects.link(lo)
        # stone surround: legs + arch band + keystone
        for s in (-1, 1):
            bx(f"jamb_{x0}_{k}_{s}", (X + s * hw - (0.16 if s < 0 else 0), Y - 0.06, z),
               (X + s * hw + (0.16 if s > 0 else 0), Y + 0.02, spring), coll, M["stone"], 0.01)
        ring = arch_ring(f"arch_{x0}_{k}", u, z, w, h, 0.16, Y - 0.07, Y + 0.02, coll, M["stone"])
        ring.matrix_world = m
        bx(f"key_{x0}_{k}", (X - 0.11, Y - 0.12, z + h - 0.06), (X + 0.11, Y + 0.02, z + h + 0.26), coll, M["stone"], 0.01)
    # plinth, string course, pilasters, cornice with brackets
    bx(f"plinth_{x0}", (x0, Y - 0.07, 0.0), (x0 + W, Y + 0.02, 0.55), coll, M["stone"], 0.02)
    bx(f"string_{x0}", (x0, Y - 0.14, 3.92), (x0 + W, Y + 0.02, 4.14), coll, M["stone"], 0.02)
    bx(f"string2_{x0}", (x0, Y - 0.07, 3.82), (x0 + W, Y + 0.02, 3.92), coll, M["stone"], 0.01)
    for px in (x0, x0 + W - 0.42):
        bx(f"pil_{x0}_{px}", (px, Y - 0.08, 0.55), (px + 0.42, Y + 0.02, 7.4), coll, M["brick"], 0.015)
    bx(f"corn1_{x0}", (x0, Y - 0.1, 7.4), (x0 + W, Y + 0.02, 7.58), coll, M["stone"], 0.015)
    bx(f"corn2_{x0}", (x0, Y - 0.24, 7.58), (x0 + W, Y + 0.02, 7.7), coll, M["stone"], 0.015)
    for i in range(10):
        bxp = x0 + 0.25 + i * 0.5
        bx(f"brk_{x0}_{i}", (bxp - 0.07, Y - 0.42, 7.7), (bxp + 0.07, Y + 0.02, 7.92), coll, M["stone"], 0.012)
    bx(f"corn3_{x0}", (x0, Y - 0.52, 7.92), (x0 + W, Y + 0.02, 8.1), coll, M["stone"], 0.02)
    bx(f"corn4_{x0}", (x0, Y - 0.56, 8.1), (x0 + W, Y + 0.6, 8.18), coll, M["stone"], 0.015)


# --------------------------------------------------------------------------
# cast-iron gas lamp
# --------------------------------------------------------------------------

def gas_lamp(coll, M, pos):
    x, y = pos
    at = Vector((x, y, 0.15))
    parts = []
    # stepped base
    parts.append(lathe("lamp_base", [(0.0, 0.0), (0.24, 0.0), (0.24, 0.07), (0.2, 0.1), (0.19, 0.3), (0.13, 0.42),
                                     (0.12, 0.5), (0.1, 0.55), (0.0, 0.55)], coll, M["iron"], 8, at))
    # fluted post
    bm = bmesh.new()
    seg, rings = 24, []
    for z in (0.55, 2.85):
        rings.append([bm.verts.new((x + (0.068 if k % 2 == 0 else 0.056) * math.cos(2 * math.pi * k / seg),
                                    y + (0.068 if k % 2 == 0 else 0.056) * math.sin(2 * math.pi * k / seg),
                                    0.15 + z * 1.0 - (0 if z < 1 else 0)))
                      for k in range(seg)])
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit.mesh_object("lamp_post", bm, coll, M["iron"])
    for z, r, hgt in ((0.55, 0.09, 0.06), (1.55, 0.082, 0.05), (2.8, 0.09, 0.08)):
        lathe(f"lamp_collar_{z}", [(0, 0), (r, 0), (r, hgt), (0, hgt)], coll, M["iron"], 16, at + Vector((0, 0, z)))
    # ladder arm
    bx("lamp_arm", (x - 0.36, y - 0.025, 2.92), (x + 0.36, y + 0.025, 2.96), coll, M["iron"], 0.008)
    for s in (-1, 1):
        lathe(f"lamp_armball_{s}", [(0, 0), (0.035, 0.0), (0.035, 0.05), (0, 0.06)], coll, M["iron"], 10,
              Vector((x + s * 0.36, y, 2.9)))
    # lantern: tray, tapered glass, corner frames, cap, finial
    lathe("lamp_tray", [(0, 0), (0.12, 0), (0.15, 0.05), (0, 0.05)], coll, M["iron"], 4, at + Vector((0, 0, 2.88)))
    glass = lathe("lamp_glass", [(0.11, 0.0), (0.19, 0.46)], coll, M["lantern"], 4, at + Vector((0, 0, 2.93)))
    glass.rotation_euler.z = 0
    kit.safe_set(glass, "visible_shadow", False)
    for k in range(4):
        a = 2 * math.pi * k / 4
        p0 = Vector((x + 0.112 * math.cos(a), y + 0.112 * math.sin(a), 3.08))
        p1 = Vector((x + 0.193 * math.cos(a), y + 0.193 * math.sin(a), 3.54))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        d = p1 - p0
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.022, v.co.y * 0.022, v.co.z * d.length))
        o = kit.mesh_object(f"lamp_frame{k}", bm, coll, M["iron"])
        o.matrix_world = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    lathe("lamp_cap", [(0, 0), (0.25, 0), (0.25, 0.03), (0.06, 0.22), (0.0, 0.24)], coll, M["iron"], 4,
          at + Vector((0, 0, 3.39)))
    lathe("lamp_finial", [(0, 0), (0.03, 0.0), (0.045, 0.05), (0.02, 0.1), (0.0, 0.14)], coll, M["iron"], 10,
          at + Vector((0, 0, 3.62)))
    ld = bpy.data.lights.new("lamp_key", "POINT")
    ld.energy = 420
    ld.color = kit.lamp_rgb_from_kelvin(2400)
    ld.shadow_soft_size = 0.12
    lo = bpy.data.objects.new("lamp_key", ld)
    lo.location = (x, y, 3.3)
    bpy.context.scene.collection.objects.link(lo)


# --------------------------------------------------------------------------
# crates + barrel
# --------------------------------------------------------------------------

def crate(name, c, s, rot, coll, M):
    o = bx(name, (-s / 2 + 0.02,) * 2 + (0.02,), (s / 2 - 0.02,) * 2 + (s - 0.02,), coll, M["wood"], 0.01)
    parts = [o]
    t = 0.055
    h = s
    for ex, ey in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        parts.append(bx(f"{name}_post{ex}{ey}", (ex * s / 2 - (t if ex > 0 else 0), ey * s / 2 - (t if ey > 0 else 0), 0),
                        (ex * s / 2 + (t if ex < 0 else 0), ey * s / 2 + (t if ey < 0 else 0), h), coll, M["wood_dark"], 0.008))
    for z0 in (0.0, h - t):
        for ax in (0, 1):
            lo = [-s / 2, -s / 2, z0]
            hi = [s / 2, s / 2, z0 + t]
            for sgn in (-1, 1):
                l2, h2 = list(lo), list(hi)
                if ax == 0:
                    l2[1], h2[1] = (s / 2 - t, s / 2) if sgn > 0 else (-s / 2, -s / 2 + t)
                else:
                    l2[0], h2[0] = (s / 2 - t, s / 2) if sgn > 0 else (-s / 2, -s / 2 + t)
                parts.append(bx(f"{name}_rim{z0:.2f}{ax}{sgn}", tuple(l2), tuple(h2), coll, M["wood_dark"], 0.008))
    # diagonal brace on two visible faces
    m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    for p in parts:
        p.matrix_world = m @ p.matrix_world


def crates_and_barrel(coll, M, pos, rng):
    x, y = pos
    crate("crateA", (x, y, 0.15), 0.7, 8, coll, M)
    crate("crateB", (x + 0.78, y + 0.05, 0.15), 0.62, -6, coll, M)
    crate("crateC", (x + 0.3, y + 0.02, 0.85), 0.58, 20, coll, M)
    prof = [(0.0, 0.0)] + [(0.27 + 0.05 * math.sin(math.pi * k / 8), 0.9 * k / 8) for k in range(9)] + [(0.0, 0.9)]
    bar = lathe("barrel", prof, coll, M["wood"], 20, (x - 0.8, y + 0.15, 0.15))
    for z in (0.08, 0.28, 0.62, 0.82):
        r = 0.27 + 0.05 * math.sin(math.pi * z / 0.9) + 0.008
        lathe(f"hoop{z}", [(r, 0), (r, 0.035), (0, 0.035), (0, 0)][:2] + [(r - 0.02, 0.035), (r - 0.02, 0)],
              coll, M["iron"], 20, (x - 0.8, y + 0.15, 0.15 + z))


# --------------------------------------------------------------------------
# light: one warm key (the lamp), cool ambient, haze
# --------------------------------------------------------------------------

def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.03, 0.042, 0.07, 1)
    g.i(bg, "Strength").default_value = 1.0
    out = g.node("ShaderNodeOutputWorld")
    g.link(g.o(bg, "Background"), g.i(out, "Surface"))
    sun = bpy.data.lights.new("moon", "SUN")
    sun.energy = 0.25
    sun.color = (0.55, 0.65, 1.0)
    sun.angle = math.radians(8)
    so = bpy.data.objects.new("moon", sun)
    so.rotation_euler = (math.radians(55), 0, math.radians(200))
    scene.collection.objects.link(so)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (-30, -30, 0), (30, 14, 12), fx,
                         kit.volume_mat("A_haze", (0.62, 0.68, 0.85), 0.014, 0.6))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


# --------------------------------------------------------------------------
# round 2: roof, mirror puddle, exaggerated painted light
# --------------------------------------------------------------------------

def roof(coll, M, x0, rng, W=5.0, Y=2.0):
    """Parapet with stone coping on top of the cornice, a flat tar roof,
    chimney stacks with pots, and a pitched skylight."""
    bx(f"parapet_{x0}", (x0, Y - 0.3, 8.18), (x0 + W, Y + 0.05, 8.85), coll, M["brick"], 0.015)
    bx(f"coping_{x0}", (x0 - 0.02, Y - 0.38, 8.85), (x0 + W + 0.02, Y + 0.12, 8.97), coll, M["stone"], 0.02)
    bx(f"roofdeck_{x0}", (x0, Y + 0.05, 7.9), (x0 + W, 12.0, 8.3), coll, M["roof"], 0)
    bx(f"parapet_back_{x0}", (x0, 11.7, 8.3), (x0 + W, 12.0, 8.7), coll, M["brick"], 0.015)
    if int(x0) % 10 == 0:   # chimney stack every other module
        cx, cy = x0 + rng.uniform(1.0, 3.4), rng.uniform(4.2, 6.5)
        bx(f"chim_{x0}", (cx - 0.55, cy - 0.35, 8.3), (cx + 0.55, cy + 0.35, 10.3), coll, M["brick"], 0.02)
        bx(f"chimcap_{x0}", (cx - 0.65, cy - 0.45, 10.3), (cx + 0.65, cy + 0.45, 10.45), coll, M["stone"], 0.02)
        for k in range(3):
            lathe(f"pot_{x0}_{k}", [(0, 0), (0.12, 0), (0.1, 0.38), (0.13, 0.42), (0.13, 0.46), (0, 0.46)],
                  coll, M["pot"], 12, (cx - 0.33 + 0.33 * k, cy, 10.45))
    else:   # pitched skylight
        sx, sy = x0 + 2.5, rng.uniform(5.0, 7.5)
        kit.prism(f"sky_{x0}", [(-1.0, 8.3), (1.0, 8.3), (1.0, 8.6), (0.0, 9.25), (-1.0, 8.6)],
                  sy - 0.8, sy + 0.8, coll, M["skyglass"], Matrix.Translation((sx, 0, 0)))
        for u in (-1.0, -0.5, 0.0, 0.5, 1.0):
            hz = 9.25 - 0.65 * abs(u)
            bx(f"skybar_{x0}_{u}", (sx + u - 0.03, sy - 0.82, 8.3), (sx + u + 0.03, sy + 0.82, hz + 0.03), coll,
               M["iron"], 0.005)
        bx(f"skyridge_{x0}", (sx - 0.05, sy - 0.85, 9.22), (sx + 0.05, sy + 0.85, 9.3), coll, M["iron"], 0.005)
        # a vent pipe and a hatch to break up the deck
        lathe(f"vent_{x0}", [(0, 0), (0.09, 0), (0.09, 0.8), (0.16, 0.85), (0.0, 0.95)], coll, M["iron"], 10,
              (x0 + 0.8, sy + 2.0, 8.3))


def mirror_puddle(coll, M, centre, rx, ry, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=28, radius=1.0)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x)
        k = 1 + 0.10 * math.sin(2 * a + seed) + 0.07 * math.sin(3 * a + 2 * seed)
        v.co.x *= k * rx
        v.co.y *= k * ry
    o = kit.mesh_object(f"mirror_puddle{seed}", bm, coll, M["mirror"])
    o.location = (*centre, 0.006)
    o.rotation_euler.z = math.radians(-45)   # long axis toward the camera
    return o


def r2_materials(M):
    m = bpy.data.materials.new("A_mirror")
    g = G(m)
    rgb = g.node("ShaderNodeRGB")
    rgb.outputs[0].default_value = (0.30, 0.34, 0.42, 1)
    p = g.finish(rgb.outputs[0], 0.015)
    g.i(p, "Metallic").default_value = 0.85
    M["mirror"] = m
    M["pot"] = painted("A_pot", (0.16, 0.07, 0.04), (0.28, 0.13, 0.07), (0.42, 0.22, 0.12), top=0.3)
    M["skyglass"] = kit.emission_mat("A_skyglass", (0.9, 0.4, 0.12), 0.05)
    M["roof"] = painted("A_roof_r2", (0.035, 0.04, 0.05), (0.07, 0.075, 0.09), (0.12, 0.12, 0.13), top=0.45)
    # window panes a deeper, more saturated amber
    em = M["glass_lit"].node_tree.nodes["Emission"]
    em.inputs["Color"].default_value = (1.0, 0.3, 0.05, 1)
    em.inputs["Strength"].default_value = 0.8
    return M


def lighting_r2(M):
    """Exaggerated, painted light: hot saturated lamp pool, teal sky fill,
    violet bounce from the street, warmer haze near the lamp."""
    lighting(M)
    scene = bpy.context.scene
    hz = bpy.data.materials["A_haze"].node_tree.nodes
    for n in hz:
        if "Density" in n.inputs:
            n.inputs["Density"].default_value = 0.008
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.025, 0.055, 0.065, 1)   # teal night
    bg.inputs["Strength"].default_value = 1.15
    lamp = bpy.data.objects["lamp_key"]
    lamp.data.energy = 800
    lamp.data.color = (1.0, 0.52, 0.18)
    # the pool: a wide soft spot straight down, saturated orange
    sp = bpy.data.lights.new("lamp_pool", "SPOT")
    sp.energy = 2600
    sp.color = (1.0, 0.45, 0.12)
    sp.spot_size = math.radians(115)
    sp.spot_blend = 0.85
    sp.shadow_soft_size = 0.25
    so = bpy.data.objects.new("lamp_pool", sp)
    so.location = lamp.location + Vector((0, 0, 0.05))
    scene.collection.objects.link(so)
    # violet bounce coming up off the wet street onto the facade
    ar = bpy.data.lights.new("bounce", "AREA")
    ar.energy = 900
    ar.color = (0.55, 0.38, 1.0)
    ar.size = 30
    ao = bpy.data.objects.new("bounce", ar)
    ao.location = (0, -6, 0.3)
    ao.rotation_euler = (math.radians(-75), 0, 0)
    scene.collection.objects.link(ao)
    # warm glow volume around the lamp head
    fx = bpy.data.collections["FX"]
    glow = kit.box_minmax("lamp_glow", (lamp.location.x - 1.6, lamp.location.y - 1.6, 1.6),
                          (lamp.location.x + 1.6, lamp.location.y + 1.6, 5.0), fx,
                          kit.volume_mat("A_glow", (1.0, 0.6, 0.3), 0.05, 0.5))
    glow["is_fog"] = True
    kit.safe_set(glow, "visible_shadow", False)


# --------------------------------------------------------------------------
# round 3: window interiors, wet puddle edge, stronger bounce
# --------------------------------------------------------------------------

def interior_glass():
    """Lit pane with a hint of a room: warm ceiling glow fading down, dark
    curtains at the sides, furniture shadow along the bottom."""
    mat = bpy.data.materials.new("A_glass_interior")
    g = G(mat)
    tc = g.node("ShaderNodeTexCoord")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(g.o(tc, "Generated"), g.i(sep, "Vector"))
    u, z = g.o(sep, "X"), g.o(sep, "Z")
    # panes are flat in local y, so Generated z = height, x = across
    glow = g.ramp(z, [(0.0, (0.35, 0.09, 0.02)), (0.35, (0.8, 0.28, 0.06)), (0.85, (1.0, 0.5, 0.16))])
    du = g.math("ABSOLUTE", g.math("SUBTRACT", u, 0.5))
    wav = g.noise(g.o(tc, "Generated"), 9.0, 1.0)
    cur = g.maprange(g.math("ADD", du, g.math("MULTIPLY", wav, 0.05)), 0.22, 0.28, 0.0, 1.0)
    col = g.mix(g.math("MULTIPLY", cur, 0.9), glow, (0.16, 0.035, 0.02))
    furn = g.maprange(g.math("ADD", z, g.math("MULTIPLY", g.noise(g.o(tc, "Generated"), 3.0, 1.0), 0.2)), 0.18, 0.28, 1.0, 0.0)
    col = g.mix(g.math("MULTIPLY", furn, 0.75), col, (0.12, 0.04, 0.03))
    em = g.node("ShaderNodeEmission")
    g.link(col, g.i(em, "Color"))
    g.i(em, "Strength").default_value = 1.1
    out = g.node("ShaderNodeOutputMaterial")
    g.link(g.o(em, "Emission"), g.i(out, "Surface"))
    return mat


def wet_puddle_mat():
    """Mirror core that fades through a dark wet ring into the cobbles."""
    mat = bpy.data.materials.new("A_puddle_wet")
    g = G(mat)
    tc = g.node("ShaderNodeTexCoord")
    gen = g.o(tc, "Generated")
    c = g.node("ShaderNodeVectorMath", operation="SUBTRACT")
    g.link(gen, c.inputs[0])
    c.inputs[1].default_value = (0.5, 0.5, 0.5)
    sc = g.node("ShaderNodeVectorMath", operation="MULTIPLY")
    g.link(c.outputs[0], sc.inputs[0])
    sc.inputs[1].default_value = (2, 2, 0)
    ln = g.node("ShaderNodeVectorMath", operation="LENGTH")
    g.link(sc.outputs[0], ln.inputs[0])
    r = g.math("ADD", g.o(ln, "Value"), g.math("MULTIPLY", g.math("SUBTRACT", g.noise(gen, 4.0, 3.0), 0.5), 0.35))
    core = g.maprange(r, 0.55, 0.45, 0.0, 1.0)
    wet = g.maprange(r, 0.95, 0.75, 0.0, 1.0)
    mirror = g.node("ShaderNodeBsdfPrincipled")
    g.i(mirror, "Base Color").default_value = (0.30, 0.34, 0.42, 1)
    g.i(mirror, "Metallic").default_value = 0.85
    g.i(mirror, "Roughness").default_value = 0.02
    damp = g.node("ShaderNodeBsdfPrincipled")
    g.i(damp, "Base Color").default_value = (0.012, 0.012, 0.016, 1)
    g.i(damp, "Roughness").default_value = 0.12
    g.i(damp, "Alpha").default_value = 0.7
    tr = g.node("ShaderNodeBsdfTransparent")
    m1 = g.node("ShaderNodeMixShader")
    g.link(wet, m1.inputs[0])
    g.link(g.o(tr, "BSDF"), m1.inputs[1])
    g.link(g.o(damp, "BSDF"), m1.inputs[2])
    m2 = g.node("ShaderNodeMixShader")
    g.link(core, m2.inputs[0])
    g.link(m1.outputs[0], m2.inputs[1])
    g.link(g.o(mirror, "BSDF"), m2.inputs[2])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(m2.outputs[0], g.i(out, "Surface"))
    for k, v in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
        try:
            setattr(mat, k, v)
        except Exception:
            pass
    return mat


def round3_polish(M):
    lit = interior_glass()
    old = M["glass_lit"]
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.materials and o.data.materials[0] == old and o.name.startswith("glass_"):
            o.data.materials[0] = lit
    wet = wet_puddle_mat()
    for o in bpy.data.objects:
        if o.name.startswith("mirror_puddle"):
            o.data.materials[0] = wet
            o.scale = (1.35, 1.35, 1)   # the wet ring extends past the mirror
    b = bpy.data.objects["bounce"].data
    b.energy = 2400
    b.color = (0.6, 0.35, 1.0)
    moon = bpy.data.objects["moon"].data
    moon.color = (0.55, 0.6, 1.0)
    moon.energy = 0.35


def round3_extras(M, coll):
    """Figure silhouette in one lit window, dim skylight, all puddles wet."""
    lit = bpy.data.materials["A_glass_interior"]
    pane = bpy.data.objects.get("glass_0.0_1")
    if pane:
        pane.data.materials[0] = lit
        X, Y, z = 3.75, 2.0, 1.1
        sil = kit.emission_mat("A_silhouette", (0.02, 0.006, 0.004), 1.0)
        prof = [(-0.2, 0.0), (0.2, 0.0), (0.22, 0.9), (0.26, 1.05), (0.12, 1.15), (0.09, 1.2),
                (0.11, 1.38), (0.0, 1.45), (-0.11, 1.38), (-0.09, 1.2), (-0.12, 1.15), (-0.26, 1.05), (-0.22, 0.9)]
        fig = kit.flat_profile("figure", [(X - 0.3 + u * 1.1, z + 0.35 + h * 1.1) for u, h in prof], Y + 0.19, coll, sil)
        kit.safe_set(fig, "visible_shadow", False)
    sky = bpy.data.materials["A_skyglass"].node_tree.nodes["Emission"]
    sky.inputs["Strength"].default_value = 0.012
    wet = bpy.data.materials["A_puddle_wet"]
    for o in bpy.data.objects:
        if o.name.startswith("puddle"):
            o.data.materials[0] = wet
    bpy.data.objects["bounce"].data.energy = 1700
