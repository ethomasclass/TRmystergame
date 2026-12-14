"""Geometry-nodes brushstroke layer.

Thousands of small flat stroke cards are scattered over every surface of a
collection, laid flat on the surface, turned to follow it (horizontal on
walls, along the street on the ground) with some jitter.  Each card takes ONE
colour: the finished base render sampled at the card's centre (so it carries
the lighting), nudged in value and hue per stroke, with bristle streaks and a
ragged edge.  The scene itself is rendered as a holdout, so cards are hidden
behind nearer geometry; the result (an RGBA layer) is laid over the base render.
"""
import math
import os

import bpy
from mathutils import Vector

from painted_materials import G

STYLES = {
    "normal": {"density": 46.0, "length": 0.34, "width": 0.105, "size_var": 0.45, "rot_jitter": 14.0,
               "value_jitter": 0.14, "hue_jitter": 0.006, "offset": 0.012, "keep_edges": 0.7},
    # round 2: few big confident marks on the big planes, smaller ones on props
    "r2": {"density": 15.0, "length": 0.55, "width": 0.17, "size_var": 0.35, "rot_jitter": 7.0,
           "value_jitter": 0.16, "hue_jitter": 0.014, "offset": 0.015, "keep_edges": 0.45,
           "edge": (0.62, 0.8), "ragged": 0.18, "bristle": (0.7, 1.16), "bristle_freq": 22.0,
           "taper": 1.25, "follow": 0.45},
    "r2_props": {"density": 60.0, "length": 0.22, "width": 0.07, "size_var": 0.3, "rot_jitter": 8.0,
                 "value_jitter": 0.12, "hue_jitter": 0.01, "offset": 0.006, "keep_edges": 0.45,
                 "edge": (0.62, 0.8), "ragged": 0.18, "bristle": (0.75, 1.14), "bristle_freq": 14.0,
                 "taper": 1.25, "follow": 0.45},
    "strong": {"density": 17.0, "length": 0.58, "width": 0.17, "size_var": 0.5, "rot_jitter": 22.0,
               "value_jitter": 0.32, "hue_jitter": 0.022, "offset": 0.015, "keep_edges": 0.35},
}


def _n(nt, t, x, y=0, **props):
    n = nt.nodes.new(t)
    n.location = (x * 220, y * 180)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def _in(node, name, nth=0):
    return [s for s in node.inputs if s.name == name and s.enabled][nth]


def _out(node, name):
    return [s for s in node.outputs if s.name == name and s.enabled][0]


