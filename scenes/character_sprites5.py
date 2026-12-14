"""Round 5 sprites: the same rigs and sheets as character_sprites.py, but no ink
outline and soft painted shading lit like the Round 5 street (warm arc-lamp key,
teal-violet shadow, warm rim).  Leaves character_sprites.py untouched.

  blender -b -P BullMooseCase/scenes/character_sprites5.py -- --char detective
Writes prototype/assets/r5/<char>.png/.json.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import character_sprites as cs  # noqa: E402

cs.LOOKS["r5"] = {"outline": 0.0, "ink": (0, 0, 0),
                  "stops": ((0.0, (0.15, 0.18, 0.26)), (0.32, (0.34, 0.35, 0.42)),
                            (0.62, (0.62, 0.56, 0.5)), (0.9, (0.92, 0.74, 0.52))),
                  "rim": ((0.30, 0.19, 0.07), 0.6)}


def toon_mat(name, rgb, bands=None):
    mat = cs.bpy.data.materials.new(name)
    g = cs.kit.painted_materials.G(mat)
    d = g.node("ShaderNodeBsdfDiffuse")
    s2r = g.node("ShaderNodeShaderToRGB")
    g.link(g.o(d, "BSDF"), g.i(s2r, "Shader"))
    bw = g.node("ShaderNodeRGBToBW")
    g.link(g.o(s2r, "Color"), bw.inputs[0])
    # a little paint-dab noise in the light value, so big areas are not flat
    tc = g.node("ShaderNodeTexCoord")
    n = g.node("ShaderNodeTexNoise")
    g.link(g.o(tc, "Object"), g.i(n, "Vector"))
    g.i(n, "Scale").default_value = 9.0
    val = g.math("ADD", bw.outputs[0], g.math("MULTIPLY", g.math("SUBTRACT", g.o(n, "Factor"), 0.5), 0.18))
    ramp = g.node("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    els = ramp.color_ramp.elements
    stops = cs.LOOK["stops"]
    while len(els) < len(stops):
        els.new(0.5)
    for el, (pos, c) in zip(els, stops):
        el.position = pos
        el.color = (*c, 1)
    g.link(val, g.i(ramp, "Factor"))
    col = g.mix(1.0, (*rgb,), g.o(ramp, "Color"), "MULTIPLY")
    rc, cut = cs.LOOK["rim"]
    lw = g.node("ShaderNodeLayerWeight")
    g.i(lw, "Blend").default_value = 0.5
    edge = g.maprange(g.o(lw, "Facing"), cut, cut + 0.15, 0.0, 1.0)
    col = g.mix(edge, col, (*rc,), "ADD")
    em = g.node("ShaderNodeEmission")
    g.link(col, g.i(em, "Color"))
    out = g.node("ShaderNodeOutputMaterial")
    g.link(g.o(em, "Emission"), g.i(out, "Surface"))
    return mat


cs.toon_mat = toon_mat
cs.outline = lambda obj, ink, thickness: None
if "--look" not in sys.argv:
    sys.argv += ["--look", "r5"]
cs.main()
