"""Round 4: dress the look-dev set with free CC0 assets (assets_ext/, see
CREDITS.md), restyled to the painted look, plus posters, moss, dirt, litter.

External colour maps are never used raw: each one was simplified into
textures/painted_ext/ (downscaled, median-filtered, desaturated, warmed), and
imported props get matte roughness and softened normals.
"""
import math
import os
import random

import bpy
from mathutils import Vector

import blockout_kit as kit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EXT = os.path.join(ROOT, "assets_ext")
PAINTED = os.path.join(ROOT, "textures", "painted_ext")


def _img(name):
    return bpy.data.images.load(os.path.join(PAINTED, name + ".png"), check_existing=True)


# --------------------------------------------------------------------------
# texture mixing into our existing painted materials
# --------------------------------------------------------------------------

def _base_socket(mat):
    nt = mat.node_tree
    p = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    sock = p.inputs["Base Color"]
    src = sock.links[0].from_socket if sock.links else None
    return nt, p, sock, src


def _world_coords(nt, mapping, tile):
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    if mapping == "ground":
        nt.links.new(sep.outputs["X"], com.inputs["X"])
        nt.links.new(sep.outputs["Y"], com.inputs["Y"])
    else:
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(sep.outputs["X"], add.inputs[0])
        nt.links.new(sep.outputs["Y"], add.inputs[1])
        nt.links.new(add.outputs[0], com.inputs["X"])
        nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    nt.links.new(com.outputs[0], sc.inputs[0])
    sc.inputs["Scale"].default_value = 1.0 / tile
    return sc.outputs[0], sep


def tex_mix(mat, img, mapping="wall", tile=2.0, fac=0.6, blend="MIX", tint=(1, 1, 1)):
    nt, p, sock, src = _base_socket(mat)
    vec, _ = _world_coords(nt, mapping, tile)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = _img(img)
    nt.links.new(vec, t.inputs["Vector"])
    tn = nt.nodes.new("ShaderNodeMix")
    tn.data_type = "RGBA"
    tn.blend_type = "MULTIPLY"
    tn.inputs["Factor"].default_value = 1.0
    nt.links.new(t.outputs["Color"], tn.inputs["A"])
    tn.inputs["B"].default_value = (*tint, 1)
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = blend
    mx.inputs["Factor"].default_value = fac
    if src is not None:
        nt.links.new(src, mx.inputs["A"])
    else:
        mx.inputs["A"].default_value = sock.default_value
    nt.links.new(tn.outputs["Result"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], sock)


def moss_and_dirt(mat, moss=0.0, dirt=0.0, dirt_h=1.0):
    """Moss on up-facing surfaces (noise-masked), dirt creeping up from the ground."""
    nt, p, sock, src = _base_socket(mat)
    cur = src
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    def noise(scale):
        n = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 2.0
        return n.outputs["Fac"] if "Fac" in n.outputs else n.outputs["Factor"]

    def maprange(v, a, b, c, d):
        m = nt.nodes.new("ShaderNodeMapRange")
        m.clamp = True
        nt.links.new(v, m.inputs["Value"])
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = a, b
        m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = c, d
        return m.outputs["Result"]

    def mul(a, b):
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = "MULTIPLY"
        nt.links.new(a, m.inputs[0])
        if isinstance(b, float):
            m.inputs[1].default_value = b
        else:
            nt.links.new(b, m.inputs[1])
        return m.outputs[0]

    def mixc(f, a, rgb, blend="MIX"):
        m = nt.nodes.new("ShaderNodeMix")
        m.data_type = "RGBA"
        m.blend_type = blend
        nt.links.new(f, m.inputs["Factor"])
        nt.links.new(a, m.inputs["A"])
        m.inputs["B"].default_value = (*rgb, 1)
        return m.outputs["Result"]

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    if moss:
        up = maprange(sep.outputs["Z"], 0.5, 0.9, 0.0, 1.0)
        m = mul(up, maprange(noise(1.3), 0.45, 0.6, 0.0, moss))
        cur = mixc(m, cur, (0.075, 0.10, 0.035))
    if dirt:
        pz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], pz.inputs[0])
        d = mul(maprange(pz.outputs["Z"], 0.1, dirt_h, 1.0, 0.0), maprange(noise(2.5), 0.3, 0.7, 0.4, 1.0))
        cur = mixc(mul(d, dirt), cur, (0.35, 0.3, 0.27), "MULTIPLY")
    nt.links.new(cur, sock)


