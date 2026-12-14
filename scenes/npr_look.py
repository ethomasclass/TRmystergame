"""'Painted' look for Bull Moose Case locations (Hades / Stone of Madness feel).

Applied on top of a location built by blockout_kit, before rendering:

  1. toonify_materials  every Principled material becomes banded toon light:
                        Diffuse -> Shader to RGB -> colour ramp (deep violet
                        shadow / cool moonlight / warm lamplight / hot) x the
                        painted base colour, plus its own glow (emission).
  2. add_fill_lights    a weak cool fill so the shadow side isn't black, and a
                        warm back-rim sun that catches roofs and top edges.
  3. add_ink            Grease Pencil Line Art: thick warm-brown contours,
                        thinner creases / material borders, wobbled by noise.
  4. add_accents        procedural hand-drawn strokes: hatching on the shadow
                        side of buildings, brick hints, cracks in the flags.
  5. setup_compositor   Kuwahara brush patches, bloom on lamps and windows,
                        colour grade (violet shadows, warm highlights), paper
                        grain.

Everything is driven by LOOK (override per location with loc["npr"]).
Data passes (depth, walkmask) switch the compositor off and hide the ink,
so they stay identical to the plain renders.
"""

import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import blockout_kit as kit
from painted_materials import G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOOK = {
    # light amount (white diffuse, linear) -> colour multiplier on the base colour
    "bands": [(0.0, (0.13, 0.10, 0.30)),    # deep shadow: violet
              (0.03, (0.30, 0.32, 0.58)),   # moonlight: cool blue
              (0.12, (0.80, 0.68, 0.52)),   # lamplight: warm
              (0.45, (1.0, 0.90, 0.75))],   # hot spot by the lamps
    "light_hue": 0.55,            # how much of the lights' own colour survives the bands
    "band_interp": "CONSTANT",
    "band_gain": 1.3,
    "keep_pbr": ["M_water", "M_car_glass"],  # stay glossy (reflections)
    "window_glow": ((1.0, 0.36, 0.06), 1.5),
    "door_glow": ((1.0, 0.38, 0.08), 1.1),
    "water": {"rgb": (0.035, 0.04, 0.06), "emit": (0.05, 0.06, 0.11), "rough": 0.04},
    "fill": {"rgb": (0.45, 0.5, 1.0), "energy": 0.12, "rot": (60, 0, 135)},
    "rim": {"rgb": (1.0, 0.75, 0.45), "energy": 0.25, "rot": (115, 0, 200)},
    "ink": (0.065, 0.035, 0.02),
    "contour_radius": 0.032,     # ~3 px at 1080p in this camera
    "detail_radius": 0.018,
    "ink_depth_offset": 0.3,     # pull lines toward the camera so surfaces don't hide them
    "detail_opacity": 0.75,
    "noise": {"factor": 0.35, "factor_thickness": 0.45, "noise_scale": 0.5},
    "accents": True,
    "kuwahara": {"size": 5, "uniformity": 4, "sharpness": 0.6, "eccentricity": 0.6},
    "bloom": {"threshold": 0.8, "strength": 0.55, "size": 0.7},
    "grade": {"lift": (1.0, 0.985, 1.04), "gamma": (1.0, 0.99, 1.02), "gain": (1.08, 1.0, 0.88)},
    "grain": 0.16,
    "view_transform": "Standard",
}


# --------------------------------------------------------------------------
# 1. toon materials
# --------------------------------------------------------------------------

def _source(sock):
    return sock.links[0].from_socket if sock.is_linked else None


