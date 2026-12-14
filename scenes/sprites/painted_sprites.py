"""Painted detective sprites: the Flow turnaround (front / side / back) is
projected onto the MPFB detective in his standing pose, stored as UVs so the
paint rides along with every animation, then every frame is rendered with soft
painterly light and no outline.  One painting -> 256 consistent frames.

  python crop_turnaround.py      (once, makes out/views/*.png)
  blender -b -P BullMooseCase/scenes/sprites/painted_sprites.py -- [--dirs 0-7] [--anims ...]
Writes out/painted_frames/<anim>_<dir>_<i>.png (2x), then make_sheets.py game ...
"""
import math
import os
import sys

import bpy
import mathutils
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import template_sheet as ts  # noqa: E402
from rigpose import Poser  # noqa: E402

CHAR = os.environ.get("BMC_CHAR", "detective")
STYLE = os.environ.get("BMC_STYLE", "painted")      # painted (soft oil look) | ink (bold inked cel look)
PROJ2 = os.environ.get("BMC_PROJ", "2") == "2"
# 1:1 template mode: BMC_TPL=<folder> holding painted.png (Flow painted over the paint template sheet) and template.json
TPL = os.environ.get("BMC_TPL")
TPLM = __import__("json").load(open(os.path.join(TPL, "template.json"))) if TPL else None   # v2: cleaner crops + silhouette-conformed projection
if STYLE == "ink":
    VIEWS = os.path.join(HERE, "out", "views_ink2" if PROJ2 else "views_ink", CHAR)
else:
    VIEWS = os.path.join(HERE, "out", "views") if CHAR == "detective" else os.path.join(HERE, "out", "views", CHAR)