ROUND = 4


def texture_set(M):
    if ROUND >= 5:   # brick only as a soft value pattern, back toward round 3
        tex_mix(M["brick"], "Bricks097", "wall", 2.0, 0.3, "SOFT_LIGHT", (1.0, 1.0, 1.0))
    else:
        tex_mix(M["brick"], "Bricks097", "wall", 2.0, 0.55, "MIX", (0.75, 0.62, 0.55))
    tex_mix(M["cobble"], "PavingStones046", "ground", 1.6, 0.7, "MIX", (0.42, 0.42, 0.46))
    tex_mix(M["stone"], "Plaster001", "wall", 1.5, 0.45, "MULTIPLY", (1.0, 0.96, 0.9))
    tex_mix(M["wood"], "Planks037A", "wall", 1.2, 0.6, "MIX", (1.1, 0.95, 0.8))
    tex_mix(M["wood_dark"], "Planks037A", "wall", 1.2, 0.6, "MIX", (0.55, 0.48, 0.42))
    tex_mix(M["teal"], "PaintedWood007C", "wall", 1.0, 0.5, "MULTIPLY", (0.8, 1.0, 0.95))
    tex_mix(M["flags"], "Plaster001", "ground", 2.0, 0.35, "MULTIPLY", (1, 1, 1))
    moss_and_dirt(M["brick"], moss=0.0, dirt=0.75, dirt_h=1.3)
    moss_and_dirt(M["stone"], moss=0.5)
    moss_and_dirt(M["roof"], moss=0.3)


# --------------------------------------------------------------------------
# imported CC0 props
# --------------------------------------------------------------------------

def _restyle(objs):
    for o in objs:
        if o.type != "MESH":
            continue
        safe = []
        for slot in o.material_slots:
            m = slot.material
            if m is None or m.name in safe:
                continue
            safe.append(m.name)
            p = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            if p is None:
                continue
            for n in m.node_tree.nodes:
                if n.bl_idname == "ShaderNodeTexImage" and n.image:
                    base = os.path.splitext(os.path.basename(n.image.filepath))[0]
                    key = base.replace("_diff_1k", "")
                    if os.path.exists(os.path.join(PAINTED, key + ".png")):
                        n.image = _img(key)
            r = p.inputs["Roughness"]
            for l in list(r.links):
                m.node_tree.links.remove(l)
            r.default_value = 0.78
            for n in m.node_tree.nodes:
                if n.bl_idname == "ShaderNodeNormalMap":
                    n.inputs["Strength"].default_value = 0.35


