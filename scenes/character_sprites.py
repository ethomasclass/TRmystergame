"""Toon character sprite sheets for the Bull Moose Case.

Builds a simple low-poly figure (body parts + walk cycle), lights it with
flat toon bands and an ink outline (inverted hull), and renders it through
the SAME isometric orthographic camera as a location, at the same pixels
per metre, so sprites drop straight onto that location's background.

Run headless:
  blender -b -P BullMooseCase/scenes/character_sprites.py -- --char detective
  blender -b -P BullMooseCase/scenes/character_sprites.py -- --char bystander --idle-only

Output (default BullMooseCase/prototype/assets/):
  <char>.png   sheet: rows = 8 directions, cols = idle + walk frames
  <char>.json  frame size, anchor (foot pixel), direction order, fps
Directions are screen angles, counter-clockwise from screen-right:
  0 = E (right), 1 = NE, 2 = N (up the screen), ... 6 = S (toward the viewer).
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blockout_kit as kit  # noqa: E402

ROOT = os.path.dirname(HERE)

# --------------------------------------------------------------------------
# character designs (metres; model faces local +X, feet at z = 0)
# adults ~7.5 heads tall
# --------------------------------------------------------------------------

CHARACTERS = {
    "detective": {
        "height": 1.82,
        "colors": {
            "coat": (0.45, 0.31, 0.15), "coat_dark": (0.22, 0.14, 0.07),
            "trousers": (0.05, 0.05, 0.06), "shoes": (0.02, 0.015, 0.012),
            "skin": (0.62, 0.40, 0.28), "hat": (0.03, 0.025, 0.025),
            "band": (0.12, 0.03, 0.02),
        },
        "coat_len": 0.62,      # how far the coat skirt comes down from the waist
        "hat": "derby",
    },
    "bystander": {
        "height": 1.74,
        "colors": {
            "coat": (0.10, 0.12, 0.18), "coat_dark": (0.05, 0.06, 0.09),
            "trousers": (0.12, 0.10, 0.08), "shoes": (0.03, 0.02, 0.015),
            "skin": (0.60, 0.40, 0.30), "hat": (0.12, 0.10, 0.08),
            "band": (0.08, 0.07, 0.06),
        },
        "coat_len": 0.15,
        "hat": "cap",
    },
}

# --------------------------------------------------------------------------
# toon material + ink outline
# --------------------------------------------------------------------------


# "plain" = the original look; "npr" = painted look matching npr_look.py
LOOKS = {
    "plain": {"bands": ((0.0, 0.5), (0.3, 0.8), (0.65, 1.05)),
              "ink": (0.01, 0.008, 0.006), "outline": 0.016},
    "npr": {"bands": ((0.0, (0.40, 0.34, 0.62)),    # violet shadow
                      (0.3, (0.78, 0.74, 0.84)),    # cool mid (moonlight)
                      (0.65, (1.10, 0.98, 0.84))),  # warm lamplit side
            "ink": (0.065, 0.035, 0.02), "outline": 0.022},
    "npr3": {"bands": ((0.0, (0.34, 0.34, 0.50)),   # slate shadow
                       (0.3, (0.74, 0.72, 0.78)),   # moonlit mid
                       (0.65, (1.12, 0.96, 0.74))), # ochre gaslit side
             "ink": (0.045, 0.028, 0.02), "outline": 0.026,
             "rim": ((0.42, 0.28, 0.10), 0.62)},     # warm edge light so figures pop off the street
}
LOOK = LOOKS["plain"]


def toon_mat(name, rgb, bands=None):
    bands = bands or LOOK["bands"]
    mat = bpy.data.materials.new(name)
    g = kit.painted_materials.G(mat)
    d = g.node("ShaderNodeBsdfDiffuse")
    s2r = g.node("ShaderNodeShaderToRGB")
    g.link(g.o(d, "BSDF"), g.i(s2r, "Shader"))
    bw = g.node("ShaderNodeRGBToBW")
    g.link(g.o(s2r, "Color"), bw.inputs[0])
    ramp = g.node("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    while len(els) < len(bands):
        els.new(0.5)
    for el, (pos, v) in zip(els, bands):
        el.position = pos
        el.color = (*v, 1) if isinstance(v, tuple) else (v, v, v, 1)
    g.link(bw.outputs[0], g.i(ramp, "Factor"))
    col = g.mix(1.0, (*rgb,), g.o(ramp, "Color"), "MULTIPLY")
    if LOOK.get("rim"):
        rc, cut = LOOK["rim"]
        lw = g.node("ShaderNodeLayerWeight")
        g.i(lw, "Blend").default_value = 0.5
        edge = g.math("GREATER_THAN", g.o(lw, "Facing"), cut)
        col = g.mix(edge, col, (*rc,), "ADD")
    em = g.node("ShaderNodeEmission")
    g.link(col, g.i(em, "Color"))
    out = g.node("ShaderNodeOutputMaterial")
    g.link(g.o(em, "Emission"), g.i(out, "Surface"))
    return mat


def ink_mat():
    mat = bpy.data.materials.new("ink")
    g = kit.painted_materials.G(mat)
    em = g.node("ShaderNodeEmission")
    g.i(em, "Color").default_value = (*LOOK["ink"], 1)
    out = g.node("ShaderNodeOutputMaterial")
    g.link(g.o(em, "Emission"), g.i(out, "Surface"))
    mat.use_backface_culling = True
    return mat


def outline(obj, ink, thickness):
    """Inverted hull: a flipped, slightly fatter shell drawn only from behind."""
    obj.data.materials.append(ink)
    mod = obj.modifiers.new("ink", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = len(obj.data.materials) - 1


# --------------------------------------------------------------------------
# body parts
# --------------------------------------------------------------------------


def part(name, bm_builder, mat, coll, root, pivot=(0, 0, 0)):
    bm = bmesh.new()
    bm_builder(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    obj.location = pivot
    obj.parent = root
    coll.objects.link(obj)
    return obj


def cyl(r1, r2, z0, z1, seg=10, sx=1.0, sy=1.0):
    def b(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2,
                              depth=abs(z1 - z0))
        for v in bm.verts:
            v.co.z += (z0 + z1) / 2
            v.co.x *= sx
            v.co.y *= sy
    return b


def blk(sx, sy, sz, cx=0, cy=0, cz=0):
    def b(bm):
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx + cx, v.co.y * sy + cy, v.co.z * sz + cz))
    return b


def ball(r, sx=1.0, sy=1.0, sz=1.0, cz=0.0, cx=0.0):
    def b(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx + cx, v.co.y * sy, v.co.z * sz + cz))
    return b


def build_character(spec, coll):
    H = spec["height"]
    k = H / 1.82                      # everything below is drawn for 1.82 m
    c = spec["colors"]
    M = {key: toon_mat(f"T_{key}", rgb) for key, rgb in c.items()}
    ink = ink_mat()
    root = bpy.data.objects.new("root", None)
    coll.objects.link(root)
    rig = {"root": root}

    hip_z, sh_z = 0.90 * k, 1.47 * k
    leg_len = hip_z - 0.06 * k
    # legs (pivot at hip, hanging down) + shoes
    for side, y in (("L", 0.1 * k), ("R", -0.1 * k)):
        leg = part(f"leg{side}", cyl(0.075 * k, 0.06 * k, -leg_len, 0), M["trousers"], coll, root,
                   (0, y, hip_z))
        shoe = part(f"shoe{side}", blk(0.27 * k, 0.11 * k, 0.08 * k, 0.05 * k, 0, -leg_len - 0.02 * k),
                    M["shoes"], coll, root, (0, y, hip_z))
        shoe.parent = leg
        shoe.location = (0, 0, 0)
        rig[f"leg{side}"] = leg
    # torso: coat from skirt hem to shoulders, a little flatter front-to-back
    hem = hip_z - spec["coat_len"] * k
    torso = part("torso", cyl(0.31 * k, 0.21 * k, hem, sh_z, 12, sx=0.75), M["coat"], coll, root)
    part("belt", cyl(0.235 * k, 0.235 * k, hip_z + 0.08 * k, hip_z + 0.13 * k, 12, sx=0.74),
         M["coat_dark"], coll, root)
    part("collar", cyl(0.2 * k, 0.11 * k, sh_z - 0.02 * k, sh_z + 0.09 * k, 12, sx=0.8),
         M["coat_dark"], coll, root)
    # head, nose
    head_z = sh_z + 0.2 * k
    part("head", ball(0.115 * k, 0.95, 0.9, 1.08, head_z), M["skin"], coll, root)
    part("nose", blk(0.05 * k, 0.03 * k, 0.04 * k, 0.11 * k, 0, head_z - 0.01 * k), M["skin"], coll, root)
    # hat
    if spec["hat"] == "derby":
        part("brim", cyl(0.17 * k, 0.17 * k, head_z + 0.06 * k, head_z + 0.08 * k, 16),
             M["hat"], coll, root)
        part("crown", ball(0.12 * k, 1.0, 1.0, 0.85, head_z + 0.09 * k), M["hat"], coll, root)
        part("hatband", cyl(0.122 * k, 0.122 * k, head_z + 0.08 * k, head_z + 0.11 * k, 16),
             M["band"], coll, root)
    else:  # flat cap
        part("cap", ball(0.13 * k, 1.05, 1.0, 0.45, head_z + 0.07 * k), M["hat"], coll, root)
        part("peak", blk(0.12 * k, 0.2 * k, 0.02 * k, 0.12 * k, 0, head_z + 0.07 * k), M["hat"], coll, root)
    # arms (pivot at shoulder), hands
    arm_len = 0.6 * k
    for side, y in (("L", 0.25 * k), ("R", -0.25 * k)):
        arm = part(f"arm{side}", cyl(0.065 * k, 0.055 * k, -arm_len, 0), M["coat"], coll, root,
                   (0, y, sh_z - 0.04 * k))
        hand = part(f"hand{side}", ball(0.048 * k, cz=-arm_len - 0.03 * k), M["skin"], coll, root,
                    (0, y, sh_z - 0.04 * k))
        hand.parent = arm
        hand.location = (0, 0, 0)
        rig[f"arm{side}"] = arm
    rig["torso"] = torso

    thick = LOOK["outline"] * k
    for o in coll.objects:
        if o.type == "MESH":
            outline(o, ink, thick)
    return rig


def pose(rig, phase, walking):
    """phase 0..1 through one stride (two steps)."""
    a = math.sin(phase * 2 * math.pi) if walking else 0.0
    rig["legL"].rotation_euler = (0, math.radians(25) * a, 0)
    rig["legR"].rotation_euler = (0, -math.radians(25) * a, 0)
    rig["armL"].rotation_euler = (math.radians(-9), -math.radians(24) * a, 0)
    rig["armR"].rotation_euler = (math.radians(9), math.radians(24) * a, 0)
    bob = 0.025 * abs(math.cos(phase * 2 * math.pi)) if walking else 0.0
    rig["root"].location.z = bob


# --------------------------------------------------------------------------
# camera matched to a location view
# --------------------------------------------------------------------------


def screen_frame(rot_x, rot_z):
    """Ground directions that read as screen-right and screen-up."""
    R = Matrix.Rotation(math.radians(rot_z), 3, "Z") @ Matrix.Rotation(math.radians(rot_x), 3, "X")
    right = R @ Vector((1, 0, 0))
    fwd = R @ Vector((0, 0, -1))
    up_ground = Vector((fwd.x, fwd.y, 0)).normalized()  # away from camera = up the screen
    return Vector((right.x, right.y, 0)).normalized(), up_ground, R


def setup_sprite_camera(view, frame_px, anchor_px):
    scene = bpy.context.scene
    ppm = view["resolution"][0] / view["ortho_scale"]
    cam = bpy.data.cameras.new("SpriteCam")
    cam.type = "ORTHO"
    cam.ortho_scale = frame_px / ppm
    obj = bpy.data.objects.new("SpriteCam", cam)
    _, _, R = screen_frame(view["rot_x"], view["rot_z"])
    obj.rotation_euler = (math.radians(view["rot_x"]), 0, math.radians(view["rot_z"]))
    cam_up = R @ Vector((0, 1, 0))
    cam_right = R @ Vector((1, 0, 0))
    # put the feet (world origin) at anchor_px inside the frame
    dx = (anchor_px[0] - frame_px / 2) / ppm
    dy = (frame_px / 2 - anchor_px[1]) / ppm
    center = -(cam_right * dx) - (cam_up * dy)
    back = R @ Vector((0, 0, 1))
    obj.location = center + back * 20
    cam.clip_end = 60
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.resolution_x = scene.render.resolution_y = frame_px
    scene.render.resolution_percentage = 100
    return ppm


def render_frame(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def load_rgba(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]  # top row first


def save_rgba(arr, path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("sheet", w, h, alpha=True)
    img.pixels.foreach_set(arr[::-1].ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--char", default="detective", choices=sorted(CHARACTERS))
    ap.add_argument("--location", default="gilpatrick")
    ap.add_argument("--camera", default="close")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--frame-px", type=int, default=160)
    ap.add_argument("--idle-only", action="store_true")
    ap.add_argument("--look", default="plain", choices=sorted(LOOKS))
    ap.add_argument("--out", default=None, help="default prototype/assets[/npr]")
    a = ap.parse_args(argv)
    global LOOK
    LOOK = LOOKS[a.look]
    if a.out is None:
        a.out = os.path.join(ROOT, "prototype", "assets", *([a.look] if a.look != "plain" else []))
    os.makedirs(a.out, exist_ok=True)

    loc_mod = __import__(a.location)
    view = loc_mod.LOCATION["cameras"][a.camera]

    kit.reset_scene()
    scene = bpy.context.scene
    kit.setup_render(16)
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    coll = kit.get_collection("Character")
    rig = build_character(CHARACTERS[a.char], coll)
    # key light from the camera's upper left, like the location's lamps
    sun = bpy.data.lights.new("key", "SUN")
    sun.energy = 4.0
    so = bpy.data.objects.new("key", sun)
    so.rotation_euler = (math.radians(50), 0, math.radians(-20))
    scene.collection.objects.link(so)

    fp = a.frame_px
    anchor = (fp // 2, fp - 12)
    ppm = setup_sprite_camera(view, fp, anchor)
    right, up, _ = screen_frame(view["rot_x"], view["rot_z"])

    dirs = 1 if a.idle_only else 8
    cols = 1 if a.idle_only else 1 + a.frames
    tmp = os.path.join(a.out, "_frames")
    os.makedirs(tmp, exist_ok=True)
    sheet = np.zeros((dirs * fp, cols * fp, 4), dtype=np.float32)
    dir_list = [6] if a.idle_only else list(range(8))  # idle-only faces the viewer
    for row, d in enumerate(dir_list):
        th = math.radians(45 * d)
        face = right * math.cos(th) + up * math.sin(th)
        rig["root"].rotation_euler = (0, 0, math.atan2(face.y, face.x))
        for col in range(cols):
            walking = col > 0
            pose(rig, (col - 1) / a.frames if walking else 0.0, walking)
            p = os.path.join(tmp, f"{a.char}_{d}_{col}.png")
            render_frame(p)
            sheet[row * fp:(row + 1) * fp, col * fp:(col + 1) * fp] = load_rgba(p)
    out_png = os.path.join(a.out, f"{a.char}.png")
    save_rgba(sheet, out_png)
    meta = {
        "frame": fp, "anchor": anchor, "cols": cols, "rows": dirs,
        "directions": dir_list, "idle_col": 0, "walk_cols": list(range(1, cols)),
        "fps": 10, "pixels_per_metre": ppm, "height_m": CHARACTERS[a.char]["height"],
        "view": {"rot_x": view["rot_x"], "rot_z": view["rot_z"]},
    }
    with open(os.path.join(a.out, f"{a.char}.json"), "w") as f:
        json.dump(meta, f, indent=1)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)
    print(f"[sprites] {a.char}: {dirs}x{cols} frames of {fp}px -> {out_png}")


if __name__ == "__main__":
    main()