def project_uvs(rig):
    """UV maps uf / us / ub (front, side, back) and colour attribute rn (normal), from the idle pose."""
    Poser(rig).pose("idle", 0, 6)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "notebook"]
    data = {}
    for o in meshes:
        masks = [m for m in o.modifiers if m.type in ("MASK", "SOLIDIFY", "SUBSURF")]
        for m in masks:
            m.show_viewport = False
        bpy.context.view_layer.update()
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        mw = o.matrix_world
        co = [mw @ v.co for v in me.vertices]
        no = [(mw.to_3x3() @ v.normal).normalized() for v in me.vertices]
        ev.to_mesh_clear()
        for m in masks:
            m.show_viewport = True
        if len(co) != len(o.data.vertices):
            print("[paint] vertex count changed, skipping", o.name)
            continue
        keep = None
        if "body" in o.vertex_groups:   # the body mesh: only real skin, not the hidden helper geometry
            gi = o.vertex_groups["body"].index
            keep = {v.index for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)}
        data[o.name] = (co, no, keep)
    pts = [c for name, (co, no, keep) in data.items() if "eyebrow" not in name and "short02" not in name
           for i, c in enumerate(co) if keep is None or i in keep]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    zt = max(p.z for p in pts)
    print(f"[paint] model box x {x0:.2f}..{x1:.2f} y {y0:.2f}..{y1:.2f} top {zt:.2f}")
    conform = None
    if PROJ2 and not TPLM:   # band by band, stretch the model's silhouette onto the painted figure's silhouette
        import json
        B = 240
        axis = {"uf": lambda c: c.x, "us": lambda c: -c.y, "ub": lambda c: -c.x}
        band = lambda c: max(0, min(B - 1, int(c.z / zt * B)))

        def smooth(lo, hi, k=3):
            idx = [i for i in range(B) if lo[i] is not None]
            for i in range(B):
                if lo[i] is None:
                    j = min(idx, key=lambda j: abs(j - i)); lo[i], hi[i] = lo[j], hi[j]
            return ([min(lo[max(0, i - k):i + k + 1]) for i in range(B)], [max(hi[max(0, i - k):i + k + 1]) for i in range(B)])
        conform = {}
        for key, view in (("uf", "front"), ("us", "side"), ("ub", "back")):
            lo, hi = [None] * B, [None] * B
            for c in pts:
                b, v = band(c), axis[key](c)
                lo[b] = v if lo[b] is None else min(lo[b], v); hi[b] = v if hi[b] is None else max(hi[b], v)
            mlo, mhi = smooth(lo, hi)
            fit = json.load(open(os.path.join(VIEWS, view + "_fit.json")))
            plo, phi = smooth([f and f[0] for f in fit], [f and f[1] for f in fit])
            conform[key] = (axis[key], mlo, mhi, plo, phi)

        def cu(key, c):
            ax, mlo, mhi, plo, phi = conform[key]; b = band(c)
            t = (ax(c) - mlo[b]) / max(1e-4, mhi[b] - mlo[b])
            return plo[b] + max(-0.05, min(1.05, t)) * (phi[b] - plo[b])
    vis_of = {}
    if TPLM:   # 1:1 mode: a view only paints what its camera actually sees (a hand in front of a thigh hides the thigh)
        from mathutils.bvhtree import BVHTree
        allv, allp = [], []
        for name, (co, no, keep) in data.items():
            if "eyebrow" in name:
                continue
            base = len(allv); allv += co
            for poly in bpy.data.objects[name].data.polygons:
                if keep is None or all(i in keep for i in poly.vertices):
                    allp.append([base + i for i in poly.vertices])
        bvh = BVHTree.FromPolygons(allv, allp)
        dirs = [mathutils.Vector(d) for d in ((0, -1, 0), (-1, 0, 0), (0, 1, 0))]
        for name, (co, no, keep) in data.items():
            vis_of[name] = [tuple(0.0 if bvh.ray_cast(c + d * 0.006, d, 5.0)[0] is not None else 1.0 for d in dirs) for c in co]
    for name, (co, no, keep) in data.items():
        me = bpy.data.objects[name].data
        layers = {}
        if TPLM:
            if "vis" in me.color_attributes:
                me.color_attributes.remove(me.color_attributes["vis"])
            visa = me.color_attributes.new("vis", "FLOAT_COLOR", "CORNER")
        for key in ("uf", "us", "ub"):
            if key in me.uv_layers:
                me.uv_layers.remove(me.uv_layers[key])
            layers[key] = me.uv_layers.new(name=key)
        if "rn" in me.color_attributes:
            me.color_attributes.remove(me.color_attributes["rn"])
        rn = me.color_attributes.new("rn", "FLOAT_COLOR", "CORNER")
        hand = None
        ob = bpy.data.objects[name]
        if PROJ2 and keep is not None and not TPLM:   # hands: flat skin with a simple shade instead of smeared projection
            HK = ("hand", "thumb", "index", "middle", "ring", "pinky", "palm", "f_")
            gids = {g.index for g in ob.vertex_groups if any(k in g.name.lower() for k in HK)}
            hv = {v.index for v in me.vertices if v.index in keep and sum(g.weight for g in v.groups if g.group in gids) > 0.5}
            if "hand" in me.color_attributes:
                me.color_attributes.remove(me.color_attributes["hand"])
            hand = me.color_attributes.new("hand", "FLOAT_COLOR", "CORNER")
            print("[paint] hand verts:", len(hv))
        fw = FACE.get(name, {})
        for li, loop in enumerate(me.loops):
            c, n = co[loop.vertex_index], no[loop.vertex_index]
            w = fw.get(loop.vertex_index, 0.0)
            if w > 0:
                n = (n * (1 - w) + mathutils.Vector((0, -1, 0)) * w).normalized()
            v = c.z / zt
            if TPLM:
                for key, view in (("uf", "front"), ("us", "side"), ("ub", "back")):
                    V = TPLM["views"][view]; mpp = TPLM["m_per_px"]; SW, SH = TPLM["sheet"]; PWm = TPLM["panel"][0]
                    hpos = {"x": c.x, "-y": -c.y, "-x": -c.x}[V["axis"]]
                    px = V["panel_x"] + PWm / 2 + (hpos - V["h_centre"]) / mpp
                    py = SH / 2 - (c.z - TPLM["z_centre"]) / mpp
                    layers[key].data[li].uv = (px / SW, 1 - py / SH)
            elif conform and w > 0 and EYE_Z[0] is not None:
                ce = mathutils.Vector((c.x, c.y, EYE_Z[0]))   # the whole face uses the eye-level width: no band-by-band wobble
                cv = (cu("uf", ce), v)
                layers["uf"].data[li].uv = (cu("uf", c) * (1 - w) + cv[0] * w, v)
                layers["us"].data[li].uv = (cu("us", c), v)
                layers["ub"].data[li].uv = (cu("ub", c), v)
            elif conform:
                layers["uf"].data[li].uv = (cu("uf", c), v)
                layers["us"].data[li].uv = (cu("us", c), v)
                layers["ub"].data[li].uv = (cu("ub", c), v)
            else:
                layers["uf"].data[li].uv = ((c.x - x0) / (x1 - x0), v)
                layers["us"].data[li].uv = ((y1 - c.y) / (y1 - y0), v)
                layers["ub"].data[li].uv = ((x1 - c.x) / (x1 - x0), v)
            rn.data[li].color = (n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5, 1)
            if TPLM:
                visa.data[li].color = (*vis_of[name][loop.vertex_index], 1)
            if hand is not None:
                h = 1.0 if loop.vertex_index in hv else 0.0
                hand.data[li].color = (h, h, h, 1)