def stroke_group(source_coll, mat, name="Brushstrokes"):
    nt = bpy.data.node_groups.new(name, "GeometryNodeTree")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for nm, typ, dv in (("Density", "NodeSocketFloat", 200.0), ("Length", "NodeSocketFloat", 0.14),
                        ("Width", "NodeSocketFloat", 0.05), ("Size Var", "NodeSocketFloat", 0.4),
                        ("Rot Jitter", "NodeSocketFloat", 0.4), ("Offset", "NodeSocketFloat", 0.012)):
        s = nt.interface.new_socket(nm, in_out="INPUT", socket_type=typ)
        s.default_value = dv
    L = nt.links.new
    gi = _n(nt, "NodeGroupInput", -2)
    ci = _n(nt, "GeometryNodeCollectionInfo", 0, transform_space="RELATIVE")
    _in(ci, "Collection").default_value = source_coll
    ri = _n(nt, "GeometryNodeRealizeInstances", 1)
    L(_out(ci, "Instances"), _in(ri, "Geometry"))
    dp = _n(nt, "GeometryNodeDistributePointsOnFaces", 2, distribute_method="RANDOM")
    L(_out(ri, "Geometry"), _in(dp, "Mesh"))
    L(_out(gi, "Density"), _in(dp, "Density"))
    _in(dp, "Seed").default_value = 7
    nrm = _out(dp, "Normal")
    # tangent: horizontal along walls, a fixed street direction on flat ground
    cr = _n(nt, "ShaderNodeVectorMath", 3, 2, operation="CROSS_PRODUCT")
    L(nrm, cr.inputs[0])
    cr.inputs[1].default_value = (0, 0, 1)
    ln = _n(nt, "ShaderNodeVectorMath", 4, 2, operation="LENGTH")
    L(cr.outputs[0], ln.inputs[0])
    cmp = _n(nt, "FunctionNodeCompare", 5, 2, data_type="FLOAT", operation="GREATER_THAN")
    L(_out(ln, "Value"), _in(cmp, "A"))
    _in(cmp, "B").default_value = 0.3
    sw = _n(nt, "GeometryNodeSwitch", 6, 2, input_type="VECTOR")
    _in(sw, "False").default_value = (1.0, 0.35, 0.0)
    L(cr.outputs[0], _in(sw, "True"))
    L(_out(cmp, "Result"), _in(sw, "Switch"))
    a1 = _n(nt, "FunctionNodeAlignRotationToVector", 4, 1, axis="Z")
    L(nrm, _in(a1, "Vector"))
    a2 = _n(nt, "FunctionNodeAlignRotationToVector", 7, 1, axis="X", pivot_axis="Z")
    L(_out(a1, "Rotation"), _in(a2, "Rotation"))
    L(_out(sw, "Output"), _in(a2, "Vector"))
    # jitter around the normal
    rj = _n(nt, "FunctionNodeRandomValue", 6, 3, data_type="FLOAT")
    neg = _n(nt, "ShaderNodeMath", 5, 3, operation="MULTIPLY")
    L(_out(gi, "Rot Jitter"), neg.inputs[0])
    neg.inputs[1].default_value = -1.0
    L(_out(neg, "Value"), _in(rj, "Min"))
    L(_out(gi, "Rot Jitter"), _in(rj, "Max"))
    _in(rj, "Seed").default_value = 11
    eu = _n(nt, "ShaderNodeCombineXYZ", 7, 3)
    L(_out(rj, "Value"), _in(eu, "Z"))
    e2r = _n(nt, "FunctionNodeEulerToRotation", 8, 3)
    L(_out(eu, "Vector"), _in(e2r, "Euler"))
    rr = _n(nt, "FunctionNodeRotateRotation", 9, 1, rotation_space="LOCAL")
    L(_out(a2, "Rotation"), _in(rr, "Rotation"))
    L(_out(e2r, "Rotation"), _in(rr, "Rotate By"))
    # lift points off the surface a touch, remember centre + random per stroke
    off = _n(nt, "ShaderNodeVectorMath", 3, 4, operation="SCALE")
    L(nrm, off.inputs[0])
    L(_out(gi, "Offset"), _in(off, "Scale"))
    sp = _n(nt, "GeometryNodeSetPosition", 4, 0)
    L(_out(dp, "Points"), _in(sp, "Geometry"))
    L(off.outputs[0], _in(sp, "Offset"))
    pos = _n(nt, "GeometryNodeInputPosition", 4, -1)
    s1 = _n(nt, "GeometryNodeStoreNamedAttribute", 5, 0, data_type="FLOAT_VECTOR", domain="POINT")
    L(_out(sp, "Geometry"), _in(s1, "Geometry"))
    _in(s1, "Name").default_value = "center"
    L(_out(pos, "Position"), _in(s1, "Value"))
    rv = _n(nt, "FunctionNodeRandomValue", 5, -1, data_type="FLOAT")
    _in(rv, "Seed").default_value = 3
    s2 = _n(nt, "GeometryNodeStoreNamedAttribute", 6, 0, data_type="FLOAT", domain="POINT")
    L(_out(s1, "Geometry"), _in(s2, "Geometry"))
    _in(s2, "Name").default_value = "rnd"
    L(_out(rv, "Value"), _in(s2, "Value"))
    # the card: unit grid with UVs, stroke material
    gr = _n(nt, "GeometryNodeMeshGrid", 6, -3)
    _in(gr, "Size X").default_value = 1.0
    _in(gr, "Size Y").default_value = 1.0
    _in(gr, "Vertices X").default_value = 2
    _in(gr, "Vertices Y").default_value = 2
    su = _n(nt, "GeometryNodeStoreNamedAttribute", 7, -3, data_type="FLOAT2", domain="CORNER")
    L(_out(gr, "Mesh"), _in(su, "Geometry"))
    _in(su, "Name").default_value = "uv"
    L(_out(gr, "UV Map"), _in(su, "Value"))
    sm = _n(nt, "GeometryNodeSetMaterial", 8, -3)
    L(_out(su, "Geometry"), _in(sm, "Geometry"))
    _in(sm, "Material").default_value = mat
    # size: length x width, varied
    rs = _n(nt, "FunctionNodeRandomValue", 7, -2, data_type="FLOAT")
    _in(rs, "Seed").default_value = 5
    lo = _n(nt, "ShaderNodeMath", 6, -2, operation="SUBTRACT")
    lo.inputs[0].default_value = 1.0
    L(_out(gi, "Size Var"), lo.inputs[1])
    hi = _n(nt, "ShaderNodeMath", 6, -1.5, operation="ADD")
    hi.inputs[0].default_value = 1.0
    L(_out(gi, "Size Var"), hi.inputs[1])
    L(_out(lo, "Value"), _in(rs, "Min"))
    L(_out(hi, "Value"), _in(rs, "Max"))
    mx = _n(nt, "ShaderNodeMath", 8, -2, operation="MULTIPLY")
    L(_out(gi, "Length"), mx.inputs[0])
    L(_out(rs, "Value"), mx.inputs[1])
    my = _n(nt, "ShaderNodeMath", 8, -2.5, operation="MULTIPLY")
    L(_out(gi, "Width"), my.inputs[0])
    L(_out(rs, "Value"), my.inputs[1])
    sc = _n(nt, "ShaderNodeCombineXYZ", 9, -2)
    L(_out(mx, "Value"), _in(sc, "X"))
    L(_out(my, "Value"), _in(sc, "Y"))
    _in(sc, "Z").default_value = 1.0
    ip = _n(nt, "GeometryNodeInstanceOnPoints", 10, 0)
    L(_out(s2, "Geometry"), _in(ip, "Points"))
    L(_out(sm, "Geometry"), _in(ip, "Instance"))
    L(_out(rr, "Rotation"), _in(ip, "Rotation"))
    L(_out(sc, "Vector"), _in(ip, "Scale"))
    go = _n(nt, "NodeGroupOutput", 11, 0)
    L(_out(ip, "Instances"), go.inputs[0])
    return nt


