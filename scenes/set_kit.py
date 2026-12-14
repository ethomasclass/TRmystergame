"""Shared kit for the redesigned interiors (concepts/sets/*.png): richer surfaces and set pieces.

Surfaces are procedural painted shaders with our CC0 textures (textures/painted_ext) mixed in:
  plaster()   cracked plaster with brick showing through, stains, grime at the foot
  checker()   veined marble checkerboard, scuffed, with a wet sheen
  planks()    worn floorboards with scuffs and dark seams
  brick()     sooty brick, iron() / rust(), wet_stone()
Set pieces: balustrade, beam with knee braces, stair, chandelier, sconce, pendant, radiator,
coat tree, revolving door, cell bars, catwalk, rails.
"""
import math
import os

import bpy

import blockout_kit as kit
import painted_assets as pa
import dressing
from painted_materials import G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAINTED = os.path.join(ROOT, "textures", "painted_ext")


def _img(g, name, vec, tile):
    sc = g.node("ShaderNodeVectorMath", operation="SCALE")
    g.link(vec, sc.inputs[0])
    sc.inputs["Scale"].default_value = 1.0 / tile
    t = g.node("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(PAINTED, name + ".png"), check_existing=True)
    g.link(sc.outputs[0], g.i(t, "Vector"))
    return g.o(t, "Color")


def _cracks(g, pos, scale, amount, width=0.012):
    """thin dark crack lines: voronoi edges, distorted, only where a noise lets them through"""
    nz = g.node("ShaderNodeTexNoise")
    g.link(pos, g.i(nz, "Vector"))
    g.i(nz, "Scale").default_value = 3.0
    g.i(nz, "Detail").default_value = 4.0
    add = g.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    g.link(g.o(nz, "Color"), add.inputs[0])
    add.inputs[1].default_value = (0.25, 0.25, 0.25)
    g.link(pos, add.inputs[2])
    v = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g.link(add.outputs[0], g.i(v, "Vector"))
    g.i(v, "Scale").default_value = scale
    line = g.maprange(g.o(v, "Distance"), 0.0, width, 1.0, 0.0)
    gate = g.maprange(g.noise(pos, 0.7, 2.0, 0.5), 0.52, 0.58, 0.0, amount)
    return g.math("MULTIPLY", line, gate)


def plaster(name, dark, mid, light, brick_tint=(0.85, 0.55, 0.42), patch=0.6, crack=1.0, grime_h=1.4, rough=0.88):
    m = bpy.data.materials.new(name)
    g = G(m)
    vec, z, geo = g.coords("wall")
    pos = g.o(geo, "Position")
    n = g.maprange(g.noise(pos, 1.4, 4.0, 0.55), 0.3, 0.7, 0.0, 1.0)
    col = g.ramp(n, [(0.1, dark), (0.5, mid), (0.9, light)])
    st = g.maprange(g.noise(pos, 0.3, 2.0, 0.5), 0.5, 0.78, 0.0, 0.45)          # water stains
    col = g.mix(st, col, (0.55, 0.45, 0.32), "MULTIPLY")
    pn = g.noise(pos, 0.45, 5.0, 0.7)                                          # plaster fallen away
    pm = g.maprange(pn, patch, patch + 0.025, 0.0, 1.0)
    rim = g.math("SUBTRACT", g.maprange(pn, patch - 0.03, patch, 0.0, 1.0), pm, clamp=True)
    bc = g.mix(1.0, _img(g, "Bricks037", vec, 1.3), brick_tint, "MULTIPLY")
    col = g.mix(pm, col, bc)
    col = g.mix(g.math("MULTIPLY", rim, 0.55), col, (0.16, 0.12, 0.09))
    cr = _cracks(g, pos, 1.6, crack)
    col = g.mix(g.math("MULTIPLY", cr, 0.85), col, (0.07, 0.055, 0.045))
    col = g.mix(1.0, col, g.gray(g.maprange(z, 0.0, grime_h, 0.55, 1.0)), "MULTIPLY")   # grime at the foot
    g.finish(col, rough, height=g.math("SUBTRACT", 1.0, g.math("ADD", cr, g.math("MULTIPLY", pm, 0.5))), bump=0.25)
    m.diffuse_color = (*mid, 1)
    return m


def checker(name, tile=0.6, a=(0.62, 0.6, 0.55), b=(0.035, 0.035, 0.035), rough=0.32, wear=0.5):
    m = bpy.data.materials.new(name)
    g = G(m)
    vec, z, geo = g.coords("ground")
    pos = g.o(geo, "Position")
    ch = g.node("ShaderNodeTexChecker")
    g.link(vec, g.i(ch, "Vector"))
    g.i(ch, "Scale").default_value = 1.0 / tile
    g.i(ch, "Color1").default_value = (1, 1, 1, 1)
    g.i(ch, "Color2").default_value = (0, 0, 0, 1)
    col = g.mix(ch.outputs[-1], b, a)
    veins = _img(g, "Marble012", vec, 1.1)
    col = g.mix(0.55, col, g.mix(1.0, veins, (1.15, 1.1, 1.0), "MULTIPLY"), "MULTIPLY")
    gr = g.node("ShaderNodeTexBrick")       # grout lines on the same grid
    g.link(vec, g.i(gr, "Vector"))
    g.i(gr, "Scale").default_value = 1.0 / tile
    gr.offset = 0.0
    g.i(gr, "Mortar Size").default_value = 0.012
    g.i(gr, "Brick Width").default_value = 1.0
    g.i(gr, "Row Height").default_value = 1.0
    g.i(gr, "Color1").default_value = (1, 1, 1, 1)
    g.i(gr, "Color2").default_value = (1, 1, 1, 1)
    g.i(gr, "Mortar").default_value = (0.12, 0.1, 0.08, 1)
    col = g.mix(1.0, col, g.o(gr, "Color"), "MULTIPLY")
    scuff = g.maprange(g.noise(pos, 2.2, 5.0, 0.6), 0.45, 0.75, 0.0, wear)
    col = g.mix(scuff, col, (0.3, 0.26, 0.2))
    col = g.mix(g.maprange(g.noise(pos, 0.25, 2.0, 0.5), 0.45, 0.7, 0.0, 0.5), col, (0.5, 0.42, 0.3), "MULTIPLY")
    g.finish(col, rough)
    m.diffuse_color = (*a, 1)
    return m


def planks(name, dark=(0.07, 0.04, 0.022), mid=(0.17, 0.1, 0.05), light=(0.3, 0.19, 0.1), tile=1.6, wear=0.4, img="Planks037A", fac=0.75):
    m = pa.painted(name, dark, mid, light, stretch=(1, 7, 1), scale=1.8, grime=0.6, top=0.12)
    dressing.tex_mix(m, img, "ground", tile, fac, "MIX", (0.95, 0.75, 0.58))
    nt, p, sock, src = dressing._base_socket(m)
    g = G.__new__(G)
    g.nt, g.x = nt, 0
    geo = g.node("ShaderNodeNewGeometry")
    sc = g.maprange(g.noise(g.o(geo, "Position"), 3.0, 4.0, 0.6), 0.5, 0.8, 0.0, wear)
    out = g.mix(sc, src, (0.42, 0.33, 0.24))
    g.link(out, sock)
    return m


def brick(name, img="Bricks037", tint=(0.9, 0.62, 0.5), soot=0.5, tile=1.4):
    m = pa.painted(name, (0.06, 0.035, 0.028), (0.13, 0.07, 0.05), (0.22, 0.13, 0.09), grime=0.6)
    dressing.tex_mix(m, img, "wall", tile, 0.85, "MIX", tint)
    dressing.moss_and_dirt(m, 0.0, soot, 1.8)
    return m


def rust(name, base=None, fac=0.55, tile=1.5):
    m = (base or pa.painted("A_iron_r", (0.008, 0.011, 0.012), (0.025, 0.033, 0.035), (0.06, 0.075, 0.075),
                            stretch=(4, 4, 1), scale=3.0, rough=0.5, spec=0.5, top=0.4)).copy()
    m.name = name
    dressing.tex_mix(m, "Rust009", "wall", tile, fac, "MIX", (0.75, 0.5, 0.35))
    return m


def wet_stone(name):
    m = pa.painted(name, (0.03, 0.032, 0.035), (0.07, 0.07, 0.072), (0.13, 0.125, 0.12), rough=0.25, spec=0.6, grime=0.7)
    dressing.tex_mix(m, "PavingStones046", "ground", 1.6, 0.7, "MULTIPLY", (1.0, 1.0, 1.05))
    return m


# --------------------------------------------------------------------- set pieces
def box(name, lo, hi, c, m, walk=False, bev=0.01):
    import gilpatrick5 as street
    return street.box(name, lo, hi, c, m, walkable=walk, bev=bev)


def light(name, loc, e, col=(1.0, 0.76, 0.46), size=0.15, kind="POINT"):
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = e, col
    if kind == "AREA":
        l.size = size
    else:
        l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return o


def spindle(name, x, y, z0, h, c, m, r=0.035):
    o = kit.cylinder(name, r, h, c, m, segments=8)
    o.location = (x, y, z0)
    return o


def balustrade(name, p0, p1, z, c, M, h=0.95, gap=0.24, rail="wood_dark", post="wood"):
    """turned spindles between two points at floor height z, top rail and bottom rail, newel posts at the ends"""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(L / gap))
    for k in range(n + 1):
        t = k / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if k in (0, n):
            box(f"{name}_newel{k}", (x - 0.09, y - 0.09, z), (x + 0.09, y + 0.09, z + h + 0.12), c, M[rail], bev=0.02)
        else:
            spindle(f"{name}_sp{k}", x, y, z + 0.06, h - 0.1, c, M[post])
    dx, dy = (x1 - x0) / L, (y1 - y0) / L
    for part, zz, th in (("top", z + h - 0.04, 0.09), ("bot", z + 0.03, 0.06)):
        r = kit.box(f"{name}_{part}", (L, 0.09, th), c, M[rail])
        r.location = ((x0 + x1) / 2, (y0 + y1) / 2, zz)
        r.rotation_euler = (0, 0, math.atan2(dy, dx))


