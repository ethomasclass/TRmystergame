"""Which part of the body every pixel of a pose belongs to, from the 3D model (for colour matching the painted 2D sheets).
  BMC_STYLE=ink BMC_CHAR=morgan blender -b -P region_frames.py -- --out <dir> --anims idle,walk
Writes <anim>_<facing>_<frame>.png, 480 px. Channels are 0 or 1: R shoes, G legs, B coat/jacket, RG hands, RB face, GB hat, RGB shirt and tie."""
import argparse, os, sys
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import template_sheet as ts  # noqa: E402
import paint_template as pt  # noqa: E402
argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[argv.index("--out") + 1]; os.makedirs(out, exist_ok=True); anims = argv[argv.index("--anims") + 1].split(",")
COL = dict(shoes=(1, 0, 0), legs=(0, 1, 0), coat=(0, 0, 1), hand=(1, 1, 0), face=(1, 0, 1), hat=(0, 1, 1), shirt=(1, 1, 1))
body, rig, nb = ts.setup(2, painted=pt.clay)


def islands(me):
    p = list(range(len(me.vertices)))
    def f(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for e in me.edges: p[f(e.vertices[0])] = f(e.vertices[1])
    return [f(i) for i in range(len(p))]


ids = bpy.data.materials.new("ids"); ids.use_nodes = True; nt = ids.node_tree; nt.nodes.clear()
at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "region"; em = nt.nodes.new("ShaderNodeEmission"); o_ = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(at.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o_.inputs[0])
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render: continue
    me, n = o.data, o.name
    z = [(o.matrix_world @ v.co).z for v in me.vertices]
    if "shoes" in n: reg = ["shoes"] * len(z)
    elif n == "coat_skirt": reg = ["coat"] * len(z)
    elif n == "Human":
        g = {x.index: x.name for x in o.vertex_groups}; reg = []
        for v in me.vertices:
            hand = sum(w.weight for w in v.groups if g[w.group].startswith(("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")))
            reg.append("hand" if hand > 0.3 else "face" if z[v.index] > max(z) * 0.8 else "legs")
    elif "suit" in n or "clothes" in n:
        isl = islands(me); ext = {}
        for i, r in enumerate(isl): a = ext.setdefault(r, [9, -9, 0]); a[0] = min(a[0], z[i]); a[1] = max(a[1], z[i]); a[2] += 1
        top = max(a[1] for a in ext.values()); big = max((r for r in ext if ext[r][1] > top * 0.75), key=lambda r: ext[r][2])
        reg = ["legs" if ext[r][1] < top * 0.75 else "coat" if r == big or ext[r][0] < top * 0.62 and ext[r][2] > 150 else "shirt" for r in isl]
        print("@R", n, {r: [round(x, 2) for x in a] for r, a in ext.items() if a[2] > 60})
    elif o.vertex_groups.get("head"): reg = ["hat"] * len(z)
    else: reg = ["coat"] * len(z)
    ca = me.color_attributes.new("region", "FLOAT_COLOR", "POINT")
    for i, r in enumerate(reg): ca.data[i].color = (*COL[r], 1)
    for k, m in enumerate(me.materials):
        if m and m.name.startswith("clay"): me.materials[k] = ids
sc = bpy.context.scene
sc.render.use_freestyle = False; sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
nb.hide_render = True
ts.FRAME = 240
_cam = ts.cs.setup_sprite_camera
ts.cs.setup_sprite_camera = lambda v, fp, an: _cam(v, fp, (an[0], an[1] - 20 * 2))
for an in anims:
    for d in (6, 5, 4, 3, 2):
        ts.run(argparse.Namespace(scale=2, out=out, anims=an, dirs=f"{d}-{d}", turnaround=False), rig, nb)
