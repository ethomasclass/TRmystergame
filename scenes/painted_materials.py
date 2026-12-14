"""Procedural 'hand-painted' materials for the blockout kit.

No image files: every surface is built from Blender texture nodes, then
broken up the way a painter would: big soft colour shifts, darker grime near
the ground, darker crevices (ambient occlusion) and a little bump.

Coordinates are world-space metres, so patterns line up across objects and
stay the same size everywhere:
  * "wall" mapping uses (x + y, z): right for walls that face X or Y
  * "ground" mapping uses (x, y)
Each maker takes a spec dict from the location palette.
"""

import bpy

# --------------------------------------------------------------------------
# node-graph helpers
# --------------------------------------------------------------------------


class G:
    """Tiny wrapper around a material node tree."""

    def __init__(self, mat):
        if hasattr(mat, "use_nodes"):
            try:
                mat.use_nodes = True
            except Exception:
                pass
        self.nt = mat.node_tree
        for n in list(self.nt.nodes):
            self.nt.nodes.remove(n)
        self.x = 0

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        n.location = (self.x, 0)
        self.x += 200
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, out, inp):
        self.nt.links.new(out, inp)

    # sockets by name, skipping the hidden ones (Mix / Math nodes reuse names)
    @staticmethod
    def i(node, name, nth=0):
        hits = [s for s in node.inputs if s.name == name and getattr(s, "enabled", True)]
        return hits[nth]

    @staticmethod
    def o(node, name):
        hits = [s for s in node.outputs if s.name == name and getattr(s, "enabled", True)]
        return hits[0]

    def val(self, sock_or_value, inp):
        if isinstance(sock_or_value, bpy.types.NodeSocket):
            self.link(sock_or_value, inp)
        else:
            inp.default_value = sock_or_value

    # -- building blocks --------------------------------------------------
    def coords(self, mapping):
        geo = self.node("ShaderNodeNewGeometry")
        sep = self.node("ShaderNodeSeparateXYZ")
        self.link(self.o(geo, "Position"), self.i(sep, "Vector"))
        com = self.node("ShaderNodeCombineXYZ")
        if mapping == "ground":
            self.link(self.o(sep, "X"), self.i(com, "X"))
            self.link(self.o(sep, "Y"), self.i(com, "Y"))
        else:
            add = self.math("ADD", self.o(sep, "X"), self.o(sep, "Y"))
            self.link(add, self.i(com, "X"))
            self.link(self.o(sep, "Z"), self.i(com, "Y"))
        return self.o(com, "Vector"), self.o(sep, "Z"), geo

    def math(self, op, a, b=0.0, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.val(a, n.inputs[0])
        self.val(b, n.inputs[1])
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.val(fac, self.i(n, "Factor"))
        self.val(a if not isinstance(a, tuple) else (*a, 1), self.i(n, "A"))
        self.val(b if not isinstance(b, tuple) else (*b, 1), self.i(n, "B"))
        return self.o(n, "Result")

    def noise(self, vec, scale, detail=3.0, rough=0.55):
        n = self.node("ShaderNodeTexNoise")
        self.link(vec, self.i(n, "Vector"))
        self.i(n, "Scale").default_value = scale
        self.i(n, "Detail").default_value = detail
        self.i(n, "Roughness").default_value = rough
        return self.o(n, "Factor")

    def ramp(self, fac, stops):
        """stops: [(pos, (r, g, b))...]"""
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        while len(cr.elements) > len(stops):
            cr.elements.remove(cr.elements[-1])
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for el, (p, c) in zip(cr.elements, stops):
            el.position = p
            el.color = (*c, 1)
        self.link(fac, self.i(n, "Factor"))
        return self.o(n, "Color")

    def maprange(self, v, a, b, c, d):
        n = self.node("ShaderNodeMapRange", clamp=True)
        self.val(v, self.i(n, "Value"))
        self.i(n, "From Min").default_value = a
        self.i(n, "From Max").default_value = b
        self.i(n, "To Min").default_value = c
        self.i(n, "To Max").default_value = d
        return self.o(n, "Result")

    def gray(self, v):
        n = self.node("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            self.val(v, self.i(n, ch))
        return self.o(n, "Color")

    def finish(self, color, rough, height=None, bump=0.15, bump_dist=0.02):
        p = self.node("ShaderNodeBsdfPrincipled")
        self.link(color, self.i(p, "Base Color"))
        self.val(rough, self.i(p, "Roughness"))
        if height is not None:
            bn = self.node("ShaderNodeBump")
            self.i(bn, "Strength").default_value = bump
            self.i(bn, "Distance").default_value = bump_dist
            self.link(height, self.i(bn, "Height"))
            self.link(self.o(bn, "Normal"), self.i(p, "Normal"))
        out = self.node("ShaderNodeOutputMaterial")
        self.link(self.o(p, "BSDF"), self.i(out, "Surface"))
        return p


def painterly(g, color, vec, z, spec):
    """Shared 'brushwork': soft colour drift, grime near the ground, AO."""
    drift = g.noise(vec, spec.get("drift_scale", 0.35), 2.0, 0.5)
    drift_mul = g.ramp(drift, [(0.3, spec.get("drift_dark", (0.78, 0.76, 0.8))),
                               (0.7, spec.get("drift_light", (1.12, 1.08, 1.0)))])
    color = g.mix(1.0, color, drift_mul, "MULTIPLY")
    blotch = g.noise(vec, spec.get("blotch_scale", 2.5), 4.0, 0.6)
    blotch_mul = g.ramp(blotch, [(0.45, (0.88, 0.88, 0.88)), (0.6, (1.0, 1.0, 1.0))])
    color = g.mix(1.0, color, blotch_mul, "MULTIPLY")
    if spec.get("grime_h", 0) > 0:
        gr = g.maprange(z, 0.0, spec["grime_h"], spec.get("grime", 0.55), 1.0)
        color = g.mix(1.0, color, g.gray(gr), "MULTIPLY")
    ao = g.node("ShaderNodeAmbientOcclusion")
    g.i(ao, "Distance").default_value = spec.get("ao_dist", 0.6)
    aof = g.maprange(g.o(ao, "AO"), 0.0, 1.0, spec.get("ao_dark", 0.45), 1.0)
    color = g.mix(1.0, color, g.gray(aof), "MULTIPLY")
    return color


def _brick_node(g, vec, c1, c2, mortar, w, h, mortar_size, offset=0.5, bias=0.0):
    b = g.node("ShaderNodeTexBrick", offset=offset)
    g.link(vec, g.i(b, "Vector"))
    g.i(b, "Color1").default_value = (*c1, 1)
    g.i(b, "Color2").default_value = (*c2, 1)
    g.i(b, "Mortar").default_value = (*mortar, 1)
    g.i(b, "Scale").default_value = 1.0
    g.i(b, "Mortar Size").default_value = mortar_size
    g.i(b, "Mortar Smooth").default_value = 0.3
    g.i(b, "Bias").default_value = bias
    g.i(b, "Brick Width").default_value = w
    g.i(b, "Row Height").default_value = h
    return g.o(b, "Color"), g.o(b, "Factor")


# --------------------------------------------------------------------------
# material makers
# --------------------------------------------------------------------------


def brick_wall(name, s):
    """Running-bond brick, flat roof colour on up-facing faces."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    vec, z, geo = g.coords("wall")
    col, fac = _brick_node(g, vec, s["c1"], s["c2"], s.get("mortar", (0.25, 0.22, 0.19)),
                           s.get("w", 0.23), s.get("h", 0.077), s.get("mortar_size", 0.009))
    col = painterly(g, col, vec, z, {"grime_h": 2.2, "grime": 0.6, **s})
    # flat roofs: tar paper
    nz = g.node("ShaderNodeSeparateXYZ")
    g.link(g.o(geo, "Normal"), g.i(nz, "Vector"))
    up = g.math("GREATER_THAN", g.o(nz, "Z"), 0.5)
    gvec, _, _ = g.coords("ground")
    roof = g.mix(g.noise(gvec, 1.5), s.get("roof", (0.05, 0.05, 0.06)),
                 s.get("roof2", (0.08, 0.075, 0.08)))
    col = g.mix(up, col, roof)
    g.finish(col, 0.85, fac, bump=0.25, bump_dist=0.01)
    mat.diffuse_color = (*s["c1"], 1)
    return mat


def boards(name, s):
    """Horizontal clapboard / plank siding."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    vec, z, _ = g.coords("wall")
    col, fac = _brick_node(g, vec, s["c1"], s["c2"], s.get("gap", (0.05, 0.05, 0.05)),
                           s.get("w", 3.0), s.get("h", 0.2), 0.012, offset=0.37)
    col = painterly(g, col, vec, z, {"grime_h": 1.8, **s})
    g.finish(col, 0.8, fac, bump=0.3, bump_dist=0.015)
    mat.diffuse_color = (*s["c1"], 1)
    return mat


def cobbles(name, s):
    """Rounded cobbles (Voronoi cells) with dark grout and slight sheen."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    vec, z, _ = g.coords("ground")
    sc = g.node("ShaderNodeVectorMath", operation="MULTIPLY")
    g.link(vec, sc.inputs[0])
    sc.inputs[1].default_value = (1.0, 1.6, 1.0)  # stones a bit longer along X
    v2 = sc.outputs[0]
    edge = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g.link(v2, g.i(edge, "Vector"))
    g.i(edge, "Scale").default_value = s.get("scale", 4.5)
    cell = g.node("ShaderNodeTexVoronoi", feature="F1")
    g.link(v2, g.i(cell, "Vector"))
    g.i(cell, "Scale").default_value = s.get("scale", 4.5)
    bw = g.node("ShaderNodeRGBToBW")
    g.link(g.o(cell, "Color"), bw.inputs[0])
    stone = g.ramp(bw.outputs[0], [(0.1, s["c1"]), (0.9, s["c2"])])
    d = g.o(edge, "Distance")
    grout = g.maprange(d, 0.0, s.get("grout", 0.07), 0.0, 1.0)
    col = g.mix(grout, s.get("grout_c", (0.01, 0.01, 0.012)), stone)
    col = painterly(g, col, vec, z, {"drift_scale": 0.15, **s})
    rough = g.maprange(d, 0.0, 0.12, 0.9, s.get("rough", 0.45))
    g.finish(col, rough, g.maprange(d, 0.0, 0.18, 0.0, 1.0), bump=0.25, bump_dist=0.02)
    mat.diffuse_color = (*s["c1"], 1)
    return mat


def flagstones(name, s):
    """Big square paving flags with thin joints."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    vec, z, _ = g.coords("ground")
    col, fac = _brick_node(g, vec, s["c1"], s["c2"], s.get("joint", (0.05, 0.05, 0.05)),
                           s.get("size", 0.9), s.get("size", 0.9), 0.018, offset=0.5)
    col = painterly(g, col, vec, z, {"blotch_scale": 1.2, **s})
    g.finish(col, 0.75, fac, bump=0.3, bump_dist=0.01)
    mat.diffuse_color = (*s["c1"], 1)
    return mat


def dressed_stone(name, s):
    """Cut stone: big blocks, faint joints (curbs, sills, cornices)."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    vec, z, _ = g.coords("wall")
    col, fac = _brick_node(g, vec, s["c1"], s["c2"], s.get("joint", (0.16, 0.15, 0.14)),
                           s.get("w", 1.1), s.get("h", 0.45), 0.01)
    col = painterly(g, col, vec, z, {"grime_h": 1.2, "grime": 0.7, **s})
    g.finish(col, 0.8, fac, bump=0.15, bump_dist=0.01)
    mat.diffuse_color = (*s["c1"], 1)
    return mat


def wood(name, s):
    """Planks with grain (crates, barrels, benches, carts)."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    vec, z, _ = g.coords("wall")
    col, fac = _brick_node(g, vec, s["c1"], s["c2"], s.get("gap", (0.03, 0.02, 0.012)),
                           s.get("w", 1.4), s.get("h", 0.14), 0.01, offset=0.3)
    wave = g.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y")
    g.link(vec, g.i(wave, "Vector"))
    g.i(wave, "Scale").default_value = 6.0
    g.i(wave, "Distortion").default_value = 6.0
    g.i(wave, "Detail").default_value = 3.0
    grain = g.ramp(g.o(wave, "Factor"), [(0.2, (0.8, 0.78, 0.76)), (0.8, (1.05, 1.0, 0.95))])
    col = g.mix(1.0, col, grain, "MULTIPLY")
    col = painterly(g, col, vec, z, {"ao_dist": 0.3, **s})
    g.finish(col, 0.7, fac, bump=0.3, bump_dist=0.01)
    mat.diffuse_color = (*s["c1"], 1)
    return mat


MAKERS = {
    "brick": brick_wall,
    "boards": boards,
    "cobbles": cobbles,
    "flagstones": flagstones,
    "stone": dressed_stone,
    "wood": wood,
}