def beam(name, lo, hi, c, M, braces=(), brace_len=0.7):
    """a heavy timber; braces: list of (x, y, dir) knee braces dropping from the beam to a post or wall"""
    box(name, lo, hi, c, M["wood_dark"], bev=0.02)
    zb = lo[2]
    for k, (x, y, d) in enumerate(braces):
        b = kit.box(f"{name}_brace{k}", (0.12, 0.12, brace_len * 1.35), c, M["wood_dark"])
        dx, dy = d
        b.location = (x + dx * brace_len / 2, y + dy * brace_len / 2, zb - brace_len / 2)
        b.rotation_euler = (math.radians(45) * dy, -math.radians(45) * dx, 0)


def stair(name, x0, x1, y0, n, rise, run, c, M, dirn=1, z0=0.0, tread="wood_dark", body="wood", runner=None):
    """a straight flight along y (dirn +1 climbs toward +y)"""
    for k in range(n):
        ya = y0 + dirn * k * run
        yb = ya + dirn * (run + 0.02)
        lo, hi = (x0, min(ya, yb), z0), (x1, max(ya, yb), z0 + (k + 1) * rise)
        box(f"{name}_step{k}", lo, hi, c, M[body], bev=0.01)
        box(f"{name}_tread{k}", (x0 - 0.02, min(ya, yb), hi[2]), (x1 + 0.02, max(ya, yb), hi[2] + 0.03), c, M[tread], bev=0.004)
        if runner:
            box(f"{name}_run{k}", (x0 + 0.25, min(ya, yb), hi[2] + 0.03), (x1 - 0.25, max(ya, yb), hi[2] + 0.035), c, M[runner], bev=0)