def skin_tone():
    """median warm skin colour from the face of the front painting (top of the figure)"""
    import numpy as np
    img = bpy.data.images.load(os.path.join(TPL, "painted.png") if TPLM else os.path.join(VIEWS, "front.png"), check_existing=True)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px)
    if TPLM:   # the face box of the front panel (pixel rows counted from the bottom in Blender)
        F, M, V = TPLM["face"], TPLM["m_per_px"], TPLM["views"]["front"]
        cx = lambda x: int(V["panel_x"] + TPLM["panel"][0] / 2 + (x - V["h_centre"]) / M)
        rz = lambda z: int(h / 2 + (z - TPLM["z_centre"]) / M)
        x0, x1 = cx(F["x0"] + (F["x1"] - F["x0"]) * 0.25), cx(F["x1"] - (F["x1"] - F["x0"]) * 0.25)
        px = px.reshape(h, w, 4)[rz(F["z0"] + (F["z1"] - F["z0"]) * 0.15):rz(F["z0"] + (F["z1"] - F["z0"]) * 0.5), x0:x1, :3].reshape(-1, 3)
    else:
        px = px.reshape(h, w, 4)[int(h * 0.82):int(h * 0.95), int(w * 0.3):int(w * 0.7), :3].reshape(-1, 3)
    sk = px[(px[:, 0] > px[:, 1]) & (px[:, 1] > px[:, 2]) & (px[:, 0] > 0.25) & (px[:, 0] - px[:, 2] > 0.08)]
    c = np.median(sk, axis=0) if len(sk) > 30 else np.array([0.62, 0.42, 0.32])
    return (float(c[0]) * 0.95, float(c[1]) * 0.8, float(c[2]) * 0.62, 1.0)   # warmer: the cool shadow band tinted it lilac


def _hand_mix(N, L, col):
    at = N("ShaderNodeAttribute"); at.attribute_name = "hand"
    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"
    L(at.outputs["Fac"], mix.inputs[0])
    L(col, mix.inputs[6])
    mix.inputs[7].default_value = skin_tone()
    return mix.outputs[2]