def stencil_color(g, st, orig):
    """Flow-painted tile on world coords, scaled to st["tile"] metres, times AO."""
    vec, z, geo = g.coords(st["coords"])
    sc = g.node("ShaderNodeVectorMath", operation="SCALE")
    g.link(vec, sc.inputs[0])
    G.i(sc, "Scale").default_value = 1.0 / st["tile"]
    tex = g.node("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(ROOT, "textures", "painted", st["image"]), check_existing=True)
    tex.interpolation = "Cubic"
    g.link(sc.outputs[0], g.i(tex, "Vector"))
    col = g.mix(1.0, g.o(tex, "Color"), st.get("tint", (1.0, 1.0, 1.0)), "MULTIPLY")
    if st.get("grime_h"):
        gr = g.maprange(z, 0.0, st["grime_h"], 0.6, 1.0)
        col = g.mix(1.0, col, g.gray(gr), "MULTIPLY")
    if st.get("fade_top"):   # upper floors sink into the night, like a painted backdrop
        z0, z1, lo = st["fade_top"]
        fd = g.maprange(z, z0, z1, 1.0, lo)
        col = g.mix(1.0, col, g.gray(fd), "MULTIPLY")
    if st.get("keep_up") and not isinstance(orig, tuple):   # roofs keep their tar colour
        nz = g.node("ShaderNodeSeparateXYZ")
        g.link(g.o(geo, "Normal"), g.i(nz, "Vector"))
        up = g.math("GREATER_THAN", g.o(nz, "Z"), 0.5)
        col = g.mix(up, col, orig)
    return col


def toonify_material(mat, cfg):
    nt = mat.node_tree
    p = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    if p is None or out is None:
        return False
    base = _source(p.inputs["Base Color"]) or tuple(p.inputs["Base Color"].default_value[:3])
    normal = _source(p.inputs["Normal"])
    st = (cfg.get("stencils") or {}).get(mat.name)
    if st:   # v3: hand-painted Flow stencil replaces the procedural pattern
        g0 = G.__new__(G)
        g0.nt, g0.x = nt, 1000
        base = stencil_color(g0, st, base)
        normal = None
    ec = p.inputs["Emission Color"].default_value
    es = p.inputs["Emission Strength"].default_value

    g = G.__new__(G)
    g.nt, g.x = nt, 1400
    light = g.node("ShaderNodeBsdfDiffuse")
    g.i(light, "Color").default_value = (1, 1, 1, 1)
    if normal is not None:
        g.link(normal, g.i(light, "Normal"))
    s2r = g.node("ShaderNodeShaderToRGB")
    g.link(g.o(light, "BSDF"), g.i(s2r, "Shader"))
    bw = g.node("ShaderNodeRGBToBW")
    g.link(g.o(s2r, "Color"), bw.inputs[0])
    ramp = g.ramp(bw.outputs[0], cfg["bands"])        # output socket
    ramp.node.color_ramp.interpolation = cfg["band_interp"]
    lum = g.math("MAXIMUM", bw.outputs[0], 0.002)
    hue = g.mix(1.0, g.o(s2r, "Color"), g.gray(lum), "DIVIDE")   # light colour, unit brightness
    hue = g.mix(cfg["light_hue"], (1.0, 1.0, 1.0), hue)
    col = g.mix(1.0, base, ramp, "MULTIPLY")
    col = g.mix(1.0, col, hue, "MULTIPLY")
    cav = cfg.get("cavity")
    if cav:   # v3: crevices as flat dark ink-like shapes
        ao = g.node("ShaderNodeAmbientOcclusion")
        g.i(ao, "Distance").default_value = cav["dist"]
        shape = g.ramp(g.o(ao, "AO"), [(0.0, cav["rgb"]), (cav["cut"], (1.0, 1.0, 1.0))])
        shape.node.color_ramp.interpolation = "CONSTANT"
        col = g.mix(1.0, col, shape, "MULTIPLY")
    wet = (cfg.get("wet") or {}).get(mat.name)
    if wet:   # v3: wet stone: lamp highlights and window reflections on top of the bands
        gl = g.node("ShaderNodeBsdfGlossy")
        g.i(gl, "Roughness").default_value = wet["rough"]
        s2 = g.node("ShaderNodeShaderToRGB")
        g.link(g.o(gl, "BSDF"), g.i(s2, "Shader"))
        refl = g.mix(1.0, g.o(s2, "Color"), g.gray(wet["amount"]), "MULTIPLY")
        col = g.mix(1.0, col, refl, "ADD")
    if es > 0:
        k = es / cfg["band_gain"]
        col = g.mix(1.0, col, (ec[0] * k, ec[1] * k, ec[2] * k), "ADD")
    em = g.node("ShaderNodeEmission")
    g.link(col, g.i(em, "Color"))
    g.i(em, "Strength").default_value = cfg["band_gain"]
    for l in list(out.inputs["Surface"].links):
        nt.links.remove(l)
    g.link(g.o(em, "Emission"), out.inputs["Surface"])
    return True


def _set_principled(mat, rgb=None, emit=None, strength=None, rough=None):
    p = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if p is None:
        return
    if rgb is not None and not p.inputs["Base Color"].is_linked:
        p.inputs["Base Color"].default_value = (*rgb, 1)
    if emit is not None:
        p.inputs["Emission Color"].default_value = (*emit, 1)
    if strength is not None:
        p.inputs["Emission Strength"].default_value = strength
    if rough is not None:
        p.inputs["Roughness"].default_value = rough


def toonify_materials(cfg):
    m = bpy.data.materials
    if "M_window_lit" in m:
        _set_principled(m["M_window_lit"], emit=cfg["window_glow"][0], strength=cfg["window_glow"][1])
    if "M_door" in m:
        _set_principled(m["M_door"], emit=cfg["door_glow"][0], strength=cfg["door_glow"][1])
    if "M_water" in m:
        w = cfg["water"]
        _set_principled(m["M_water"], rgb=w["rgb"], emit=w["emit"], strength=1.0, rough=w["rough"])
    n = 0
    for mat in list(m):
        if mat.is_grease_pencil or not mat.node_tree or mat.name in cfg["keep_pbr"]:
            continue
        if mat.name.startswith("PASS_"):
            continue
        n += toonify_material(mat, cfg)
    return n



# --------------------------------------------------------------------------
# 2. extra lights
# --------------------------------------------------------------------------

def add_fill_lights(cfg):
    for key in ("fill", "rim"):
        c = cfg[key]
        ld = bpy.data.lights.new(f"NPR_{key}", "SUN")
        ld.energy = c["energy"]
        ld.color = c["rgb"]
        ld.angle = math.radians(5)
        o = bpy.data.objects.new(f"NPR_{key}", ld)
        o.rotation_euler = [math.radians(a) for a in c["rot"]]
        bpy.context.scene.collection.objects.link(o)


# --------------------------------------------------------------------------
# 3. ink lines (Grease Pencil Line Art)
# --------------------------------------------------------------------------

def ink_material(cfg, name="NPR_ink", opacity=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not mat.is_grease_pencil:
        bpy.data.materials.create_gpencil_data(mat)
    mat.grease_pencil.color = (*cfg["ink"], opacity)
    mat.grease_pencil.show_fill = False
    return mat


def add_ink(cfg):
    scene = bpy.context.scene
    gp = bpy.data.grease_pencils.new("NPR_Ink")
    ob = bpy.data.objects.new("NPR_Ink", gp)
    scene.collection.objects.link(ob)
    ink = ink_material(cfg)
    gp.materials.append(ink)
    for lname in ("contour", "detail", "accents"):
        lay = gp.layers.new(lname)
        lay.frames.new(scene.frame_current)
    # things that must not get outlines
    for o in bpy.data.objects:
        if o.get("is_fog") or o.name == "street" or o.name.startswith("lot_"):
            o.lineart.usage = "EXCLUDE"
    la = ob.modifiers.new("contour", "LINEART")
    la.source_type = "SCENE"
    for k, v in dict(use_contour=True, use_crease=False, use_material=False, use_intersection=False,
                     use_loose=False, use_edge_mark=False).items():
        setattr(la, k, v)
    la.target_layer = "contour"
    la.target_material = ink
    la.radius = cfg["contour_radius"]
    la.stroke_depth_offset = cfg["ink_depth_offset"]
    lb = ob.modifiers.new("detail", "LINEART")
    lb.source_type = "SCENE"
    for k, v in dict(use_contour=False, use_crease=True, use_material=True, use_intersection=True,
                     use_loose=False, use_edge_mark=False).items():
        setattr(lb, k, v)
    lb.target_layer = "detail"
    lb.target_material = ink
    lb.radius = cfg["detail_radius"]
    lb.stroke_depth_offset = cfg["ink_depth_offset"]
    lb.opacity = cfg["detail_opacity"]
    nz = ob.modifiers.new("wobble", "GREASE_PENCIL_NOISE")
    for k, v in cfg["noise"].items():
        setattr(nz, k, v)
    if cfg.get("ink_hand"):
        hand_ink(ob, (la, lb), cfg["ink_hand"])
    return ob


def hand_ink(ob, linearts, h):
    """v3: make Line Art strokes read as drawn: split at corners, overshoot or stop
    short at random, taper both ends."""
    for la in linearts:
        for k, v in (("split_angle", math.radians(h["split_deg"])), ("use_crease_on_smooth", False)):
            try:
                setattr(la, k, v)
            except Exception:
                pass
        try:
            la.crease_threshold = math.radians(h.get("crease_deg", 120))
        except Exception:
            pass
    ln = ob.modifiers.new("overshoot", "GREASE_PENCIL_LENGTH")
    ln.start_factor = ln.end_factor = h["overshoot"]
    ln.use_random = True
    ln.random_start_factor = ln.random_end_factor = h["random"]
    ln.seed = 1912
    th = ob.modifiers.new("taper", "GREASE_PENCIL_THICKNESS")
    th.use_custom_curve = True
    th.use_uniform_thickness = False
    th.thickness_factor = 1.0
    try:
        c = th.custom_curve
        pts = c.curves[0].points
        while len(pts) < 3:
            pts.new(0.5, 1.0)
        for pt, (x, y) in zip(pts, ((0.0, h["taper"]), (0.5, 1.0), (1.0, h["taper"]))):
            pt.location = (x, y)
        c.update()
    except Exception as e:
        print("[npr] taper curve skipped:", e)


# --------------------------------------------------------------------------
# 4. hand-drawn accents (procedural Grease Pencil strokes)
# --------------------------------------------------------------------------

def _strokes(gp_ob, layer, polylines, radius, opacity):
    lay = gp_ob.data.layers[layer]
    d = lay.frames[0].drawing
    start = len(d.strokes)
    d.add_strokes([len(p) for p in polylines])
    for s_i, pts in enumerate(polylines):
        st = d.strokes[start + s_i]
        for p_i, co in enumerate(pts):
            pt = st.points[p_i]
            pt.position = co
            pt.radius = radius * (0.7 + 0.6 * math.sin(math.pi * p_i / max(len(pts) - 1, 1)))
            pt.opacity = opacity


def add_accents(loc, gp_ob, rng):
    lines_hatch, lines_brick, lines_crack = [], [], []
    for b in loc["buildings"]:
        x0, y0 = b["origin"]
        sx, sy, sz = b["size"]
        floor_h = sz / b.get("floors", 1)
        # hatching on the +X (shadow) face: clusters of short diagonal strokes
        x = x0 + sx + 0.06
        for _ in range(int(sy * 1.2)):
            cy, cz = rng.uniform(y0 + 0.4, y0 + sy - 0.4), rng.uniform(0.4, min(sz, 7.0))
            n, L = rng.randint(4, 7), rng.uniform(0.35, 0.6)
            for k in range(n):
                oy = cy + k * 0.07
                lines_hatch.append([(x, oy, cz), (x, oy + L * 0.6, cz + L)])
        # brick hints on the -Y face, between window columns
        win = b.get("windows", {}).get("-Y")
        if win:
            cols, margin = win["cols"], win.get("margin", 1.2)
            step = (sx - 2 * margin) / max(cols - 1, 1)
            y = y0 - 0.06
            for _ in range(int(sx * 0.9)):
                c = rng.randint(0, cols - 2)
                u = margin + (c + 0.5) * step + rng.uniform(-0.3, 0.3)
                fl = rng.randrange(b.get("floors", 1))
                zb = fl * floor_h + rng.uniform(0.6, floor_h - 0.6)
                for r in range(rng.randint(2, 3)):
                    bx = x0 + u + (0.115 if r % 2 else 0) + rng.uniform(-0.02, 0.02)
                    bz = zb + r * 0.085
                    w = 0.22
                    lines_brick.append([(bx, y, bz), (bx + w, y, bz), (bx + w, y, bz + 0.07)])
    # cracks in the sidewalk flags
    for s in loc["ground"]["sidewalks"]:
        (sx0, sy0), (sx1, sy1) = s["rect"]
        area = (min(sx1, 6) - max(sx0, -24)) * (sy1 - sy0)
        if area <= 0:
            continue
        for _ in range(int(area / 6)):
            x, y = rng.uniform(max(sx0, -24), min(sx1, 6)), rng.uniform(sy0 + 0.4, sy1 - 0.4)
            pts, a = [], rng.uniform(0, math.tau)
            for k in range(rng.randint(3, 6)):
                pts.append((x, y, 0.23))
                a += rng.uniform(-0.9, 0.9)
                L = rng.uniform(0.08, 0.2)
                x, y = x + math.cos(a) * L, y + math.sin(a) * L
            lines_crack.append(pts)
    _strokes(gp_ob, "accents", lines_hatch, 0.012, 0.32)
    _strokes(gp_ob, "accents", lines_brick, 0.009, 0.35)
    _strokes(gp_ob, "accents", lines_crack, 0.010, 0.6)
    return len(lines_hatch), len(lines_brick), len(lines_crack)


# --------------------------------------------------------------------------
# 5. compositor
# --------------------------------------------------------------------------

def paper_grain(w, h, path):
    """Neutral-grey paper texture (mean 0.5) for an Overlay blend; cached."""
    if os.path.exists(path):
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = "Non-Color"
        return img
    rs = np.random.RandomState(1912)

    def blur(a, r):
        k = 2 * r + 1
        c = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode="wrap"), axis=0)
        a = (c[k:] - c[:-k]) / k
        c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), mode="wrap"), axis=1)
        return (c[:, k:] - c[:, :-k]) / k
    fine = rs.standard_normal((h, w))
    fibre = blur(rs.standard_normal((h, w)), 3)
    cloud = blur(rs.standard_normal((h, w)), 40)
    v = 0.5 + 0.035 * fine + 0.25 * fibre + 1.6 * cloud
    v = np.clip(v, 0, 1).astype(np.float32)
    rgba = np.dstack([v, v, v, np.ones_like(v)])
    img = bpy.data.images.new("paper_grain", w, h, float_buffer=False)
    img.pixels.foreach_set(rgba[::-1].ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.colorspace_settings.name = "Non-Color"
    return img


def setup_compositor(cfg):
    scene = bpy.context.scene
    ng = bpy.data.node_groups.new("NPR_Comp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N = ng.nodes
    x = [0]

    def node(t):
        n = N.new(t)
        n.location = (x[0], 0)
        x[0] += 220
        return n
    rl = node("CompositorNodeRLayers")
    cur = rl.outputs["Image"]
    k = cfg["kuwahara"]
    if k:
        kw = node("CompositorNodeKuwahara")
        kw.inputs["Type"].default_value = "Anisotropic"
        kw.inputs["Size"].default_value = k["size"]
        kw.inputs["Uniformity"].default_value = k["uniformity"]
        kw.inputs["Sharpness"].default_value = k["sharpness"]
        kw.inputs["Eccentricity"].default_value = k["eccentricity"]
        ng.links.new(cur, kw.inputs["Image"])
        cur = kw.outputs["Image"]
    br = cfg.get("brush")
    if br:   # v3: oil-paint stroke relief from a Flow brush texture
        im = node("CompositorNodeImage")
        im.image = bpy.data.images.load(os.path.join(ROOT, "textures", "painted", br["image"]), check_existing=True)
        im.image.colorspace_settings.name = "Non-Color"
        mx = node("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "SOFT_LIGHT"
        G.i(mx, "Factor").default_value = br["amount"]
        ng.links.new(cur, G.i(mx, "A"))
        ng.links.new(im.outputs["Image"], G.i(mx, "B"))
        cur = G.o(mx, "Result")
    if cfg.get("saturation", 1.0) != 1.0:
        hs = node("CompositorNodeHueSat")
        ng.links.new(cur, hs.inputs["Image"])
        hs.inputs["Saturation"].default_value = cfg["saturation"]
        cur = hs.outputs["Image"]
    b = cfg["bloom"]
    if b:
        gl = node("CompositorNodeGlare")
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = b["threshold"]
        gl.inputs["Strength"].default_value = b["strength"]
        gl.inputs["Size"].default_value = b["size"]
        ng.links.new(cur, gl.inputs["Image"])
        cur = gl.outputs["Image"]
    gr = cfg["grade"]
    if gr:
        cb = node("CompositorNodeColorBalance")
        cols = [s for s in cb.inputs if s.bl_idname == "NodeSocketColor"]
        named = {s.name: s for s in cols}
        named["Lift"].default_value = (*gr["lift"], 1)
        named["Gamma"].default_value = (*gr["gamma"], 1)
        named["Gain"].default_value = (*gr["gain"], 1)
        ng.links.new(cur, cb.inputs["Image"])
        cur = cb.outputs["Image"]
    if cfg["grain"]:
        W, H = scene.render.resolution_x, scene.render.resolution_y
        im = node("CompositorNodeImage")
        im.image = paper_grain(W, H, os.path.join(ROOT, "textures", f"paper_grain_{W}x{H}.png"))
        mx = node("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "OVERLAY"
        G.i(mx, "Factor").default_value = cfg["grain"]
        ng.links.new(cur, G.i(mx, "A"))
        ng.links.new(im.outputs["Image"], G.i(mx, "B"))
        cur = G.o(mx, "Result")
    go = node("NodeGroupOutput")
    ng.links.new(cur, go.inputs[0])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
    return ng


# --------------------------------------------------------------------------
# all together
# --------------------------------------------------------------------------

# pass 3: Hades ink + Disco Elysium oil paint (style frames in flow/in/style_*.png)
V3 = {
    "bands": [(0.0, (0.10, 0.10, 0.17)),    # hard shadow: violet-slate
              (0.035, (0.30, 0.33, 0.45)),  # moonlight: slate blue
              (0.13, (0.95, 0.76, 0.48)),   # gaslight: ochre
              (0.5, (1.15, 0.97, 0.68))],   # hot pool under the lamps
    "light_hue": 0.5,
    "band_gain": 1.3,
    "window_glow": ((1.0, 0.30, 0.05), 1.35),
    "water": {"rgb": (0.02, 0.022, 0.03), "emit": (0.035, 0.04, 0.065), "rough": 0.06},
    "stencils": {
        "M_brick": {"image": "tex_brick.png", "coords": "wall", "tile": 4.3, "tint": (0.50, 0.31, 0.25),
                    "grime_h": 2.0, "fade_top": (3.0, 15.0, 0.5), "keep_up": True},
        "M_brick_dark": {"image": "tex_brick.png", "coords": "wall", "tile": 4.3, "tint": (0.30, 0.22, 0.20),
                         "grime_h": 2.0, "fade_top": (3.0, 15.0, 0.5), "keep_up": True},
        "M_cobble": {"image": "tex_cobbles.png", "coords": "ground", "tile": 6.5, "tint": (0.34, 0.34, 0.38)},
        "M_sidewalk": {"image": "tex_flags.png", "coords": "ground", "tile": 3.6, "tint": (0.36, 0.35, 0.36)},
    },
    "wet": {"M_cobble": {"rough": 0.3, "amount": 0.12}, "M_sidewalk": {"rough": 0.35, "amount": 0.08},
            "M_curb": {"rough": 0.35, "amount": 0.08}},
    "cavity": {"dist": 0.35, "cut": 0.6, "rgb": (0.42, 0.38, 0.5)},
    "hard_shadows": 0.04,         # lamp shadow radius (m): crisp graphic cast shadows
    "ink": (0.045, 0.028, 0.02),
    "contour_radius": 0.044,
    "detail_radius": 0.013,
    "detail_opacity": 0.6,
    "noise": {"factor": 0.4, "factor_thickness": 0.85, "noise_scale": 0.3},
    "ink_hand": {"split_deg": 50, "overshoot": 0.01, "random": 0.07, "taper": 0.25, "crease_deg": 130},
    "kuwahara": {"size": 8, "uniformity": 2, "sharpness": 0.45, "eccentricity": 1.3},
    "brush": {"image": "brush_overlay_1920x1080.png", "amount": 0.45},
    "saturation": 0.88,
    "bloom": {"threshold": 0.7, "strength": 0.75, "size": 0.85},
    "grade": {"lift": (0.97, 0.97, 1.02), "gamma": (0.96, 0.96, 0.98), "gain": (1.08, 1.0, 0.86)},
    "grain": 0.10,
}
PRESETS = {"v2": {}, "v3": V3}


def apply(loc, overrides=None, preset="v2"):
    cfg = {**LOOK, **PRESETS[preset], **(loc.get("npr") or {}), **(overrides or {})}
    if cfg.get("hard_shadows"):
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type in ("POINT", "SPOT"):
                o.data.shadow_soft_size = min(o.data.shadow_soft_size, cfg["hard_shadows"])
    rng = random.Random(loc.get("seed", 1912) + 7)
    n = toonify_materials(cfg)
    add_fill_lights(cfg)
    ink = add_ink(cfg)
    counts = add_accents(loc, ink, rng) if cfg["accents"] else (0, 0, 0)
    setup_compositor(cfg)
    bpy.context.scene["beauty_view"] = cfg["view_transform"]
    print(f"[npr] toon materials={n}  accents hatch/brick/crack={counts}")
    return cfg