def chandelier(name, loc, c, M, e=700, arms=6, r=0.55, drop=0.9):
    x, y, z = loc
    kit.cylinder(name + "_chain", 0.015, drop, c, M["brass"], segments=6).location = (x, y, z - drop)
    kit.blob(name + "_hub", 0.12, (1, 1, 1.4), c, M["brass"]).location = (x, y, z - drop - 0.05)
    ring = bpy.data.objects.new(name + "_ringsrc", None)
    for k in range(arms):
        a = k * 2 * math.pi / arms
        ax, ay = x + r * math.cos(a), y + r * math.sin(a)
        arm = kit.box(f"{name}_arm{k}", (r, 0.03, 0.03), c, M["brass"])
        arm.location = (x + r / 2 * math.cos(a), y + r / 2 * math.sin(a), z - drop - 0.12)
        arm.rotation_euler = (0, 0, a)
        kit.cylinder(f"{name}_cup{k}", 0.05, 0.14, c, M["glass_warm"] if "glass_warm" in M else M["bulb"], segments=12, radius_top=0.11).location = (ax, ay, z - drop - 0.12)
        kit.blob(f"{name}_shade{k}", 0.055, (1, 1, 1), c, M["bulb"]).location = (ax, ay, z - drop - 0.03)
    light(name + "_l", (x, y, z - drop - 0.35), e, size=0.4)
    return ring


