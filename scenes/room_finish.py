"""The last pass over every room: where the eye goes.

  quiet     floors and walls are pulled toward one calm tone, so people, set pieces and clues carry the contrast
  colour    that tone is the room's own colour inside the shared amber / teal look (the colour script)
  key       a warm pool of light on the person who matters; every other lamp is turned down a little
  path      a runner or smaller pools that lead from the door to that person
  sign      one thing on the wall that teaches without a card. Wording marked REAL was in use in 1912; FACT = true, layout ours
  light.png a low-res picture of the light alone (everything painted matt white); the game tints the sprites with it
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

import blockout_kit as kit
import dressing
from painted_materials import G

WARM, GOLD, CREAM = (1.0, 0.74, 0.42), (1.0, 0.66, 0.3), (1.0, 0.84, 0.62)

# key positions are where the game actually stands each person (nearest open floor to the marker), measured in play
ROOMS = {
    # crimson and coal
    "union_depot": dict(
        quiet={"flags": ((0.05, 0.055, 0.065), 0.5), "plaster": ((0.22, 0.15, 0.12), 0.4)},
        dim=0.85, keys=[((-0.79, -1.85, 0.6), 2850, GOLD, 46)], pools=[((0.6, 3.4, 0.6), 1120), ((2.9, 1.2, 0.6), 720)]),
    # bone, tallow and rust
    "packing_house": dict(
        lamp=(0.95, 0.95, 0.78),
        quiet={"sawdust": ((0.2, 0.185, 0.14), 0.6), "whitewash": ((0.5, 0.5, 0.4), 0.45)},
        dim=0.75, keys=[((1.75, 1.75, 0.0), 4600, WARM, 44)], pools=[((4.9, -1.5, 0.0), 1440), ((5.7, 3.4, 1.4), 1300)]),
    # ink and green lamp glass
    "newspaper_office": dict(
        lamp=(0.80, 0.98, 0.62),
        quiet={"boards": ((0.10, 0.105, 0.06), 0.55), "plaster": ((0.36, 0.41, 0.31), 0.5)},
        dim=0.95, keys=[((-4.0, 3.1, 0.0), 4940, WARM, 46)], pools=[((5.0, -0.6, 0.0), 1280), ((2.0, 1.9, 0.0), 1440)]),
    # steel blue
    "police_station": dict(
        lamp=(0.66, 0.85, 1.0),
        quiet={"planks": ((0.09, 0.135, 0.18), 0.7), "plaster": ((0.33, 0.41, 0.46), 0.55)},
        dim=0.75, keys=[((-2.45, 2.0, 0.6), 4940, WARM, 44)], pools=[((-2.75, -3.6, 0.0), 1120), ((-3.4, -1.3, 0.0), 1280)],
        runner=((-3.3, -4.4), (-2.2, -0.75), (0.018, 0.026, 0.045))),
    # honey
    "gilpatrick_lobby": dict(
        quiet={"checker": ((0.34, 0.25, 0.14), 0.4), "plaster": ((0.6, 0.45, 0.25), 0.45)},
        dim=0.80, keys=[((2.4, 1.7, 0.0), 4560, WARM, 46)], pools=[((5.0, -1.2, 0.0), 1120)]),
    # ivory and gold
    "pfister_hotel": dict(
        quiet={"floor": ((0.62, 0.55, 0.42), 0.45), "wallm": ((0.74, 0.66, 0.5), 0.5)},
        dim=0.75, keys=[((-4.4, 1.4, 0.0), 4940, GOLD, 44), ((3.2, 2.7, 0.0), 4180, CREAM, 44)], pools=[((4.9, -1.9, 0.0), 1120)]),
}


def quiet(m, tone, fac):
    """pull a busy paint toward one flat tone, after all its own textures"""
    nt, p, sock, src = dressing._base_socket(m)
    g = G.__new__(G)
    g.nt, g.x = nt, 0
    g.link(g.mix(fac, src, tone), sock)


def pool(name, at, e, col, deg, h=3.4, back=1.3):
    """a soft cone from above and a little in front, so faces are lit and not just hats"""
    L = bpy.data.lights.new(name, "SPOT")
    L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = e, col, math.radians(deg), 0.85, 0.25
    o = bpy.data.objects.new(name, L)
    o.location = Vector(at) + Vector((0.35, -back, h))
    o.rotation_euler = (Vector(at) + Vector((0, 0, 0.7)) - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def _font(bold=True):
    return bpy.data.fonts.load("C:/Windows/Fonts/" + ("georgiab.ttf" if bold else "georgia.ttf"), check_existing=True)


def sign(name, at, w, h, lines, c, board, ink, wall="n", rim=None, emit=0.25):
    """a flat board on a wall with painted lettering; lines = [(text, size, height above the board's middle, align)]"""
    x, y, z = at
    bm = kit.flat_mat(name + "_board", board, rough=0.85)
    im = kit.emission_mat(name + "_ink", ink, emit)
    n = Vector((0, -1, 0)) if wall == "n" else Vector((1, 0, 0))
    u = Vector((1, 0, 0)) if wall == "n" else Vector((0, 1, 0))
    def slab(nm, ww, hh, d0, d1, m):
        a, b = Vector(at) - u * ww / 2 + n * d0, Vector(at) + u * ww / 2 + n * d1
        kit.box_minmax(nm, (min(a.x, b.x), min(a.y, b.y), z - hh / 2), (max(a.x, b.x), max(a.y, b.y), z + hh / 2), c, m)
    if rim:
        slab(name + "_rim", w + 0.1, h + 0.1, 0.0, 0.03, kit.flat_mat(name + "_rim", rim, rough=0.6))
    slab(name, w, h, 0.0, 0.045, bm)
    rot = Matrix.Rotation(math.radians(90), 4, "X")
    if wall == "w":
        rot = Matrix.Rotation(math.radians(90), 4, "Z") @ rot
    for k, (txt, size, dz, al) in enumerate(lines):
        p = Vector(at) + n * 0.05 + Vector((0, 0, dz)) + (u * (-w / 2 + 0.1) if al == "LEFT" else Vector((0, 0, 0)))
        o = kit.text_label(f"{name}_t{k}", txt, size, Matrix.Translation(p) @ rot, im, c)
        o.data.font, o.data.extrude, o.data.align_x = _font(), 0.002, al


def signs(room, c, g):
    from gilpatrick_lobby import X0, Y1
    X, Y = X0 * g, Y1 * g
    if room == "police_station":       # FACT: the night of the shooting was a Monday
        sign("calendar", (X + 0.02, 2.7 * g, 2.35), 0.95, 1.1, [("OCTOBER", 0.17, 0.4, "CENTER"), ("14", 0.5, 0.03, "CENTER"), ("MONDAY 1912", 0.12, -0.42, "CENTER")],
             c, (0.78, 0.72, 0.58), (0.12, 0.02, 0.015), wall="w", rim=(0.05, 0.03, 0.02), emit=0.0)
    elif room == "newspaper_office":   # FACT: the four candidates, their parties and election day
        sign("slate", (4.5 * g, Y - 0.0, 2.75), 2.0, 1.35, [("PRESIDENT, NOV. 5", 0.17, 0.5, "CENTER"), ("TAFT  Republican", 0.15, 0.22, "LEFT"), ("WILSON  Democrat", 0.15, -0.02, "LEFT"),
             ("ROOSEVELT  Progressive", 0.15, -0.26, "LEFT"), ("DEBS  Socialist", 0.15, -0.5, "LEFT")], c, (0.012, 0.022, 0.018), (0.8, 0.8, 0.7), rim=(0.12, 0.07, 0.03), emit=0.7)
    elif room == "packing_house":      # REAL: the legend federal inspectors stamped on meat under the 1906 law
        sign("stencil", (X + 0.0, -1.0 * g, 3.1), 1.5, 0.9, [("U.S.", 0.22, 0.27, "CENTER"), ("INSPECTED", 0.21, 0.0, "CENTER"), ("AND PASSED", 0.19, -0.27, "CENTER")],
             c, (0.62, 0.6, 0.48), (0.16, 0.05, 0.22), wall="w", rim=(0.1, 0.06, 0.03), emit=0.1)
    elif room == "union_depot":        # REAL: George Baer was president of the Philadelphia and Reading, a coal railroad
        sign("letterboard", (-0.7 * g, -0.9 * g - 0.12, 0.6 + 2.0), 4.6, 0.22, [("PHILADELPHIA  AND  READING", 0.2, -0.005, "CENTER")], c, (0.07, 0.012, 0.01), (1.0, 0.62, 0.2), emit=1.2)
    elif room == "pfister_hotel":      # FACT: Taft and Sherman were the Republican ticket in 1912
        sign("banner", (0.0, 4.6 * g - 0.08, 3.42), 2.75, 0.75, [("TAFT AND SHERMAN", 0.23, 0.13, "CENTER"), ("REPUBLICAN 1912", 0.17, -0.2, "CENTER")], c, (0.8, 0.74, 0.6), (0.03, 0.05, 0.16), rim=(0.3, 0.03, 0.02), emit=0.1)


def finish(room, c, M, g=1.0):
    r = ROOMS[room]
    for k, (tone, fac) in r["quiet"].items():
        if k in M:
            quiet(M[k], tone, fac)
        else:
            print("[finish] no material", k, "in", room)
    for L in bpy.data.lights:
        L.energy *= r["dim"]
        if "lamp" in r and L.color[0] > L.color[2] and not any(w in L.name for w in ("stove", "fire", "desk", "candle")):      # the room's ordinary lamps take its colour; the key light stays warm
            L.color = [v * 0.3 + t * 0.7 for v, t in zip(L.color, r["lamp"])]
    up = lambda p: (p[0] * g, p[1] * g, p[2])
    for k, (at, e, col, deg) in enumerate(r["keys"]):
        pool(f"key{k}", up(at), e, col, deg)
    for k, (at, e) in enumerate(r["pools"]):
        pool(f"path{k}", up(at), e, WARM, 40)
    signs(room, c, g)
    if "runner" in r:
        (x0, y0), (x1, y1), col = r["runner"]
        for nm, pad, z, rgb in (("edge", 0.0, 0.008, tuple(v * 1.9 for v in col)), ("", 0.09, 0.011, col)):
            o = kit.box_minmax("runner_" + nm, (x0 * g + pad, y0 * g + pad, 0.0), (x1 * g - pad, y1 * g - pad, z), c, kit.flat_mat("runner" + nm, rgb, rough=0.95))
            o["walkable"] = True


def light_pass(out_dir, size=25):
    """the same view with everything painted matt white and no haze: just the light. Run after the beauty pass."""
    sc, vl = bpy.context.scene, bpy.context.view_layer
    clay = bpy.data.materials.new("clay")
    clay.use_nodes = True
    b = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.6, 0.6, 0.6, 1), 1.0
    old = (vl.material_override, sc.render.resolution_percentage, sc.render.filepath, sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure)
    fog = [o for o in bpy.data.objects if o.get("is_fog")]
    for o in fog:
        o.hide_render = True
    vl.material_override, sc.render.resolution_percentage, sc.render.filepath = clay, size, os.path.join(out_dir, "light.png")
    sc.view_settings.look, sc.view_settings.view_transform, sc.view_settings.exposure = "None", "Standard", 0.0
    bpy.ops.render.render(write_still=True)
    vl.material_override, sc.render.resolution_percentage, sc.render.filepath = old[:3]
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = old[3], old[4], old[5]
    for o in fog:
        o.hide_render = False