def prop(pid, loc, rot_deg=0.0, coll=None, scale=1.0):
    path = os.path.join(EXT, "polyhaven", pid, f"{pid}_1k.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None or o.parent not in new]
    for r in roots:
        r.location = Vector(loc)
        r.rotation_mode = "XYZ"   # glTF imports use quaternions
        r.rotation_euler = (0, 0, math.radians(rot_deg))
        r.scale = (scale,) * 3
    if coll is not None:
        for o in new:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    _restyle(new)
    return new


def dress_props(coll):
    S = 0.15   # sidewalk top
    if ROUND >= 5:   # imported crates + barrel replace our hand-built stack by the door
        for o in [o for o in bpy.data.objects if o.name.startswith(("crate", "barrel", "hoop"))]:
            bpy.data.objects.remove(o)
        prop("wooden_crate_01", (-0.95, 1.25, S), 6, coll)
        prop("wooden_crate_01", (-0.2, 1.35, S), -10, coll)
        prop("wooden_crate_01", (-0.6, 1.3, S + 0.36), 22, coll)
        prop("wine_barrel_01", (-1.65, 1.4, S), 0, coll)
    prop("painted_wooden_bench", (4.6, 1.55, S), 0, coll)
    prop("vintage_suitcase", (5.0, 1.62, S + 0.46), 8, coll)
    prop("wine_barrel_01", (-2.05, 1.45, S), 30, coll)
    prop("wooden_crate_02", (-3.6, 1.45, S), -12, coll)
    prop("wooden_crate_01", (-3.55, 1.45, S + 0.47), 18, coll)
    prop("wicker_basket_01", (-3.3, 1.35, S + 0.82), 40, coll)
    prop("wine_bottles_01", (-2.7, 1.75, S), 0, coll)
    prop("wooden_bucket_01", (2.45, 1.75, S), 0, coll)
    prop("Lantern_01", (1.95, 1.62, 0.6), 25, coll)
    # roof: a couple of things near the skylight, so it reads as used
    prop("wooden_crate_02", (6.2, 4.3, 8.3), 25, coll)
    prop("wooden_bucket_01", (7.0, 4.0, 8.3), 0, coll)


# --------------------------------------------------------------------------
# posters, litter, clothesline
# --------------------------------------------------------------------------

def _paper_mat(name, rgb):
    return kit.flat_mat(name, rgb, rough=0.9)


def poster(coll, x, z, w, h, lines, band, rot=0.0, seed=0):
    """Flat paper on the wall (wall face y = 2.0), coloured band + lettering."""
    Y = 1.985
    paper = _paper_mat(f"P_paper_{seed}", (0.24, 0.205, 0.15))
    o = kit.box_minmax(f"poster_{seed}", (x - w / 2, Y - 0.004, z), (x + w / 2, Y, z + h), coll, paper)
    o.rotation_euler.y = math.radians(rot)
    bandm = _paper_mat(f"P_band_{seed}", band)
    kit.box_minmax(f"poster_band_{seed}", (x - w / 2 + 0.04, Y - 0.006, z + h * 0.68),
                   (x + w / 2 - 0.04, Y - 0.004, z + h - 0.05), coll, bandm)
    font = bpy.data.fonts.load("C:/Windows/Fonts/georgiab.ttf", check_existing=True)
    ink = _paper_mat("P_ink", (0.05, 0.03, 0.025))
    for k, (txt, size, light) in enumerate(lines):
        cu = bpy.data.curves.new(f"ptxt_{seed}_{k}", "FONT")
        cu.body = txt
        cu.font = font
        cu.size = size
        cu.align_x = "CENTER"
        t = bpy.data.objects.new(cu.name, cu)
        t.location = (x, Y - 0.008, z + h * (0.74 if k == 0 else 0.5 - 0.17 * (k - 1)))
        t.rotation_euler.x = math.radians(90)
        cu.materials.append(_paper_mat("P_cream", (0.3, 0.26, 0.19)) if light else ink)
        coll.objects.link(t)


def image_card(coll, name, img, x, z, w, h, y=1.985, rot=0.0, depth=0.004, emit=0.0):
    """Flat card on the wall face carrying a lettered image (textures/posters)."""
    mat = bpy.data.materials.new("PI_" + name)
    nt = mat.node_tree
    p = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(ROOT, "textures", "posters", img), check_existing=True)
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.85
    o = kit.box_minmax("card_" + name, (x - w / 2, y - depth, z), (x + w / 2, y, z + h), coll, mat)
    # project the image onto the front face: box UVs from the bmesh cube are unreliable, so map in object space
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], com.inputs["X"])
    nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    nt.links.new(com.outputs[0], t.inputs["Vector"])
    o.rotation_euler.y = math.radians(rot)
    return o


def posters_r5(coll):
    image_card(coll, "moose", "poster_moose.png", -2.5, 1.2, 0.72, 1.08, rot=1.5)
    image_card(coll, "rally", "poster_rally.png", 7.5, 1.25, 0.66, 0.99, rot=-2.0)
    image_card(coll, "wanted", "poster_wanted.png", -7.5, 1.2, 0.66, 0.99, rot=2.5)
    image_card(coll, "theater", "poster_theater.png", -2.4, 2.38, 0.42, 0.63, rot=-4.0)
    image_card(coll, "sign", "sign_hotel.png", 1.25, 4.16, 1.6, 0.4, y=1.86, depth=0.05)


def posters(coll):
    if ROUND >= 5:
        return posters_r5(coll)
    poster(coll, -2.5, 1.25, 0.75, 1.05, [("BULL MOOSE", 0.1, True), ("ROOSEVELT", 0.12, False),
                                          ("& JOHNSON", 0.08, False), ("1912", 0.13, False)], (0.32, 0.06, 0.04), 1.5, 1)
    poster(coll, 7.5, 1.3, 0.7, 0.95, [("TONIGHT", 0.09, True), ("RALLY", 0.15, False),
                                       ("ARMORY HALL", 0.07, False)], (0.06, 0.12, 0.12), -2.0, 2)
    poster(coll, -7.5, 1.2, 0.72, 1.0, [("WANTED", 0.11, True), ("INFORMATION", 0.07, False),
                                        ("$50 REWARD", 0.09, False)], (0.2, 0.14, 0.05), 3.0, 3)
    # an older, half torn-off one beside the first
    poster(coll, -2.35, 2.42, 0.38, 0.45, [("SALE", 0.07, True)], (0.25, 0.2, 0.1), -6.0, 4)