def sconce(name, loc, c, M, e=60, wall="n"):
    x, y, z = loc
    kit.blob(name + "_plate", 0.07, (1, 0.3, 1.3) if wall == "n" else (0.3, 1, 1.3), c, M["brass"]).location = loc
    off = (0, -0.14, 0.06) if wall == "n" else (0.14, 0, 0.06)
    b = (x + off[0], y + off[1], z + off[2])
    kit.blob(name + "_bulb", 0.075, (1, 1, 1.2), c, M["bulb"]).location = b
    light(name + "_l", (b[0] + off[0], b[1] + off[1], b[2] - 0.15), e, size=0.08)


def pendant(name, loc, c, M, e=300, cord=1.2, shade="brass", col=(1.0, 0.8, 0.5)):
    x, y, z = loc
    kit.cylinder(name + "_cord", 0.01, cord, c, M["iron"], segments=6).location = (x, y, z)
    kit.cylinder(name + "_shade", 0.26, 0.16, c, M[shade], segments=16, radius_top=0.06).location = (x, y, z - 0.16)
    kit.blob(name + "_bulb", 0.06, (1, 1, 1), c, M["bulb"]).location = (x, y, z - 0.16)
    light(name + "_l", (x, y, z - 0.32), e, col, size=0.12)


def radiator(name, x, y, length, c, M, along="y", h=0.8, m="gold"):
    n = int(length / 0.08)
    for k in range(n):
        t = -length / 2 + k * 0.08
        if along == "y":
            box(f"{name}_{k}", (x - 0.1, y + t, 0.08), (x + 0.1, y + t + 0.05, h), c, M[m], bev=0.015)
        else:
            box(f"{name}_{k}", (x + t, y - 0.1, 0.08), (x + t + 0.05, y + 0.1, h), c, M[m], bev=0.015)


def coat_tree(name, x, y, c, M):
    kit.cylinder(name + "_pole", 0.035, 1.85, c, M["wood_dark"], segments=8).location = (x, y, 0)
    for k in range(3):
        a = k * 2.1
        f = kit.box(f"{name}_foot{k}", (0.45, 0.05, 0.05), c, M["wood_dark"])
        f.location = (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), 0.04)
        f.rotation_euler = (0, 0, a)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        kit.blob(f"{name}_hook{k}", 0.05, (1, 1, 1), c, M["brass"]).location = (x + 0.14 * math.cos(a), y + 0.14 * math.sin(a), 1.75)


def revolving_door(name, x, y, c, M, r=1.05, h=2.6):
    glass = M.get("glass_door") or globals()["glass"]("S_glass_door")
    M["glass_door"] = glass
    kit.cylinder(name + "_floor", r + 0.08, 0.04, c, M["brass"], segments=32).location = (x, y, 0)
    kit.cylinder(name + "_cap", r + 0.12, 0.3, c, M["wood"], segments=32).location = (x, y, h)
    kit.cylinder(name + "_capband", r + 0.14, 0.06, c, M["brass"], segments=32).location = (x, y, h + 0.36)
    kit.cylinder(name + "_post", 0.06, h, c, M["brass"], segments=8).location = (x, y, 0)
    for k in range(4):
        a = k * math.pi / 2 + math.radians(20)
        w = kit.box(f"{name}_wing{k}", (r - 0.05, 0.05, h - 0.1), c, glass)
        w.location = (x + (r / 2) * math.cos(a), y + (r / 2) * math.sin(a), h / 2)
        w.rotation_euler = (0, 0, a)
        fr = kit.box(f"{name}_wingf{k}", (r - 0.05, 0.07, 0.06), c, M["brass"])
        fr.location = (x + (r / 2) * math.cos(a), y + (r / 2) * math.sin(a), 0.9)
        fr.rotation_euler = (0, 0, a)
    for side in (-1, 1):   # curved glass enclosure on two sides, open to the street and to the lobby
        for k in range(7):
            a = math.radians(side * 90 + (k - 3) * 14)
            p = kit.box(f"{name}_enc{side}_{k}", (0.03, 2 * r * math.sin(math.radians(7)), h), c, glass)
            p.location = (x + r * math.cos(a), y + r * math.sin(a), h / 2)
            p.rotation_euler = (0, 0, a)
            kit.cylinder(f"{name}_rib{side}_{k}", 0.025, h, c, M["brass"], segments=6).location = (x + r * math.cos(a + math.radians(7)), y + r * math.sin(a + math.radians(7)), 0)
        kit.box(f"{name}_mull{side}", (0.06, 0.06, h), c, M["brass"]).location = (x + r * math.cos(math.radians(side * 90 - 42)), y + r * math.sin(math.radians(side * 90 - 42)), h / 2)