def painted_material():
    mat = bpy.data.materials.new("painted_proj")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes.new, nt.links.new

    def math_(op, a, b=None):
        m = N("ShaderNodeMath")
        m.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[k].default_value = v
            else:
                L(v, m.inputs[k])
        return m.outputs[0]

    attr = N("ShaderNodeAttribute")
    attr.attribute_name = "rn"
    sep = N("ShaderNodeSeparateXYZ")
    L(attr.outputs["Vector"], sep.inputs[0])
    nx = math_("SUBTRACT", math_("MULTIPLY", sep.outputs[0], 2.0), 1.0)
    ny = math_("SUBTRACT", math_("MULTIPLY", sep.outputs[1], 2.0), 1.0)
    nz = math_("SUBTRACT", math_("MULTIPLY", sep.outputs[2], 2.0), 1.0)
    up = math_("MULTIPLY", math_("POWER", math_("MAXIMUM", nz, 0.0), 2.0), 0.4)   # tops of shoulders / hat: share out
    PW = 4.0 if PROJ2 else 2.0   # v2: each view paints mostly the surfaces that face it
    wf = math_("ADD", math_("POWER", math_("MAXIMUM", math_("MULTIPLY", ny, -1.0), 0.0), PW), math_("ADD", up, 0.03))
    wb = math_("ADD", math_("POWER", math_("MAXIMUM", ny, 0.0), PW), math_("ADD", up, 0.03))
    wsd = math_("MULTIPLY", math_("POWER", math_("ABSOLUTE", nx), PW), 0.9 if PROJ2 else 1.15)
    if TPLM:   # hidden from a camera: that view all but drops out
        va = N("ShaderNodeAttribute"); va.attribute_name = "vis"
        vs = N("ShaderNodeSeparateXYZ"); L(va.outputs["Vector"], vs.inputs[0])
        g = lambda k: math_("ADD", math_("MULTIPLY", vs.outputs[k], 0.995), 0.005)
        wf, wsd, wb = math_("MULTIPLY", wf, g(0)), math_("MULTIPLY", wsd, g(1)), math_("MULTIPLY", wb, g(2))
    tot = math_("ADD", math_("ADD", wf, wb), math_("ADD", wsd, 0.0001))
    cols = []
    for key, w in (("uf", wf), ("us", wsd), ("ub", wb)):
        uv = N("ShaderNodeUVMap")
        uv.uv_map = key
        tex = N("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(TPL, "painted.png") if TPLM else
                                         os.path.join(VIEWS, {"uf": "front", "us": "side", "ub": "back"}[key] + ".png"),
                                         check_existing=True)
        tex.extension = "EXTEND"
        L(uv.outputs["UV"], tex.inputs["Vector"])
        mul = N("ShaderNodeVectorMath")
        mul.operation = "SCALE"
        L(tex.outputs["Color"], mul.inputs[0])
        L(math_("DIVIDE", w, tot), mul.inputs["Scale"])
        cols.append(mul.outputs[0])
    add1 = N("ShaderNodeVectorMath")
    L(cols[0], add1.inputs[0])
    L(cols[1], add1.inputs[1])
    add2 = N("ShaderNodeVectorMath")
    L(add1.outputs[0], add2.inputs[0])
    L(cols[2], add2.inputs[1])
    if PROJ2:
        hm = _hand_mix(N, L, add2.outputs[0])
        add2 = type("S", (), {"outputs": [hm]})()
    # soft painterly light: the painting already carries its own light, so only a gentle form shade
    d = N("ShaderNodeBsdfDiffuse")
    s2r = N("ShaderNodeShaderToRGB")
    L(d.outputs[0], s2r.inputs[0])
    bw = N("ShaderNodeRGBToBW")
    L(s2r.outputs[0], bw.inputs[0])
    ramp = N("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    if STYLE == "ink":
        # hard cel bands: a cut, cool blue-violet shadow plane and a flat lit tone (the paint carries the rest)
        ramp.color_ramp.interpolation = "CONSTANT"
        e[0].position, e[0].color = 0.0, (0.60, 0.58, 0.86, 1)
        e[1].position, e[1].color = 0.28, (1.0, 0.98, 1.0, 1)
        e3 = e.new(0.66)
        e3.color = (1.14, 1.08, 0.98, 1)
    else:
        ramp.color_ramp.interpolation = "EASE"
        e[0].position, e[0].color = 0.0, (0.52, 0.55, 0.66, 1)
        e[1].position, e[1].color = 0.75, (1.08, 1.02, 0.94, 1)
    L(bw.outputs[0], ramp.inputs["Fac"])
    gain = N("ShaderNodeVectorMath"); gain.operation = "SCALE"   # per-character value lift (Baer reads near-black)
    L(add2.outputs[0], gain.inputs[0]); gain.inputs["Scale"].default_value = {"baer": 1.35}.get(CHAR, 1.0) if PROJ2 else 1.0
    lit = N("ShaderNodeVectorMath")
    lit.operation = "MULTIPLY"
    L(gain.outputs[0], lit.inputs[0])
    L(ramp.outputs["Color"], lit.inputs[1])
    em = N("ShaderNodeEmission")
    L(lit.outputs[0], em.inputs["Color"])
    out = N("ShaderNodeOutputMaterial")
    L(em.outputs[0], out.inputs["Surface"])
    return mat


def ink_outline(width=0.016):
    """Inverted-hull ink line: a slightly larger, flipped, back-face-only black shell round every mesh."""
    ink = bpy.data.materials.new("ink")
    ink.use_nodes = True
    nt = ink.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.012, 0.01, 0.018, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    ink.use_backface_culling = True
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        n = len(o.data.materials)
        o.data.materials.append(ink)
        thin = any(k in o.name for k in ("eye", "teeth", "tongue", "lash"))
        if thin:
            continue
        m = o.modifiers.new("ink", "SOLIDIFY")
        m.thickness = width * (0.6 if any(k in o.name for k in ("cap", "hat", "fedora", "skirt")) else 1.0)
        m.offset = 1.0
        m.use_flip_normals = True
        m.use_rim = False
        m.material_offset = n
        if PROJ2 and "body" in o.vertex_groups:
            # v2: the ink shell pushed out through the eye sockets, nostrils and mouth (concave, shallower than the
            # line width) and printed black masks on every face. Thin the shell to almost nothing on the front of
            # the head; the head's silhouette (side-facing normals) keeps its full line.
            zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
            ztop, zbot = max(zs), min(zs)
            chin = zbot + (ztop - zbot) * 0.84
            vg = o.vertex_groups.new(name="inkw")
            r3 = o.matrix_world.to_3x3()
            for v, z in zip(o.data.vertices, zs):
                ny = (r3 @ v.normal).normalized().y
                w = max(0.0, min(1.0, (chin - z) / 0.02))
                vg.add([v.index], w, "REPLACE")
            m.vertex_group = "inkw"
            m.thickness_vertex_group = 0.0
            # the head's outline comes from a smoothed stand-in instead: same verts, sockets and lips smoothed
            # away, shrunk slightly inside the real head, with only its ink shell visible
            hg = o.vertex_groups.new(name="headink")
            hg.add([i for i, z in enumerate(zs) if z > chin - 0.01], 1.0, "REPLACE")
            ob2 = o.copy()
            bpy.context.scene.collection.objects.link(ob2)
            for md in list(ob2.modifiers):
                if md.type in ("SOLIDIFY", "SMOOTH", "MASK"):
                    ob2.modifiers.remove(md)
            clear = bpy.data.materials.get("inkclear") or bpy.data.materials.new("inkclear")
            clear.use_nodes = True
            clear.node_tree.nodes.clear()
            tb = clear.node_tree.nodes.new("ShaderNodeBsdfTransparent")
            oo = clear.node_tree.nodes.new("ShaderNodeOutputMaterial")
            clear.node_tree.links.new(tb.outputs[0], oo.inputs["Surface"])
            clear.surface_render_method = "BLENDED" if hasattr(clear, "surface_render_method") else None
            me2 = o.data.copy()
            import bmesh
            gi = o.vertex_groups["body"].index
            skin = {v.index for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)}
            bm = bmesh.new(); bm.from_mesh(me2); bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in skin], context="VERTS")
            nf = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)["faces"]
            bmesh.ops.triangulate(bm, faces=nf)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (o.matrix_world @ v.co).z < chin - 0.01], context="VERTS")
            # eyeballs, teeth and tongue are loose islands inside the head: their ballooned shells were the black masks
            bm.verts.ensure_lookup_table(); seen, isl = set(), []
            for v0 in bm.verts:
                if v0 in seen:
                    continue
                stack, comp = [v0], []
                seen.add(v0)
                while stack:
                    v = stack.pop(); comp.append(v)
                    for e in v.link_edges:
                        w2 = e.other_vert(v)
                        if w2 not in seen:
                            seen.add(w2); stack.append(w2)
                isl.append(comp)
            isl.sort(key=len, reverse=True)
            bmesh.ops.delete(bm, geom=[v for c in isl[1:] for v in c], context="VERTS")
            bm.normal_update()
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (r3 @ v.normal).normalized().y < -0.2], context="VERTS")   # no face front at all
            bm.to_mesh(me2); bm.free()
            print("[paint] head stand-in: filled", len(nf), "openings, dropped", len(isl) - 1, "loose parts")
            me2.materials.clear(); me2.materials.append(clear); me2.materials.append(ink)
            for poly in me2.polygons:
                poly.material_index = 0
            ob2.data = me2
            sm = ob2.modifiers.new("blob", "SMOOTH"); sm.factor, sm.iterations = 0.5, 3
            sh = ob2.modifiers.new("ink", "SOLIDIFY")
            sh.thickness, sh.offset, sh.use_flip_normals, sh.use_rim, sh.material_offset = width, 1.0, True, False, 1
            hw = ob2.vertex_groups.new(name="headw")
            for v in me2.vertices:   # no shell over the front of the face (any hollow there turns the shell inside out)
                ny = (r3 @ v.normal).normalized().y
                hw.add([v.index], max(0.0, min(1.0, (ny + 0.12) / 0.2)), "REPLACE")
            sh.vertex_group, sh.thickness_vertex_group = "headw", 0.0