def litter(coll, rng):
    paper = _paper_mat("P_litter", (0.36, 0.32, 0.24))
    for i in range(14):
        x = rng.uniform(-9, 9)
        y = rng.choice([rng.uniform(-0.6, -0.05), rng.uniform(0.35, 1.0)])
        z = 0.152 if y > 0.26 else 0.004
        s = rng.uniform(0.12, 0.28)
        o = kit.box(f"litter_{i}", (s, s * 0.7, 0.004), coll, paper, center=(0, 0, 0))
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, rng.uniform(0, math.pi))
    leaf = _paper_mat("P_leaf", (0.17, 0.09, 0.03))
    for i in range(30):
        o = kit.box(f"leaf_{i}", (0.07, 0.04, 0.003), coll, leaf)
        o.location = (rng.uniform(-9, 9), rng.uniform(-0.25, 0.25), 0.003)
        o.rotation_euler.z = rng.uniform(0, math.pi)


def clothesline(coll, M):
    if ROUND >= 5:   # runs front-to-back over the roof, inside the game frame
        X, ys = 4.3, (3.0, 6.2)
        for y in ys:
            kit.box_minmax(f"cl_pole_{y}", (X - 0.03, y - 0.03, 8.3), (X + 0.03, y + 0.03, 9.8), coll, M["wood_dark"])
        kit.box_minmax("cl_line", (X - 0.005, ys[0], 9.7), (X + 0.005, ys[1], 9.71), coll, M["iron"])
        for i, (rgb, y, h) in enumerate([((0.38, 0.33, 0.25), 3.6, 0.6), ((0.12, 0.17, 0.2), 4.5, 0.75),
                                          ((0.36, 0.12, 0.08), 5.4, 0.5)]):
            kit.box_minmax(f"cloth_{i}", (X - 0.01, y - 0.3, 9.7 - h), (X + 0.01, y + 0.3, 9.7), coll,
                           _paper_mat(f"P_cloth_{i}", rgb))
        return
    for x in (-8.0, -4.0):
        kit.box_minmax(f"cl_pole_{x}", (x - 0.03, 6.0 - 0.03, 8.3), (x + 0.03, 6.0 + 0.03, 10.0), coll, M["wood_dark"])
    kit.box_minmax("cl_line", (-8.0, 5.995, 9.9), (-4.0, 6.005, 9.91), coll, M["iron"])
    cloths = [((0.38, 0.33, 0.25), -7.3, 0.6), ((0.12, 0.17, 0.2), -6.4, 0.75), ((0.36, 0.12, 0.08), -5.4, 0.5)]
    for i, (rgb, x, h) in enumerate(cloths):
        kit.box_minmax(f"cloth_{i}", (x - 0.3, 5.99, 9.9 - h), (x + 0.3, 6.01, 9.9), coll,
                       _paper_mat(f"P_cloth_{i}", rgb))


def hdri_fill(strength=0.06):
    """Night HDRI (Poly Haven, CC0) for reflections in the puddles and glass,
    tinted toward our teal and added to the flat sky colour."""
    w = bpy.context.scene.world
    nt = w.node_tree
    bg = nt.nodes["Background"]
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputWorld")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(EXT, "polyhaven", "cobblestone_street_night",
                                                  "cobblestone_street_night_1k.hdr"), check_existing=True)
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    nt.links.new(env.outputs["Color"], tint.inputs["A"])
    tint.inputs["B"].default_value = (0.6, 0.85, 0.95, 1)
    bg2 = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(tint.outputs["Result"], bg2.inputs["Color"])
    bg2.inputs["Strength"].default_value = strength
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(bg.outputs["Background"], add.inputs[0])
    nt.links.new(bg2.outputs["Background"], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])


def dress(M, coll):
    rng = random.Random(4)
    texture_set(M)
    dc = kit.get_collection("Dressing")
    dress_props(dc)
    posters(dc)
    litter(dc, rng)
    clothesline(dc, M)
    hdri_fill()