def cell_bars(name, x0, x1, y, c, M, h=3.0, gap=0.14, door=None):
    n = int((x1 - x0) / gap)
    for k in range(n + 1):
        x = x0 + k * gap
        kit.cylinder(f"{name}_b{k}", 0.022, h, c, M["iron"], segments=6).location = (x, y, 0)
    for zz in (0.08, 1.05, h - 0.06):
        box(f"{name}_rail{zz}", (x0 - 0.04, y - 0.05, zz - 0.04), (x1 + 0.04, y + 0.05, zz + 0.04), c, M["iron"], bev=0.005)
    if door:
        box(f"{name}_lock", (door - 0.12, y - 0.08, 0.95), (door + 0.12, y + 0.08, 1.2), c, M["brass"], bev=0.01)


def pipe_rail(name, pts, z, c, M, m="brass", r=0.025):
    """a brass hand rail through points, with posts"""
    for k in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        r_ = kit.cylinder(f"{name}_{k}", r, L, c, M[m], segments=8)
        r_.location = (x0, y0, z)
        r_.rotation_euler = (math.radians(-90), 0, math.atan2(y1 - y0, x1 - x0) - math.radians(90))
        kit.cylinder(f"{name}_post{k}", r, z, c, M[m], segments=8).location = (x0, y0, 0)
    kit.cylinder(f"{name}_postE", r, z, c, M[m], segments=8).location = (pts[-1][0], pts[-1][1], 0)


def rug(name, field=(0.22, 0.04, 0.03), border=(0.06, 0.05, 0.12), accent=(0.55, 0.38, 0.16), dark=(0.05, 0.02, 0.015)):
    """an oriental rug on a box: bands at the edge, a medallion in the middle, a small lattice in the field"""
    m = bpy.data.materials.new(name)
    g = G(m)
    tc = g.node("ShaderNodeTexCoord")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(g.o(tc, "Generated"), g.i(sep, "Vector"))
    u, v = g.o(sep, "X"), g.o(sep, "Y")
    eu = g.math("MINIMUM", u, g.math("SUBTRACT", 1.0, u))
    ev = g.math("MINIMUM", v, g.math("SUBTRACT", 1.0, v))
    e = g.math("MINIMUM", eu, ev)                       # 0 at the edge, 0.5 in the middle
    col = g.ramp(e, [(0.0, dark), (0.02, accent), (0.035, border), (0.09, border), (0.1, accent), (0.115, field)])
    du, dv = g.math("SUBTRACT", u, 0.5), g.math("SUBTRACT", v, 0.5)
    r = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", du, du), g.math("MULTIPLY", g.math("MULTIPLY", dv, dv), 1.6)))
    med = g.ramp(r, [(0.0, accent), (0.06, border), (0.12, accent), (0.14, field)])
    inner = g.maprange(e, 0.12, 0.14, 0.0, 1.0)
    col = g.mix(g.math("MULTIPLY", inner, g.maprange(r, 0.13, 0.15, 1.0, 0.0)), col, med)
    lat = g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", g.math("ADD", u, v), 60.0)), g.math("SINE", g.math("MULTIPLY", g.math("SUBTRACT", u, v), 60.0)))
    latm = g.math("MULTIPLY", g.maprange(lat, 0.6, 0.9, 0.0, 0.5), g.math("MULTIPLY", inner, g.maprange(r, 0.15, 0.17, 0.0, 1.0)))
    col = g.mix(latm, col, accent)
    pos = g.o(g.node("ShaderNodeNewGeometry"), "Position")
    col = g.mix(g.maprange(g.noise(pos, 4.0, 4.0, 0.6), 0.4, 0.7, 0.0, 0.35), col, (0.3, 0.25, 0.2), "MULTIPLY")
    g.finish(col, 0.95)
    m.diffuse_color = (*field, 1)
    return m