FACE = {}       # object name -> {vertex index: weight}: the front of the head, painted from the front view only
EYE_Z = [None]


def smooth_face():
    """v2: soften the modelled sockets, nose and lips so the painted face lands on a clean surface."""
    eyes = [o for o in bpy.data.objects if o.type == "MESH" and "eye" in o.name.lower() and "brow" not in o.name.lower() and not o.hide_render]
    ez = [(o.matrix_world @ v.co).z for o in eyes for v in o.data.vertices]
    EYE_Z[0] = sum(ez) / len(ez) if ez else None
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        low = o.name.lower()
        if any(k in low for k in ("eye", "teeth", "tongue", "lash")) and "brow" not in low:
            FACE[o.name] = {i: 1.0 for i in range(len(o.data.vertices))}
            continue
        if "body" not in o.vertex_groups:
            continue
        zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
        ztop, zbot = max(zs), min(zs)
        chin = zbot + (ztop - zbot) * 0.855
        r3 = o.matrix_world.to_3x3()
        # close the eye and mouth openings: through them the ink shell's inside showed as black masks
        import bmesh
        gi = o.vertex_groups["body"].index
        skin = {v.index for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)}
        bm = bmesh.new(); bm.from_mesh(o.data)
        edges = [e for e in bm.edges if e.is_boundary and all(v.index in skin and zs[v.index] > chin for v in e.verts)]
        res = bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        print("[paint] face holes filled:", len(res["faces"]), "on", o.name)
        bm.to_mesh(o.data); bm.free(); o.data.update()
        vg = o.vertex_groups.new(name="face")
        f = {}
        for v, z in zip(o.data.vertices, zs):
            ny = (r3 @ v.normal).normalized().y
            w = max(0.0, min(1.0, (-ny - 0.05) / 0.35)) * max(0.0, min(1.0, (z - chin) / 0.03))
            if w > 0:
                vg.add([v.index], w, "REPLACE"); f[v.index] = w
        FACE[o.name] = f
        sm = o.modifiers.new("faceSmooth", "SMOOTH")
        sm.factor, sm.iterations, sm.vertex_group = 1.0, 14, "face"