def stroke_material(cam, base_png, style, name="Stroke"):
    """One flat colour per card, sampled from the base render at the card's centre."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    scene = bpy.context.scene
    bpy.context.view_layer.update()   # camera matrix is stale until the depsgraph runs
    W, H = scene.render.resolution_x, scene.render.resolution_y
    R = cam.matrix_world.to_3x3()
    right, up = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))
    ortho = cam.data.ortho_scale
    uv = g.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="uv")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(g.o(uv, "Vector"), g.i(sep, "Vector"))
    rnd = g.o(g.node("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="rnd"), "Factor")
    cen = g.o(g.node("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="center"), "Vector")
    # stroke shape: x^4 + y^2 (square-ish ends), ragged edge, bristle streaks
    x = g.math("MULTIPLY", g.math("SUBTRACT", g.o(sep, "X"), 0.5), 2.0)
    y = g.math("MULTIPLY", g.math("SUBTRACT", g.o(sep, "Y"), 0.5), 2.0)
    x2 = g.math("MULTIPLY", x, x)
    e = g.math("ADD", g.math("MULTIPLY", x2, x2), g.math("MULTIPLY", y, y))
    rv = g.node("ShaderNodeCombineXYZ")
    g.link(g.math("ADD", g.math("MULTIPLY", g.o(sep, "X"), 3.0), g.math("MULTIPLY", rnd, 17.0)), g.i(rv, "X"))
    g.link(g.math("MULTIPLY", g.o(sep, "Y"), 9.0), g.i(rv, "Y"))
    rag = g.node("ShaderNodeTexNoise")
    g.link(g.o(rv, "Vector"), g.i(rag, "Vector"))
    g.i(rag, "Scale").default_value = 1.6
    # taper: narrower toward the tail (x > 0), soft ragged edge
    taper = g.maprange(x, -0.6, 1.0, 1.0, style.get("taper", 1.9))
    e = g.math("ADD", g.math("MULTIPLY", x2, x2), g.math("MULTIPLY", g.math("MULTIPLY", y, y), g.math("MULTIPLY", taper, taper)))
    e = g.math("ADD", e, g.math("MULTIPLY", g.math("SUBTRACT", g.o(rag, "Factor"), 0.5), style.get("ragged", 0.35)))
    alpha = g.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
    g.link(e, g.i(alpha, "Value"))
    g.i(alpha, "From Min").default_value = style.get("edge", (0.5, 0.95))[0]
    g.i(alpha, "From Max").default_value = style.get("edge", (0.5, 0.95))[1]
    g.i(alpha, "To Min").default_value = 1.0
    g.i(alpha, "To Max").default_value = 0.0
    bv = g.node("ShaderNodeCombineXYZ")
    g.link(g.math("MULTIPLY", g.o(sep, "X"), 1.2), g.i(bv, "X"))
    g.link(g.math("ADD", g.math("MULTIPLY", g.o(sep, "Y"), style.get("bristle_freq", 16.0)), g.math("MULTIPLY", rnd, 7.0)), g.i(bv, "Y"))
    bri = g.node("ShaderNodeTexNoise")
    g.link(g.o(bv, "Vector"), g.i(bri, "Vector"))
    g.i(bri, "Scale").default_value = 1.4
    blo, bhi = style.get("bristle", (0.8, 1.12))
    bristle = g.maprange(g.o(bri, "Factor"), 0.3, 0.7, blo, bhi)
    load = g.maprange(x, -1.0, 1.0, 1.1, 0.88)   # paint loaded at the start of the stroke
    bristle = g.math("MULTIPLY", bristle, load)
    # world point -> screen uv of the base render
    img = bpy.data.images.load(base_png, check_existing=False)
    img.reload()

    def sample(pt):
        rel = g.node("ShaderNodeVectorMath", operation="SUBTRACT")
        g.link(pt, rel.inputs[0])
        rel.inputs[1].default_value = cam.matrix_world.translation
        du = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        g.link(rel.outputs[0], du.inputs[0])
        du.inputs[1].default_value = right
        dv = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        g.link(rel.outputs[0], dv.inputs[0])
        dv.inputs[1].default_value = up
        su = g.math("ADD", g.math("DIVIDE", g.o(du, "Value"), ortho), 0.5)
        sv = g.math("ADD", g.math("DIVIDE", g.o(dv, "Value"), ortho * H / W), 0.5)
        sc = g.node("ShaderNodeCombineXYZ")
        g.link(su, g.i(sc, "X"))
        g.link(sv, g.i(sc, "Y"))
        tex = g.node("ShaderNodeTexImage", extension="EXTEND")
        tex.image = img
        g.link(g.o(sc, "Vector"), g.i(tex, "Vector"))
        return g.o(tex, "Color")
    base_col = sample(cen)
    follow = style.get("follow", 0.0)
    if follow:   # blend toward the colour right under each pixel: keeps edges, reads as a smear
        geo = g.node("ShaderNodeNewGeometry")
        base_col = g.mix(follow, base_col, sample(g.o(geo, "Position")))
    hsv = g.node("ShaderNodeHueSaturation")
    g.link(base_col, g.i(hsv, "Color"))
    hue = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", rnd, 0.5), style["hue_jitter"] * 2), 0.5)
    g.link(hue, g.i(hsv, "Hue"))
    r2 = g.math("FRACT", g.math("MULTIPLY", rnd, 7.31))
    val = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", r2, 0.5), style["value_jitter"] * 2), 1.0)
    g.link(val, g.i(hsv, "Value"))
    col = g.mix(1.0, g.o(hsv, "Color"), g.gray(bristle), "MULTIPLY")
    em = g.node("ShaderNodeEmission")
    g.link(col, g.i(em, "Color"))
    tr = g.node("ShaderNodeBsdfTransparent")
    mix = g.node("ShaderNodeMixShader")
    g.link(g.o(alpha, "Result"), mix.inputs[0])
    g.link(g.o(tr, "BSDF"), mix.inputs[1])
    g.link(g.o(em, "Emission"), mix.inputs[2])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(mix.outputs[0], g.i(out, "Surface"))
    for k, v in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
        try:
            setattr(mat, k, v)
        except Exception:
            pass
    mat["hue_node"] = hsv.name
    return mat


def add_strokes(source_coll, cam, base_png, style, extra=()):
    """Strokes-only setup: scene geometry becomes holdout, film transparent,
    Standard view, no compositor. Returns a handle for restyle()."""
    scene = bpy.context.scene
    def layer(coll, st, tag):
        mat = stroke_material(cam, base_png, st, "Stroke" + tag)
        nt = stroke_group(coll, mat, "Brushstrokes" + tag)
        ob = bpy.data.objects.new("Strokes" + tag, bpy.data.meshes.new("Strokes" + tag))
        ob["is_stroke"] = True
        scene.collection.objects.link(ob)
        mod = ob.modifiers.new("strokes", "NODES")
        mod.node_group = nt
        try:
            ob.visible_shadow = False
        except Exception:
            pass
        return ob, mod, mat
    ob, mod, mat = layer(source_coll, style, "")
    extras = []
    for k, (c2, s2) in enumerate(extra):
        o2, m2, _ = layer(c2, s2, f"_{k}")
        extras.append((m2, s2))
    hold = bpy.data.materials.new("PASS_holdout")
    hg = G(hold)
    o2 = hg.node("ShaderNodeOutputMaterial")
    hg.link(hg.o(hg.node("ShaderNodeHoldout"), "Holdout"), hg.i(o2, "Surface"))
    for o in scene.objects:
        if o.get("is_stroke") or o.type != "MESH":
            continue
        if o.get("is_fog"):
            o.hide_render = True
            continue
        for slot in o.material_slots:
            slot.material = hold
    for o in scene.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    scene.render.film_transparent = True
    scene.render.use_compositing = False
    scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    handle = {"obj": ob, "mod": mod, "mat": mat}
    restyle(handle, style)
    for m2, s2 in extras:
        restyle({"mod": m2, "mat": None}, s2)
    return handle


def restyle(h, style):
    mod = h["mod"]
    ng = mod.node_group
    vals = {"Density": style["density"], "Length": style["length"], "Width": style["width"],
            "Size Var": style["size_var"], "Rot Jitter": math.radians(style["rot_jitter"]),
            "Offset": style["offset"]}
    for item in ng.interface.items_tree:
        if getattr(item, "in_out", None) == "INPUT" and item.name in vals:
            item.default_value = vals[item.name]
    # a modifier copies the group defaults only when the group is assigned,
    # so re-create it to pick up the new values
    ob = mod.id_data
    ob.modifiers.remove(mod)
    mod = ob.modifiers.new("strokes", "NODES")
    mod.node_group = ng
    h["mod"] = mod
    old = h.get("style")
    if old is not None and h.get("mat") is not None:
        _set_jitter(h["mat"], old, style)
    h["style"] = style


def _set_jitter(mat, old, new):
    for n in mat.node_tree.nodes:
        if n.bl_idname == "ShaderNodeMath" and n.operation == "MULTIPLY":
            v = n.inputs[1].default_value
            if abs(v - old["hue_jitter"] * 2) < 1e-6:
                n.inputs[1].default_value = new["hue_jitter"] * 2
            elif abs(v - old["value_jitter"] * 2) < 1e-6:
                n.inputs[1].default_value = new["value_jitter"] * 2


def over(base_png, layer_png, out_png, keep_edges=0.7):
    """Alpha-composite the stroke layer over the base render."""
    import numpy as np
    a = bpy.data.images.load(base_png, check_existing=False)
    b = bpy.data.images.load(layer_png, check_existing=False)
    for im in (a, b):
        im.colorspace_settings.name = "Non-Color"
    n = a.size[0] * a.size[1] * 4
    pa = np.empty(n, np.float32); a.pixels.foreach_get(pa)
    pb = np.empty(n, np.float32); b.pixels.foreach_get(pb)
    pa, pb = pa.reshape(-1, 4), pb.reshape(-1, 4)
    W, H = a.size
    al = pb[:, 3:4].copy()
    # keep the base render's sharp edges (window frames, silhouettes) readable
    lum = (pa[:, :3] @ np.array([0.3, 0.59, 0.11], np.float32)).reshape(H, W)
    gx = np.abs(np.roll(lum, -1, 1) - np.roll(lum, 1, 1))
    gy = np.abs(np.roll(lum, -1, 0) - np.roll(lum, 1, 0))
    ed = np.clip((gx + gy) * 6.0, 0, 1)
    for _ in range(2):
        ed = (ed + np.roll(ed, 1, 0) + np.roll(ed, -1, 0) + np.roll(ed, 1, 1) + np.roll(ed, -1, 1)) / 5
    al *= (1 - keep_edges * np.clip(ed * 2.0, 0, 1)).reshape(-1, 1)
    pa[:, :3] = pb[:, :3] * al + pa[:, :3] * (1 - al)   # PNG alpha is straight
    pa[:, 3] = 1
    out = bpy.data.images.new("comp", a.size[0], a.size[1], alpha=False)
    out.colorspace_settings.name = "Non-Color"
    out.pixels.foreach_set(pa.ravel())
    out.filepath_raw = out_png
    out.file_format = "PNG"
    out.save()