def glass(name, rgb=(0.35, 0.55, 0.6), alpha=0.28, emit=0.15):
    m = bpy.data.materials.new(name)
    g = G(m)
    p = g.finish((*rgb,), 0.05) if False else None
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    pb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(pb.outputs[0], out.inputs["Surface"])
    pb.inputs["Base Color"].default_value = (*rgb, 1)
    pb.inputs["Roughness"].default_value = 0.05
    pb.inputs["Alpha"].default_value = alpha
    pb.inputs["Emission Color"].default_value = (*rgb, 1)
    pb.inputs["Emission Strength"].default_value = emit
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


# ---------------------------------------------------------------- enlarging a room without pulling its furniture apart
_SHIFT = []   # (lo, hi, dx, dy) of every furniture group moved by grow_room, for grow_point


def _bbox(o):
    from mathutils import Vector
    pts = [m.matrix_world @ Vector(c) for m in [o, *o.children_recursive] if m.type == "MESH" for c in m.bound_box]
    return ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]) if pts else None


def grow_room(G, arch, rigid=()):
    """Spread a room out in plan by G. Walls, floors and very long pieces (in `arch`, or over 4.5 m) stretch; everything else keeps
    its size, and pieces that touch (a desk, its legs, the lamp and the papers on it) move together as one group. Heights never change."""
    bpy.context.view_layer.update()
    _SHIFT.clear()
    small, lights = [], []
    for o in list(bpy.data.objects):
        if o.parent is not None or o.type == "CAMERA":
            continue
        bb = _bbox(o)
        if bb is None:
            lights.append(o)
            continue
        long_ = max(bb[1][0] - bb[0][0], bb[1][1] - bb[0][1]) > 4.5
        flat = o.type == "MESH" and bb[1][2] < 0.03 and max(bb[1][0] - bb[0][0], bb[1][1] - bb[0][1]) > 1.5     # rugs
        if (o in arch or long_ or flat or o.get("is_fog")) and not o.name.startswith(tuple(rigid) or ("\0",)):
            if o.type == "MESH" and not o.children and o.rotation_euler.to_matrix().col[2][2] <= 0.9:
                # lying or leaning pieces (pipes, braces, rails): stretch the shape itself, so it still meets the walls
                from mathutils import Matrix
                if o.data.users > 1:
                    o.data = o.data.copy()
                o.data.transform(Matrix.Diagonal((G, G, 1, 1)) @ o.matrix_world)
                o.matrix_world = Matrix()
                continue
            o.location = (o.location.x * G, o.location.y * G, o.location.z)
            o.scale = (o.scale.x * G, o.scale.y * G, o.scale.z)
        else:
            small.append((o, bb))
    n = len(small)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    e = 0.02
    for i in range(n):
        (a0, a1) = small[i][1]
        for j in range(i + 1, n):
            (b0, b1) = small[j][1]
            if all(a0[k] - e <= b1[k] and b0[k] - e <= a1[k] for k in range(3)):
                par[find(i)] = find(j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    for g in groups.values():
        lo = [min(small[i][1][0][k] for i in g) for k in range(3)]
        hi = [max(small[i][1][1][k] for i in g) for k in range(3)]
        dx, dy = (lo[0] + hi[0]) / 2 * (G - 1), (lo[1] + hi[1]) / 2 * (G - 1)
        for i in g:
            small[i][0].location.x += dx
            small[i][0].location.y += dy
        _SHIFT.append((lo, hi, dx, dy))
    for o in lights:
        x, y, z = grow_point(o.location, G, 0.45)
        o.location = (x, y, o.location.z)
    bpy.context.view_layer.update()


def grow_point(p, G, pad=0.05):
    """where a point of the un-grown room ends up: with the furniture it lies on, else simply spread out"""
    best = None
    for lo, hi, dx, dy in _SHIFT:
        if lo[0] - pad <= p[0] <= hi[0] + pad and lo[1] - pad <= p[1] <= hi[1] + pad and lo[2] - pad <= p[2] <= hi[2] + max(pad, 0.12):
            a = (hi[0] - lo[0]) * (hi[1] - lo[1])
            if best is None or a < best[0]:
                best = (a, dx, dy)
    return (p[0] + best[1], p[1] + best[2], p[2]) if best else (p[0] * G, p[1] * G, p[2])


def grow_points(points, G):
    """clue markers follow the furniture; people and standing spots spread with the floor"""
    return {k: (grow_point(v, G) if k.startswith("clue_") else (v[0] * G, v[1] * G, v[2])) for k, v in points.items()}


# ---------------------------------------------------------------- a street door on a cut-away wall
def exit_door(name, at, c, M, wall="e", w=1.2, h=2.5, double=False, glazed=True, low=0.45, span=None, sliding=False, mat="wood_dark", trim="brass", low_mat="wood_dark", lit=True):
    """(2.5 m high, because the game draws people 18% larger than life: beside them it reads as a normal 2.1 m door.)
    A real door in a near wall that has been cut low so it never hides the floor: frame, lintel, transom, leaf standing open outward,
    sill, mat and a small lamp. `at` = middle of the opening on the wall's inner face; `span` = (from, to) along the wall for the low wall."""
    from mathutils import Matrix
    x, y = at
    T = Matrix.Translation((x, y, 0)) @ (Matrix.Rotation(math.radians(-90), 4, "Z") if wall == "e" else Matrix.Rotation(math.radians(180), 4, "Z"))
    # local frame: the wall runs along x, +y points out of the room for wall "e" after the turn; "s" likewise
    def part(n, lo, hi, m, walk=False, rot=None, about=(0, 0)):
        o = kit.box_minmax(f"{name}_{n}", lo, hi, c, M[m] if isinstance(m, str) else m, walkable=walk)
        R = Matrix.Translation((*about, 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z") @ Matrix.Translation((-about[0], -about[1], 0)) if rot else Matrix()
        o.data.transform(T @ R)
        o.data.update()
        return o
    half, j, t = w / 2, 0.11, 0.2
    for s in (-1, 1):
        part(f"jamb{s}", (min(s * half, s * (half + j)), 0, 0), (max(s * half, s * (half + j)), t, h + 0.42), mat)
        part(f"foot{s}", (min(s * half, s * (half + j + 0.03)), -0.03, 0), (max(s * half, s * (half + j + 0.03)), t + 0.03, 0.22), trim)
    part("lintel", (-half - j, 0, h), (half + j, t, h + 0.1), mat)
    part("head", (-half - j - 0.05, -0.04, h + 0.42), (half + j + 0.05, t + 0.04, h + 0.54), mat)
    gl = glass(f"{name}_glass", (0.75, 0.6, 0.35), 0.35, 0.5)
    part("transom", (-half, 0.08, h + 0.1), (half, 0.11, h + 0.42), gl)
    part("sill", (-half, -0.02, 0.0), (half, t + 0.25, 0.015), trim, walk=True)
    part("mat", (-half + 0.08, -0.85, 0.0), (half - 0.08, -0.15, 0.014), "rug" if "rug" in M else "leather", walk=True)
    if sliding:      # a freight door run back along the outside of the wall on an iron track
        part("leaf", (half + j, t + 0.02, 0.04), (half + j + w * 0.95, t + 0.1, h), mat)
        for z in (0.35, 1.05, 1.75):
            part(f"strap{z}", (half + j, t + 0.1, z), (half + j + w * 0.95, t + 0.12, z + 0.09), trim)
        part("track", (-half - 0.2, t + 0.03, h + 0.06), (half + j + w * 1.05, t + 0.1, h + 0.13), trim)
    else:
        leaves = ((-1, half), (1, half)) if double else ((-1, w),)
        for s, lw in leaves:
            hx, a = s * half, (-s) * 82        # hinged at this jamb, swung out
            a = -a if wall in ("e", "s") else a
            X = lambda u: hx - s * u
            def lp(n, u0, u1, z0, z1, m, d=0.045):
                part(f"leaf{s}_{n}", (min(X(u0), X(u1)), t - d, z0), (max(X(u0), X(u1)), t, z1), m, rot=s * -82, about=(hx, t))
            if glazed:
                lp("rail_b", 0, lw, 0.03, 0.85, mat)
                lp("rail_t", 0, lw, h - 0.16, h - 0.02, mat)
                lp("st0", 0, 0.1, 0.85, h - 0.16, mat)
                lp("st1", lw - 0.1, lw, 0.85, h - 0.16, mat)
                lp("pane", 0.1, lw - 0.1, 0.85, h - 0.16, gl, 0.02)
                lp("push", lw - 0.09, lw - 0.03, 0.95, 1.2, trim, 0.07)
            else:
                lp("slab", 0, lw, 0.03, h - 0.02, mat)
                lp("pan0", 0.12, lw - 0.12, 0.2, 0.9, trim if False else mat, 0.065)
                lp("pan1", 0.12, lw - 0.12, 1.1, h - 0.2, mat, 0.065)
                lp("knob", lw - 0.1, lw - 0.04, 0.98, 1.06, trim, 0.1)
    if span:
        for k, (a, b) in enumerate(((span[0], -half - j), (half + j, span[1]))):
            if b - a > 0.1:
                part(f"low{k}", (a, 0, 0), (b, t, low), low_mat)
                part(f"lowcap{k}", (a, -0.03, low), (b, t + 0.03, low + 0.05), mat)
    if lit:
        L = T @ Matrix.Translation((0, -0.15, h + 0.25))
        light(f"{name}_lamp", tuple(L.translation), 70, (1.0, 0.8, 0.5), 0.1)


def clock_hands(name, loc, r, c, M, hour=1, minute=20):
    """hands and hour marks for a wall clock on the north wall, so no clock has a blank face"""
    x, y, z = loc
    for k in range(12):
        a = math.radians(30 * k)
        o = kit.box(f"{name}_tick{k}", (0.018, 0.012, 0.05 if k % 3 == 0 else 0.028), c, M["iron"])
        o.location, o.rotation_euler = (x + math.sin(a) * r * 0.82, y, z + math.cos(a) * r * 0.82), (0, a, 0)
    for nm, ln, wd, a in (("h", 0.5, 0.034, math.radians(30 * (hour + minute / 60))), ("m", 0.74, 0.022, math.radians(6 * minute))):
        o = kit.box(f"{name}_{nm}", (wd, 0.014, r * ln), c, M["iron"])
        o.location, o.rotation_euler = (x + math.sin(a) * r * ln / 2, y - 0.01, z + math.cos(a) * r * ln / 2), (0, a, 0)


# ---------------------------------------------------------------- rails that follow a stair, and helpers for real, walkable levels
def slope_rail(name, p0, p1, c, M, h=0.9, gap=0.28, rail="wood_dark", post="wood", newels=(True, True), r=0.028):
    """a hand rail with spindles from floor point p0 to floor point p1 (x, y, z), level or sloping. Built square to the room,
    so it stretches correctly when the room is enlarged."""
    import bmesh
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    n = max(2, int(L / gap))
    for k in range(n + 1):
        t = k / n
        x, y, z = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
        if (k == 0 and newels[0]) or (k == n and newels[1]):
            box(f"{name}_newel{k}", (x - 0.07, y - 0.07, z), (x + 0.07, y + 0.07, z + h + 0.1), c, M[rail], bev=0.015)
        else:
            spindle(f"{name}_sp{k}", x, y, z, h - 0.03, c, M[post], r)
    for part, dz, w, t in (("top", h, 0.045, 0.07), ("mid", h * 0.12, 0.03, 0.045)):
        bm = bmesh.new()
        v = [bm.verts.new((x - uy * s * w, y + ux * s * w, z + dz + e * t)) for x, y, z in (p0, p1) for s, e in ((-1, -1), (1, -1), (1, 0), (-1, 0))]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([v[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit.mesh_object(f"{name}_{part}", bm, c, M[rail])


def add_arch(arch, *prefixes, skip=()):
    """mark pieces as part of the building, so they stretch with the walls instead of moving as furniture"""
    arch |= {o for o in bpy.data.objects if o.name.startswith(prefixes) and not (skip and o.name.startswith(tuple(skip)))}


def big_cam(c, old_scale, W=2128, H=1200, **kw):
    """the same scale on screen as the old 1920 px picture, in a larger picture that the game's camera scrolls over"""
    return kit.setup_camera(dict(c, ortho_scale=old_scale * W / 1920, resolution=(W, H), **kw))


def stringer(name, p0, p1, c, m, d=0.16, w=0.025):
    """a sloping plate under the edge of an open stair, from floor point p0 up to p1 (runs along y)"""
    import bmesh
    (x, y0, z0), (_, y1, z1) = p0, p1
    bm = bmesh.new()
    v = [bm.verts.new((x + s * w, y, z + e)) for y, z in ((y0, z0), (y1, z1)) for s, e in ((-1, -0.02), (1, -0.02), (1, d * 0.5), (-1, d * 0.5))]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit.mesh_object(name, bm, c, m)