def painted(body, rig):
    for o in bpy.data.objects:
        if o.type == "MESH" and ("eyebrow" in o.name or "short02" in o.name):
            o.hide_render = True
    if PROJ2:
        smooth_face()
    project_uvs(rig)
    mat = painted_material()
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(mat)
            if PROJ2:
                for poly in o.data.polygons:
                    poly.use_smooth = True
    if STYLE == "ink" and float(os.environ.get("BMC_INKW", "0.022")) > 0:
        ink_outline(float(os.environ.get("BMC_INKW", "0.022")))
    nbm = bpy.data.materials.new("notebook_mat")
    nbm.use_nodes = True
    nbm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.05, 0.03, 1)
    nb = ts.notebook(rig, nbm)
    sun = bpy.data.lights.new("key", "SUN")
    sun.energy = 3.0
    so = bpy.data.objects.new("key", sun)
    so.rotation_euler = (math.radians(50), 0, math.radians(-20))
    bpy.context.scene.collection.objects.link(so)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.3, 0.3, 0.32, 1)
    bpy.context.scene.world = w
    return nb


def main():
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--anims", default="idle,walk,examine,talk,notes")
    ap.add_argument("--dirs", default="0-7")
    ap.add_argument("--out", default=os.path.join(HERE, "out", "painted_frames"))
    ap.add_argument("--turnaround", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    body, rig, nb = ts.setup(a.scale, painted=painted)
    ts.run(a, rig, nb)


if __name__ == "__main__":
    main()
