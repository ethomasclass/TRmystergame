"""Hotel Gilpatrick street, Round 5 look (painted materials, no ink).

Same street layout and story points as gilpatrick.py, rebuilt to the look-dev
standard and to the research (1910s print, Wisconsin Historical Society
WHI 53378, used as reference only):
  * the hotel: five storeys of pale rough-faced stone, Romanesque, a round
    corner turret with battlements, battlemented parapet, three great arches
    over floors 3-4 with iron balconies, fire escapes, plate-glass ground floor
    with gilt lettering, an entrance canopy lettered HOTEL GILPATRICK, a roof
    pennant with the hotel's name
  * Third Street (street A) with streetcar tracks, trolley poles, span and
    contact wires, a streetcar; electric arc lamps on iron posts
  * across the street, Rollfink's saloon; brick neighbours from the module kit
  * the open touring car at the kerb, a crowd in the street, dark around the car
  * imported CC0 props (CREDITS.md), posters, moss, dirt, litter, mirror puddles

  blender -b -P BullMooseCase/scenes/gilpatrick5.py -- [--camera close|wide] [--passes beauty,depth,walkmask]
Writes renders/gilpatrick5/<camera>/ and, for the close camera, the game data
in prototype/assets/gilpatrick5/ (beauty, walkmask, depth16, scene.json).
"""
import argparse
import json
import math
import os
import random
import shutil
import sys
import time

import bmesh
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "assets"))
import blockout_kit as kit  # noqa: E402
import painted_assets as pa  # noqa: E402
import dressing  # noqa: E402
from painted_materials import G  # noqa: E402
import gilpatrick as old  # noqa: E402  (layout, story points, cameras)

LOC = {
    "name": "gilpatrick5",
    "cameras": {"close": old.LOCATION["cameras"]["close"],
                "wide": dict(old.LOCATION["cameras"]["wide"], target=(-7.0, -5.0, 10.0), ortho_scale=62.0),
                # scrolling playfield for the follow camera: same 87.27 px/m as "close", 2x2 screens
                "map": dict(old.LOCATION["cameras"]["close"], target=(-7.0, -5.5, 2.2), ortho_scale=44.0,
                            resolution=(3840, 2160))},
    "story_points": old.LOCATION["story_points"],
    "depth_near": 45.0,
    "depth_far": 120.0,
}
CURB = 0.18
CAR = (-5.0, -5.0)
TRACKS = (-8.0, -11.0)
CAMERA = "close"


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------

def materials():
    pa.SIMPLE.update({"small": 0.08, "scale_mul": 0.3, "joints": 0.45})
    M = pa.materials()
    pa.r2_materials(M)
    M["glass_int"] = pa.interior_glass()
    M["glass_shop"] = M["glass_int"].copy()
    M["glass_shop"].name = "A_glass_shop"
    for n in M["glass_shop"].node_tree.nodes:
        if "Emission Strength" in n.inputs:
            n.inputs["Emission Strength"].default_value *= 0.45
        if n.bl_idname == "ShaderNodeEmission":
            n.inputs["Strength"].default_value *= 0.45
    M["wet"] = pa.wet_puddle_mat()

    def ashlar(g, obj, pos):   # big rough-faced stone blocks
        sep = g.node("ShaderNodeSeparateXYZ")
        g.link(pos, g.i(sep, "Vector"))
        com = g.node("ShaderNodeCombineXYZ")
        g.link(g.math("ADD", g.o(sep, "X"), g.o(sep, "Y")), g.i(com, "X"))
        g.link(g.o(sep, "Z"), g.i(com, "Y"))
        b = g.node("ShaderNodeTexBrick")
        g.link(g.o(com, "Vector"), g.i(b, "Vector"))
        g.i(b, "Scale").default_value = 1.0
        g.i(b, "Mortar Size").default_value = 0.025
        g.i(b, "Mortar Smooth").default_value = 0.5
        g.i(b, "Brick Width").default_value = 1.1
        g.i(b, "Row Height").default_value = 0.42
        g.i(b, "Color1").default_value = (0.9, 0.9, 0.9, 1)
        g.i(b, "Color2").default_value = (0.75, 0.75, 0.75, 1)
        return g.math("MULTIPLY", g.o(b, "Factor"), 0.75), (0.10, 0.09, 0.075)
    M["ashlar"] = pa.painted("A_ashlar", (0.14, 0.128, 0.106), (0.19, 0.172, 0.142), (0.26, 0.236, 0.195),
                             stretch=(1, 3, 3), pattern=ashlar, top=0.3)
    M["ashlar_dark"] = pa.painted("A_ashlar_dark", (0.10, 0.09, 0.075), (0.18, 0.165, 0.14),
                                  (0.26, 0.24, 0.2), stretch=(1, 3, 3), pattern=ashlar, top=0.25)
    M["gold"] = kit.flat_mat("A_gilt", (0.55, 0.36, 0.1), rough=0.35)
    M["arc"] = kit.emission_mat("A_arc_globe", (1.0, 0.86, 0.66), 6.0)
    M["coat"] = [pa.painted(f"A_coat{i}", tuple(c * 0.5 for c in rgb), rgb, tuple(min(1, c * 1.6) for c in rgb),
                            stretch=(1, 1, 3), top=0.25)
                 for i, rgb in enumerate([(0.03, 0.03, 0.035), (0.05, 0.04, 0.03), (0.035, 0.04, 0.05),
                                          (0.06, 0.05, 0.04), (0.04, 0.03, 0.03), (0.07, 0.06, 0.05)])]
    M["skin"] = kit.flat_mat("A_skin", (0.32, 0.2, 0.14), rough=0.7)
    M["car_body"] = pa.painted("A_car_body", (0.008, 0.018, 0.012), (0.02, 0.045, 0.03), (0.05, 0.09, 0.06),
                               stretch=(4, 4, 1), rough=0.35, spec=0.5, top=0.35)
    M["leather"] = pa.painted("A_leather", (0.04, 0.012, 0.006), (0.09, 0.03, 0.014), (0.16, 0.06, 0.03),
                              rough=0.5)
    M["brass"] = kit.flat_mat("A_brass", (0.45, 0.3, 0.08), rough=0.3)
    M["tyre"] = kit.flat_mat("A_tyre", (0.02, 0.02, 0.02), rough=0.9)
    M["tram"] = pa.painted("A_tram", (0.10, 0.06, 0.02), (0.22, 0.13, 0.04), (0.34, 0.22, 0.08),
                           stretch=(4, 4, 1), rough=0.45, top=0.3)
    M["tram_cream"] = pa.painted("A_tram_cream", (0.22, 0.2, 0.15), (0.36, 0.33, 0.25), (0.5, 0.46, 0.36))
    M["lot"] = kit.flat_mat("A_lot", (0.03, 0.028, 0.025), rough=0.9)
    return M


def box(name, lo, hi, coll, mat, walkable=False, bev=0.0):
    o = kit.box_minmax(name, lo, hi, coll, mat, walkable=walkable)
    return pa.bevel(o, bev) if bev else o


# --------------------------------------------------------------------------
# ground: street, sidewalks with curbs, lots
# --------------------------------------------------------------------------

def ground(coll, M):
    box("street", (-45, -45, -0.05), (45, 45, 0.0), coll, M["cobble"], walkable=True)
    for i, sw in enumerate(old.LOCATION["ground"]["sidewalks"]):
        (x0, y0), (x1, y1) = sw["rect"]
        box(f"sidewalk{i}", (x0, y0, -0.05), (x1, y1, CURB), coll, M["flags"], walkable=True)
        for c in sw["curbs"]:
            t = 0.25
            lo, hi = [x0, y0, -0.05], [x1, y1, CURB + 0.01]
            if c == "-Y":
                hi[1] = y0 + t
            elif c == "+Y":
                lo[1] = y1 - t
            elif c == "-X":
                hi[0] = x0 + t
            else:
                lo[0] = x1 - t
            box(f"curb{i}{c}", lo, hi, coll, M["stone"], walkable=True)
    for i, ((x0, y0), (x1, y1)) in enumerate(old.LOCATION["ground"]["blocks"]):
        box(f"lot{i}", (x0, y0, -0.05), (x1, y1, CURB + 0.02), coll, M["lot"])
    # streetcar rails (walkable: they are flush with the paving)
    for yc in TRACKS:
        for s in (-0.7175, 0.7175):
            box(f"rail_{yc}_{s}", (-45, yc + s - 0.04, 0.0), (45, yc + s + 0.04, 0.012), coll, M["iron"], walkable=True)
    # wet patches and mirror puddles (one where an arc lamp's reflection lands)
    for i, (x, y, rx, ry) in enumerate(((-6.6, -10.4, 1.4, 2.4), (-15.5, -7.0, 1.0, 1.6), (2.0, -9.0, 1.1, 1.8),
                                         (-11.0, -13.5, 1.6, 1.2), (8.5, -6.0, 1.2, 1.2))):
        o = pa.mirror_puddle(coll, M, (x, y), rx, ry, seed=i)
        o.data.materials[0] = M["wet"]
        o["walkable"] = True


# --------------------------------------------------------------------------
# the hotel
# --------------------------------------------------------------------------

def _window(coll, M, name, frame, u, z, w, h, lit, arched=False, depth=0.35, shop=False):
    """Opening drawn on a wall face: dark/lit glass set back, stone sill.
    frame: matrix whose x runs along the wall, y into it, origin at the wall face."""
    prof = kit.arch_profile(u, z, w, h, arched)
    g = kit.flat_profile(name + "_glass", prof, -0.03, coll,
                         (M["glass_shop"] if shop else M["glass_int"]) if lit else M["glass_dark"], frame)
    if shop:   # plate glass: transom bar and a low panel
        kit.prism(name + "_trans", [(u - w / 2, z + h * 0.74), (u + w / 2, z + h * 0.74), (u + w / 2, z + h * 0.77),
                                    (u - w / 2, z + h * 0.77)], -0.07, -0.035, coll, M["wood_dark"], frame)
        kit.prism(name + "_kick", [(u - w / 2, z), (u + w / 2, z), (u + w / 2, z + 0.45), (u - w / 2, z + 0.45)],
                  -0.08, -0.035, coll, M["wood_dark"], frame)
    kit.safe_set(g, "visible_shadow", False)
    # reveal: a dark frame band just proud of the glass
    for k, (a, b) in enumerate(((u - w / 2 - 0.06, u - w / 2), (u + w / 2, u + w / 2 + 0.06))):
        kit.prism(f"{name}_jamb{k}", [(a, z), (b, z), (b, z + h * 0.92), (a, z + h * 0.92)], -0.12, 0.0,
                  coll, M["ashlar_dark"], frame)
    kit.prism(name + "_mull", [(u - 0.03, z), (u + 0.03, z), (u + 0.03, z + h * 0.95), (u - 0.03, z + h * 0.95)],
              -0.07, -0.035, coll, M["wood_dark"], frame)
    kit.prism(name + "_head", [(u - w / 2 - 0.12, z + h), (u + w / 2 + 0.12, z + h), (u + w / 2 + 0.12, z + h + 0.22),
                               (u - w / 2 - 0.12, z + h + 0.22)], -0.12, 0.0, coll, M["stone"], frame) if not arched else None
    kit.prism(name + "_sill", [(u - w / 2 - 0.12, z - 0.14), (u + w / 2 + 0.12, z - 0.14), (u + w / 2 + 0.12, z),
                               (u - w / 2 - 0.12, z)], -0.14, 0.05, coll, M["stone"], frame)


def hotel(coll, M, rng):
    X0, X1, Y0, Y1, Ht = -18.0, 0.0, 0.0, 14.0, 19.5
    floors = [0.0, 4.4, 8.0, 11.6, 15.2]   # floor levels; roof at 18.6
    box("hotel_mass", (X0, Y0, 0), (X1, Y1, 18.6), coll, M["ashlar"])
    box("hotel_roof", (X0 + 0.3, Y0 + 0.3, 18.6), (X1 - 0.3, Y1 - 0.3, 18.75), coll, M["roof"])
    # heavy base course and string courses
    for z0, z1, p in ((0.0, 0.9, 0.12), (4.2, 4.6, 0.18), (7.8, 8.05, 0.1), (15.0, 15.25, 0.12), (18.0, 18.6, 0.25)):
        box(f"hcourse_{z0}", (X0, Y0 - p, z0), (X1 + p, Y1, z1), coll, M["stone"], bev=0.02)
    # battlemented parapet on both street faces
    for i in range(18):
        x = X0 + 0.5 + i * 1.0
        box(f"merlon_f{i}", (x - 0.3, Y0 - 0.25, 18.6), (x + 0.3, Y0 + 0.35, 19.5), coll, M["ashlar"], bev=0.02)
    for i in range(14):
        y = Y0 + 0.5 + i * 1.0
        box(f"merlon_s{i}", (X1 - 0.35, y - 0.3, 18.6), (X1 + 0.25, y + 0.3, 19.5), coll, M["ashlar"], bev=0.02)
    # corbel table under the parapet
    for i in range(36):
        x = X0 + 0.25 + i * 0.5
        box(f"corbel_f{i}", (x - 0.1, Y0 - 0.22, 17.7), (x + 0.1, Y0, 18.0), coll, M["stone"])
    front = kit.frame_matrix((X0, Y0, 0), (0, -1, 0))   # x along +X, y into the wall (+Y)
    side = kit.frame_matrix((X1, Y0, 0), (1, 0, 0))     # x along +Y
    # ground floor: plate glass between rusticated piers, entrance at u = 9
    for face, frame, length in (("f", front, 18.0), ("s", side, 14.0)):
        bays = [(u, 2.6) for u in ((2.6, 6.0, 12.0, 15.4) if face == "f" else (2.8, 6.8, 10.8))]
        for k, (u, w) in enumerate(bays):
            _window(coll, M, f"shop_{face}{k}", frame, u, 0.9, w, 3.0, True, depth=0.3, shop=True)
        # upper floors
        cols = [1.6 + i * (length - 3.2) / 5 for i in range(6)] if face == "f" else \
               [1.6 + i * (length - 3.2) / 4 for i in range(5)]
        for fl, z in ((1, 5.0), (4, 15.7)):
            for c, u in enumerate(cols):
                _window(coll, M, f"w_{face}{fl}{c}", frame, u, z, 1.15, 1.9 if fl == 1 else 1.6,
                        rng.random() < 0.45)
        # floors 3-4: three great arches (front) / two (side)
        arches = (3.6, 9.0, 14.4) if face == "f" else (4.0, 10.0)
        for a, u in enumerate(arches):
            aw = 4.2
            kit.prism(f"arch_ring_{face}{a}", [(u - aw / 2 - 0.35, 8.05), (u + aw / 2 + 0.35, 8.05),
                                               (u + aw / 2 + 0.35, 13.3), (u - aw / 2 - 0.35, 13.3)],
                      -0.04, 0.0, coll, M["ashlar_dark"], frame)
            prof = kit.arch_profile(u, 8.3, aw, 6.4, True, 14)
            g = kit.flat_profile(f"arch_glass_{face}{a}", prof, -0.06, coll,
                                 M["glass_int"] if rng.random() < 0.6 else M["glass_dark"], frame)
            kit.safe_set(g, "visible_shadow", False)
            # mullions / transoms inside the arch, iron balcony at floor 3
            for du in (-aw / 4, 0, aw / 4):
                kit.prism(f"arch_mull_{face}{a}_{du}", [(u + du - 0.05, 8.3), (u + du + 0.05, 8.3),
                                                       (u + du + 0.05, 13.4), (u + du - 0.05, 13.4)],
                          -0.11, -0.07, coll, M["wood_dark"], frame)
            for zt in (11.5, 12.9):
                kit.prism(f"arch_tr_{face}{a}_{zt}", [(u - aw / 2, zt), (u + aw / 2, zt), (u + aw / 2, zt + 0.1),
                                                      (u - aw / 2, zt + 0.1)], -0.11, -0.07, coll, M["wood_dark"], frame)
            kit.prism(f"balc_{face}{a}", [(u - aw / 2 - 0.1, 8.05), (u + aw / 2 + 0.1, 8.05),
                                          (u + aw / 2 + 0.1, 8.15), (u - aw / 2 - 0.1, 8.15)], -0.7, 0.0, coll,
                      M["iron"], frame)
            kit.prism(f"balc_rail_{face}{a}", [(u - aw / 2 - 0.1, 8.15), (u + aw / 2 + 0.1, 8.15),
                                               (u + aw / 2 + 0.1, 9.05), (u - aw / 2 - 0.1, 9.05)], -0.7, -0.66,
                      coll, M["iron"], frame)
            # voussoirs: a ring of stones around the arch head
            hw = aw / 2
            spring = 8.3 + 6.4 - hw
            for k in range(11):
                ang = math.pi * (k + 0.5) / 11
                cx, cz = u + (hw + 0.3) * math.cos(ang), spring + (hw + 0.3) * math.sin(ang)
                o = box(f"vous_{face}{a}{k}", (-0.17, -0.2, -0.3), (0.17, 0.0, 0.3), coll, M["stone"], bev=0.02)
                o.matrix_world = frame @ Matrix.Translation((cx, 0, cz)) @ Matrix.Rotation(ang - math.pi / 2, 4, "Y") \
                    @ Matrix.Rotation(math.pi, 4, "Y")
    # entrance: deep doorway, lit, steps, canopy lettered HOTEL GILPATRICK
    _window(coll, M, "entry", front, 9.0, 0.0, 2.4, 3.6, True, arched=True, depth=0.8)
    box("entry_step", (X0 + 7.4, Y0 - 0.5, CURB), (X0 + 10.6, Y0 + 0.2, CURB + 0.18), coll, M["stone"], bev=0.02)
    box("canopy", (X0 + 6.2, Y0 - 1.35, 3.7), (X0 + 11.8, Y0, 3.95), coll, M["iron"], bev=0.02)
    box("canopy_fascia", (X0 + 6.2, Y0 - 1.4, 3.55), (X0 + 11.8, Y0 - 1.3, 4.25), coll, M["wood_dark"])
    dressing.image_card(coll, "canopy_sign", "sign_hotel.png", X0 + 9.0, 3.58, 5.4, 0.66, y=Y0 - 1.41, depth=0.01)
    for s in (-1, 1):   # tie rods back to the wall
        o = box(f"canopy_rod{s}", (-0.02, -0.02, 0), (0.02, 0.02, 2.45), coll, M["iron"])
        o.matrix_world = Matrix.Translation((X0 + 9.0 + s * 2.6, Y0 - 1.28, 3.95)) @ Matrix.Rotation(math.radians(-31), 4, "X")
    # the revolving door the player meets inside, standing half out of the wall under the marquee (which is kept shallow, so the
    # high camera sees the door): glass drum, brass ribs, wood cap
    import set_kit
    before = set(bpy.data.objects)
    set_kit.revolving_door("street_revolver", 0, 0, coll, M, r=0.98, h=2.35)
    turn = Matrix.Translation((X0 + 9.0, Y0 - 0.45, CURB + 0.01)) @ Matrix.Rotation(math.radians(90), 4, "Z")   # its open sides face street and hall
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        o.matrix_world = turn @ o.matrix_world
    for s in (-1, 1):                       # brass-framed glass side doors
        x = X0 + 9.0 + s * 1.5
        box(f"side_door{s}", (x - 0.4, Y0 - 0.1, CURB), (x + 0.4, Y0 - 0.02, CURB + 2.5), coll, M["wood_dark"], bev=0.01)
        box(f"side_door_g{s}", (x - 0.28, Y0 - 0.12, CURB + 0.75), (x + 0.28, Y0 - 0.1, CURB + 2.35), coll, M["glass_int"], bev=0)
        box(f"side_door_k{s}", (x - 0.28, Y0 - 0.12, CURB + 0.12), (x + 0.28, Y0 - 0.1, CURB + 0.5), coll, M["brass"], bev=0)
    box("door_carpet", (X0 + 8.1, Y0 - 3.3, CURB), (X0 + 9.9, Y0 - 1.45, CURB + 0.012), coll, M["rug_red"] if "rug_red" in M else kit.flat_mat("A_doormat", (0.2, 0.03, 0.025)), walkable=True)
    canopy_l = bpy.data.lights.new("canopy_light", "POINT")
    canopy_l.energy, canopy_l.color, canopy_l.shadow_soft_size = 110, (1.0, 0.6, 0.3), 0.6
    lo = bpy.data.objects.new("canopy_light", canopy_l)
    lo.location = (X0 + 9.0, Y0 - 1.0, 3.2)
    bpy.context.scene.collection.objects.link(lo)
    # gilt lettering on the shop glass either side of the door
    font = bpy.data.fonts.load("C:/Windows/Fonts/BOOKOSB.TTF", check_existing=True)
    for k, (u, txt) in enumerate(((6.0, "HOTEL"), (12.0, "GILPATRICK"))):
        cu = bpy.data.curves.new(f"glass_txt{k}", "FONT")
        cu.body, cu.font, cu.size, cu.align_x = txt, font, 0.34 if k else 0.42, "CENTER"
        t = bpy.data.objects.new(cu.name, cu)
        t.location = (X0 + u, Y0 - 0.045, 2.7)
        t.rotation_euler.x = math.radians(90)
        cu.materials.append(M["gold"])
        coll.objects.link(t)
    # room light spilling from the lit shop fronts
    for k, (x, y) in enumerate(((X0 + 3.0, Y0 + 1.5), (X0 + 15.0, Y0 + 1.5), (X1 - 1.5, Y0 + 5.0))):
        ld = bpy.data.lights.new(f"lobby{k}", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = 120, (1.0, 0.55, 0.25), 1.0
        ld.use_shadow = False
        o = bpy.data.objects.new(ld.name, ld)
        o.location = (x, y, 2.4)
        bpy.context.scene.collection.objects.link(o)
    # corner turret: round, rising above the roof, battlements, slit windows
    tx, ty, tr = X1 - 0.2, Y0 + 0.2, 1.7
    pa.lathe("turret", [(tr, 4.6), (tr, 20.6), (0, 20.6)], coll, M["ashlar"], 28, (tx, ty, 0))
    pa.lathe("turret_corbel", [(tr - 0.6, 3.6), (tr + 0.15, 4.6), (tr + 0.15, 4.75), (0, 4.75)], coll, M["stone"], 28,
             (tx, ty, 0))
    pa.lathe("turret_band", [(tr + 0.12, 0), (tr + 0.12, 0.3), (0, 0.3)], coll, M["stone"], 28, (tx, ty, 19.9))
    for k in range(10):
        ang = 2 * math.pi * k / 10
        o = box(f"t_merlon{k}", (-0.28, -0.25, 0), (0.28, 0.25, 0.9), coll, M["ashlar"], bev=0.02)
        o.matrix_world = Matrix.Translation((tx + (tr - 0.1) * math.cos(ang), ty + (tr - 0.1) * math.sin(ang), 20.2)) \
            @ Matrix.Rotation(ang + math.pi / 2, 4, "Z")
    for z in (6.0, 9.6, 13.2, 16.8, 19.0):
        for ang in (math.radians(-45), math.radians(-90), 0.0):
            ld = (tx + (tr + 0.01) * math.cos(ang), ty + (tr + 0.01) * math.sin(ang))
            n = Vector((math.cos(ang), math.sin(ang), 0))
            fr = kit.frame_matrix((*ld, 0), n)
            g = kit.flat_profile(f"t_win_{z}_{ang:.2f}", kit.arch_profile(0, z, 0.55, 1.4, True), 0.0, coll,
                                 M["glass_int"] if rng.random() < 0.5 else M["glass_dark"], fr)
            kit.safe_set(g, "visible_shadow", False)
    # fire escape down the side street face: thin iron platforms, railings, stair stringers and treads
    fe_x = X1 + 0.05
    for fl in (8.0, 11.6, 15.2):
        box(f"fe_plat{fl}", (fe_x, 7.5, fl), (fe_x + 1.1, 12.5, fl + 0.04), coll, M["iron"])
        for zz in (fl + 0.5, fl + 1.0):
            box(f"fe_rail{fl}_{zz}", (fe_x + 1.07, 7.5, zz - 0.02), (fe_x + 1.1, 12.5, zz), coll, M["iron"])
        for k in range(11):
            box(f"fe_bal{fl}_{k}", (fe_x + 1.075, 7.5 + k * 0.5, fl), (fe_x + 1.095, 7.52 + k * 0.5, fl + 1.0), coll,
                M["iron"])
        ang = math.atan2(3.56, 4.2)
        L = math.hypot(3.56, 4.2)
        for xs in (fe_x + 0.12, fe_x + 0.85):
            st = box(f"fe_str{fl}_{xs:.2f}", (-0.015, -L / 2, -0.06), (0.015, L / 2, 0.06), coll, M["iron"])
            st.matrix_world = Matrix.Translation((xs, 10.0, fl - 1.78)) @ Matrix.Rotation(ang, 4, "X")
        for k in range(12):
            t = (k + 0.5) / 12
            box(f"fe_tread{fl}_{k}", (fe_x + 0.12, 7.9 + 4.2 * t - 0.09, fl - 3.56 + 3.56 * t - 0.012),
                (fe_x + 0.85, 7.9 + 4.2 * t + 0.09, fl - 3.56 + 3.56 * t + 0.012), coll, M["iron"])
    # roof: pennant on a pole
    box("flagpole", (-9.05, 6.95, 18.75), (-8.95, 7.05, 25.0), coll, M["iron"])
    dressing.image_card(coll, "pennant", "pennant.png", -7.6, 23.4, 2.9, 1.2, y=7.0, depth=0.01)


# --------------------------------------------------------------------------
# neighbours: brick module kit
# --------------------------------------------------------------------------

def neighbours(coll, M, rng):
    for i, x0 in enumerate((-43.0, -38.0, -33.0, -28.0, -23.0)):
        pa.facade_module(coll, M, x0, door=(i == 2), lit=rng, Y=0.0, depth_to=12.0)
        pa.roof(coll, M, x0, rng, Y=0.0)
    for i, x0 in enumerate((19.0, 24.0, 29.0, 34.0, 39.0)):
        pa.facade_module(coll, M, x0, door=(i == 1), lit=rng, Y=0.0, depth_to=12.0)
        pa.roof(coll, M, x0, rng, Y=0.0)
    # across Third Street: Rollfink's saloon (215 Third St) and its neighbours face the hotel, so they turn
    # their backs to our camera and would hide the street.  Game convention: cut away in the close view,
    # shown in the wide view; their lit windows still throw warm light across the street.
    if CAMERA == "wide":
        before = set(bpy.data.objects)
        for i, x0 in enumerate((0.0, 5.0, 10.0, 15.0, 20.0)):
            pa.facade_module(coll, M, x0, door=(i == 2), lit=random.Random(7 + i), Y=0.0, depth_to=12.0)
            pa.roof(coll, M, x0, random.Random(3 + i), Y=0.0)
        rot = Matrix.Translation((0, -19.0, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
        for o in bpy.data.objects:
            if o not in before and o.parent is None:
                o.matrix_world = rot @ o.matrix_world
    for k, x in enumerate((-14.0, -9.0)):
        ar = bpy.data.lights.new(f"saloon_spill{k}", "AREA")
        ar.energy, ar.color, ar.size = 260, (1.0, 0.55, 0.25), 1.6
        ao = bpy.data.objects.new(ar.name, ar)
        ao.location = (x, -18.6, 1.8)
        ao.rotation_euler = (math.radians(-90), 0, 0)   # facing +Y, across the street
        bpy.context.scene.collection.objects.link(ao)
    # walls of the side blocks along the cross street are hidden by the lots


# --------------------------------------------------------------------------
# street furniture: arc lamps, trolley poles and wires, streetcar
# --------------------------------------------------------------------------

ARC_LAMPS = [(-14.0, -3.15), (3.15, -3.15), (3.15, 10.0), (15.85, -15.85), (-27.0, -3.15), (-12.0, -15.85)]


def arc_lamp(coll, M, i, x, y, toward):
    """Iron post with a curved arm and a hanging globe (carbon arc)."""
    base = pa.lathe(f"arc_base{i}", [(0, 0), (0.22, 0), (0.2, 0.5), (0.11, 0.7), (0.0, 0.7)], coll, M["iron"], 12,
                    (x, y, CURB))
    pa.lathe(f"arc_post{i}", [(0.085, 0), (0.06, 6.3), (0, 6.3)], coll, M["iron"], 12, (x, y, CURB + 0.7))
    d = Vector(toward).normalized()
    ax, ay = x + d.x * 1.2, y + d.y * 1.2
    arm = box(f"arc_arm{i}", (-0.03, -0.03, 0), (0.03, 0.03, 1.3), coll, M["iron"])
    arm.matrix_world = Matrix.Translation((x, y, CURB + 6.9)) @ Vector((d.x, d.y, 0.25)).to_track_quat("Z", "Y").to_matrix().to_4x4()
    pa.lathe(f"arc_hood{i}", [(0, 0.35), (0.3, 0.12), (0.32, 0.05), (0, 0.05)], coll, M["iron"], 14,
             (ax, ay, CURB + 6.75))
    g = pa.lathe(f"arc_globe{i}", [(0.0, -0.42), (0.16, -0.38), (0.22, -0.2), (0.2, 0.0), (0.0, 0.05)], coll, M["arc"],
                 14, (ax, ay, CURB + 6.75))
    kit.safe_set(g, "visible_shadow", False)
    ld = bpy.data.lights.new(f"arc{i}", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = 450, (1.0, 0.72, 0.42), 0.12
    ld.use_shadow = False
    lo = bpy.data.objects.new(ld.name, ld)
    lo.location = (ax, ay, CURB + 6.5)
    bpy.context.scene.collection.objects.link(lo)
    sp = bpy.data.lights.new(f"arc_pool{i}", "SPOT")
    sp.energy, sp.color, sp.spot_size, sp.spot_blend, sp.shadow_soft_size = 1900, (1.0, 0.62, 0.3), math.radians(105), 0.9, 0.3
    so = bpy.data.objects.new(sp.name, sp)
    so.location = (ax, ay, CURB + 6.45)
    bpy.context.scene.collection.objects.link(so)


def overhead(coll, M):
    for i, x in enumerate((-38.0, -26.0, -2.0, 22.0, 34.0)):
        for y in (-3.3, -15.7):
            pa.lathe(f"tpole{i}_{y}", [(0.12, 0), (0.08, 8.0), (0, 8.0)], coll, M["iron"], 10, (x, y, CURB))
        box(f"span{i}", (x - 0.01, -15.7, 7.6), (x + 0.01, -3.3, 7.62), coll, M["iron"])
    for yc in TRACKS:
        box(f"contact_{yc}", (-45, yc - 0.01, 7.0), (45, yc + 0.01, 7.02), coll, M["iron"])


def streetcar(coll, M, x0=-31.0, yc=-11.0, L=12.5):
    y0, y1 = yc - 1.25, yc + 1.25
    box("tram_under", (x0 + 1.0, y0 + 0.15, 0.25), (x0 + L - 1.0, y1 - 0.15, 0.9), coll, M["iron"])
    box("tram_body", (x0, y0, 0.9), (x0 + L, y1, 2.1), coll, M["tram"], bev=0.04)
    box("tram_upper", (x0, y0, 2.1), (x0 + L, y1, 3.0), coll, M["tram_cream"], bev=0.03)
    box("tram_roof", (x0 - 0.15, y0 - 0.1, 3.0), (x0 + L + 0.15, y1 + 0.1, 3.15), coll, M["roof"], bev=0.03)
    box("tram_clere", (x0 + 1.5, y0 + 0.6, 3.15), (x0 + L - 1.5, y1 - 0.6, 3.5), coll, M["tram_cream"], bev=0.02)
    for k in range(8):   # lit windows both sides
        x = x0 + 1.4 + k * 1.25
        for y in (y0 - 0.005, y1 + 0.005):
            g = box(f"tram_win{k}_{y:.1f}", (x, y - 0.002, 2.2), (x + 0.95, y + 0.002, 2.9), coll, M["glass_int"])
            kit.safe_set(g, "visible_shadow", False)
    pole = box("tram_pole", (-0.025, -0.025, 0), (0.025, 0.025, 4.6), coll, M["iron"])
    pole.matrix_world = Matrix.Translation((x0 + L - 3.0, yc, 3.5)) @ Matrix.Rotation(math.radians(-50), 4, "Y")
    ld = bpy.data.lights.new("tram_light", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = 200, (1.0, 0.65, 0.35), 2.0
    ld.use_shadow = False
    lo = bpy.data.objects.new("tram_light", ld)
    lo.location = (x0 + L / 2, yc, 2.5)
    bpy.context.scene.collection.objects.link(lo)
    dressing.image_card(coll, "tram_ad", "poster_theater.png", x0 + L / 2, 2.15, 0.6, 0.85, y=y0 - 0.01, depth=0.005)


# --------------------------------------------------------------------------
# the touring car (open, 1910-12), heading along -X at the kerb
# --------------------------------------------------------------------------

def touring_car(coll, M, pos, heading=180):
    parts = []
    B = lambda n, lo, hi, m, bev=0.02: parts.append(box(n, lo, hi, coll, m, bev=bev))
    # chassis, running boards, body tub, hood, radiator, dash, seats, folded top
    B("car_chassis", (-2.2, -0.55, 0.42), (2.2, 0.55, 0.55), M["iron"], 0.01)
    for s in (-1, 1):
        B(f"car_board{s}", (-1.2, s * 0.62 - 0.14, 0.42), (1.0, s * 0.62 + 0.14, 0.47), M["iron"], 0.01)
    B("car_tub", (-2.0, -0.62, 0.55), (0.6, 0.62, 1.15), M["car_body"], 0.06)
    B("car_hood", (0.6, -0.42, 0.62), (1.9, 0.42, 1.05), M["car_body"], 0.05)
    B("car_radiator", (1.9, -0.4, 0.55), (2.02, 0.4, 1.12), M["brass"], 0.02)
    B("car_dash", (0.5, -0.6, 1.05), (0.6, 0.6, 1.3), M["car_body"], 0.02)
    B("car_screen", (0.55, -0.55, 1.3), (0.57, 0.55, 1.75), M["glass_dark"], 0.0)
    for name, x0, x1 in (("front", -0.4, 0.3), ("rear", -1.85, -1.0)):
        B(f"car_seat_{name}", (x0, -0.55, 0.9), (x1, 0.55, 1.05), M["leather"], 0.05)
        B(f"car_back_{name}", (x0 - 0.12, -0.55, 0.95), (x0, 0.55, 1.45), M["leather"], 0.05)
    B("car_top", (-2.3, -0.6, 1.1), (-1.95, 0.6, 1.4), M["leather"], 0.08)
    # steering column + wheel
    col = box("car_column", (-0.02, -0.02, 0), (0.02, 0.02, 0.6), coll, M["iron"])
    col.matrix_world = Matrix.Translation((0.35, 0.28, 0.85)) @ Matrix.Rotation(math.radians(-35), 4, "Y")
    parts.append(col)
    sw = pa.lathe("car_swheel", [(0.19, 0), (0.19, 0.03), (0.15, 0.03), (0.15, 0)], coll, M["wood_dark"], 18,
                  (0.1, 0.28, 1.35))
    sw.rotation_euler.y = math.radians(-55)
    parts.append(sw)
    # fenders (curved: bent strips of boxes) and spoked wheels
    for (wx, wr) in ((1.45, 0.45), (-1.45, 0.45)):
        for s in (-1, 1):
            hub = Vector((wx, s * 0.72, wr))
            t = pa.lathe(f"car_tyre{wx}{s}", [(wr, -0.06), (wr, 0.06), (wr - 0.07, 0.06), (wr - 0.07, -0.06)], coll,
                         M["tyre"], 24, (0, 0, 0))
            t.matrix_world = Matrix.Translation(hub) @ Matrix.Rotation(math.pi / 2, 4, "X")
            parts.append(t)
            for k in range(10):
                sp = box(f"car_spoke{wx}{s}{k}", (-0.015, -0.015, 0), (0.015, 0.015, wr - 0.07), coll, M["wood"])
                sp.matrix_world = Matrix.Translation(hub) @ Matrix.Rotation(2 * math.pi * k / 10, 4, "Y")
                parts.append(sp)
            hb = pa.lathe(f"car_hub{wx}{s}", [(0.07, -0.08), (0.07, 0.08), (0, 0.08)], coll, M["brass"], 12, (0, 0, 0))
            hb.matrix_world = Matrix.Translation(hub) @ Matrix.Rotation(math.pi / 2, 4, "X")
            parts.append(hb)
            for k in range(7):
                a0 = math.radians(-10 + k * 28)
                a1 = math.radians(-10 + (k + 1) * 28)
                c = Vector((wx + (wr + 0.08) * math.cos(a0 + math.pi / 2 * 0), 0, 0))
                seg = box(f"car_fender{wx}{s}{k}", (-0.17, -0.11, -0.012), (0.17, 0.11, 0.012), coll, M["car_body"])
                am = (a0 + a1) / 2
                seg.matrix_world = Matrix.Translation((wx + (wr + 0.09) * math.cos(am), s * 0.74, wr + (wr + 0.09) * math.sin(am))) \
                    @ Matrix.Rotation(-(am - math.pi / 2), 4, "Y")
                parts.append(seg)
    for s in (-1, 1):   # brass headlamps
        h = pa.lathe(f"car_lamp{s}", [(0, 0), (0.1, 0.0), (0.12, 0.12), (0, 0.14)], coll, M["brass"], 12, (0, 0, 0))
        h.matrix_world = Matrix.Translation((2.05, s * 0.32, 1.05)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        parts.append(h)
    m = Matrix.Translation((*pos, 0.0)) @ Matrix.Rotation(math.radians(heading), 4, "Z")
    for p in parts:
        p.matrix_world = m @ p.matrix_world


# --------------------------------------------------------------------------
# crowd: simple painted figures in coats and hats
# --------------------------------------------------------------------------

def figure(coll, M, i, x, y, z, rng):
    """Low-poly bystander: coat with shoulders, legs below the hem, head, hat; a slight turn and lean."""
    k = rng.uniform(0.94, 1.05)
    coat = rng.choice(M["coat"])
    woman = rng.random() < 0.25
    parts = []
    if woman:   # long coat to the ground
        prof = [(0.0, 0.0), (0.27 * k, 0.0), (0.2 * k, 0.75 * k), (0.15 * k, 1.08 * k), (0.19 * k, 1.3 * k),
                (0.1 * k, 1.42 * k), (0.0, 1.43 * k)]
    else:       # overcoat to the knee, legs below
        prof = [(0.0, 0.4 * k), (0.25 * k, 0.4 * k), (0.21 * k, 0.9 * k), (0.2 * k, 1.12 * k), (0.25 * k, 1.33 * k),
                (0.11 * k, 1.44 * k), (0.0, 1.45 * k)]
        for s_ in (-1, 1):
            parts.append(pa.lathe(f"fig{i}_leg{s_}", [(0.0, 0.0), (0.085, 0.0), (0.08, 0.46 * k), (0.0, 0.46 * k)],
                                  coll, M["coat"][0], 6, (s_ * 0.1, 0, 0)))
    c = pa.lathe(f"fig{i}_coat", prof, coll, coat, 10)
    c.scale = (1.0, 0.72, 1.0)   # flatter front to back
    parts.append(c)
    parts.append(pa.lathe(f"fig{i}_head", [(0, 1.42 * k), (0.085 * k, 1.47 * k), (0.095 * k, 1.56 * k),
                                           (0.07 * k, 1.64 * k), (0, 1.66 * k)], coll, M["skin"], 10))
    hat = rng.random()
    if woman:
        prof = [(0, 1.6 * k), (0.26 * k, 1.6 * k), (0.26 * k, 1.63 * k), (0.12 * k, 1.66 * k), (0.1 * k, 1.78 * k),
                (0, 1.79 * k)]
    elif hat < 0.6:   # derby
        prof = [(0, 1.6 * k), (0.16 * k, 1.6 * k), (0.16 * k, 1.62 * k), (0.105 * k, 1.64 * k), (0.105 * k, 1.72 * k),
                (0.06 * k, 1.77 * k), (0, 1.78 * k)]
    else:             # flat cap
        prof = [(0, 1.6 * k), (0.13 * k, 1.61 * k), (0.12 * k, 1.68 * k), (0, 1.7 * k)]
    parts.append(pa.lathe(f"fig{i}_hat", prof, coll, M["coat"][0] if not woman else rng.choice(M["coat"]), 12))
    # most face the car (the crowd is watching it), some turned away
    face = math.atan2(CAR[1] - y, CAR[0] - x) + rng.uniform(-0.6, 0.6)
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(face - math.pi / 2, 4, "Z") \
        @ Matrix.Rotation(rng.uniform(-0.05, 0.05), 4, "X")
    for p in parts:
        p.matrix_world = m @ p.matrix_world
    return parts


def crowd(coll, M, rng):
    keep_clear = [(CAR, 3.0)] + [((p[0], p[1]), 1.6) for p in old.LOCATION["story_points"].values()]
    keep_clear += [((-9.0, -1.5), 1.5)]   # the door
    pts = []
    for _ in range(4000):
        if len(pts) >= 70:
            break
        x = rng.uniform(-24, 6)
        y = rng.choice([rng.uniform(-14.5, -4.0), rng.uniform(-14.5, -4.0), rng.uniform(-3.2, -0.6)])
        if any((x - c[0]) ** 2 + (y - c[1]) ** 2 < r * r for c, r in keep_clear):
            continue
        if x > -2 and y > -3.5:   # leave the corner / newsstand open
            continue
        if abs(y - TRACKS[1]) < 1.4 and -31.5 < x < -18:   # the streetcar
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 0.5 ** 2 for a, b in pts):
            continue
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        z = CURB if y > -3.5 else 0.0
        figure(coll, M, i, x, y, z, rng)
    return len(pts)


# --------------------------------------------------------------------------
# props, posters, litter
# --------------------------------------------------------------------------

def props(coll, M):
    S = CURB
    P = dressing.prop
    P("vintage_suitcase", (-6.0, -1.5, S), 12, coll)
    P("vintage_suitcase", (-5.9, -1.45, S + 0.24), 4, coll)
    P("painted_wooden_bench", (-14.8, -0.45, S), 0, coll)
    P("wooden_crate_02", (-17.0, -0.8, S), 0, coll)
    P("wooden_crate_01", (-16.1, -0.9, S), 8, coll)
    P("wooden_crate_01", (-16.6, -0.85, S + 0.36), 20, coll)
    P("wine_barrel_01", (-18.0, -1.0, S), 0, coll)
    P("wicker_basket_01", (-17.0, -0.8, S + 0.47), 30, coll)
    P("wooden_bucket_01", (-13.2, -3.0, S), 0, coll)
    P("wine_bottles_01", (-15.9, -1.6, S), 0, coll)
    P("wooden_barrels_01", (1.6, 5.4, S), 90, coll, 0.8)
    # newsstand on the corner (story clue) and the steel spectacle case (story clue)
    box("news_kiosk", (-2.4, -1.35, S), (-0.8, -0.45, S + 1.25), coll, M["wood_dark"], bev=0.02)
    box("news_roof", (-2.55, -1.6, S + 1.25), (-0.65, -0.3, S + 1.33), coll, M["teal"], bev=0.02)
    for k in range(4):
        dressing.image_card(coll, f"news_paper{k}", "poster_rally.png" if k % 2 else "poster_moose.png",
                            -2.2 + k * 0.4, S + 0.55, 0.3, 0.45, y=-1.36, depth=0.004)
    case = box("spectacle_case", (-0.09, -0.035, 0), (0.09, 0.035, 0.05), coll,
               kit.flat_mat("A_steel", (0.45, 0.46, 0.48), rough=0.25), bev=0.01)
    case.location = (-4.6, -2.7, S)
    case.rotation_euler.z = math.radians(30)
    # posters on the brick neighbours, sign over the saloon door already lettered
    for name, img, x in (("moose", "poster_moose.png", -20.5), ("rally", "poster_rally.png", -25.5),
                         ("wanted", "poster_wanted.png", -35.5), ("theater", "poster_theater.png", 21.5)):
        dressing.image_card(coll, f"wall_{name}", img, x, 1.2, 0.72, 1.08, y=-0.015, rot=random.uniform(-3, 3))
    dressing.image_card(coll, "kiosk_moose", "poster_moose.png", -0.79, S + 0.2, 0.0001, 0.0001, y=-0.5)


# --------------------------------------------------------------------------
# set piece: the Colonel's send-off. Rope line, bunting, flags on the car, the crowd kept back
# --------------------------------------------------------------------------

def tri(name, pts, coll, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(p) for p in pts], [], [(0, 1, 2)])
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.data.materials.append(mat)
    return o


def setpiece(coll, M, rng):
    S = CURB
    brass = kit.flat_mat("A_brass5", (0.62, 0.45, 0.18), rough=0.35, metal=0.8) if "metal" in kit.flat_mat.__code__.co_varnames else kit.flat_mat("A_brass5", (0.62, 0.45, 0.18), rough=0.35)
    rope = kit.flat_mat("A_rope5", (0.42, 0.05, 0.04), rough=0.8)
    red, white, blue = (kit.flat_mat("A_bunt_r", (0.5, 0.06, 0.05), rough=0.85),
                        kit.flat_mat("A_bunt_w", (0.75, 0.72, 0.64), rough=0.85),
                        kit.flat_mat("A_bunt_b", (0.06, 0.1, 0.32), rough=0.85))
    # rope line along the kerb, a gap opposite the car so the Colonel can reach it
    posts = [x for x in np.arange(-13.0, -7.4, 1.4)] + [x for x in np.arange(-2.8, 1.3, 1.4)]
    Y = -3.05
    for i, x in enumerate(posts):
        pa.lathe(f"stanchion{i}", [(0, 0), (0.14, 0), (0.12, 0.05), (0.03, 0.08), (0.025, 0.9), (0.045, 0.95), (0, 1.0)],
                 coll, brass, 10, (x, Y, S))
    for a, b in zip(posts, posts[1:]):
        if b - a > 2.0:
            continue
        n = 6
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            z0 = S + 0.9 - 0.22 * math.sin(math.pi * t0)
            z1 = S + 0.9 - 0.22 * math.sin(math.pi * t1)
            x0, x1 = a + (b - a) * t0, a + (b - a) * t1
            o = kit.box_minmax(f"rope_{a:.1f}_{k}", (min(x0, x1), Y - 0.02, min(z0, z1) - 0.02), (max(x0, x1), Y + 0.02, max(z0, z1) + 0.02), coll, rope)
    # bunting: red, white and blue pennants swagged across the hotel front and the canopy
    def swag(x0, x1, z, sag, y=-0.45, tag="s"):
        n = int((x1 - x0) / 0.32)
        for k in range(n):
            t = (k + 0.5) / n
            x = x0 + (x1 - x0) * t
            zz = z - sag * math.sin(math.pi * t)
            m = (red, white, blue)[k % 3]
            tri(f"pennant_{tag}{k}", [(x - 0.14, y, zz), (x + 0.14, y, zz), (x, y - 0.02, zz - 0.34)], coll, m)
        for k in range(12):
            t0, t1 = k / 12, (k + 1) / 12
            xa, xb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1
            za, zb = z - sag * math.sin(math.pi * t0), z - sag * math.sin(math.pi * t1)
            kit.box_minmax(f"bunting_cord_{tag}{k}", (xa, y - 0.01, min(za, zb) - 0.01), (xb, y + 0.01, max(za, zb) + 0.01), coll, rope)
    for j, (x0, x1) in enumerate(((-15.5, -11.5), (-11.5, -7.5), (-7.5, -3.5))):
        swag(x0, x1, 4.3, 0.4, tag=f"h{j}")
    # little flags on the touring car's front fenders
    cx, cy = CAR
    for s in (-1, 1):
        pa.lathe(f"carflag_pole{s}", [(0, 0), (0.012, 0), (0.012, 0.62), (0, 0.64)], coll, brass, 6, (cx - 1.85, cy + s * 0.55, 0.95))
        for r_ in range(4):
            kit.box_minmax(f"carflag{s}_{r_}", (cx - 1.85 + 0.01, cy + s * 0.55 - 0.004, 1.35 + r_ * 0.05), (cx - 1.85 + 0.38, cy + s * 0.55 + 0.004, 1.4 + r_ * 0.05), coll, red if r_ % 2 == 0 else white)
        kit.box_minmax(f"carflag{s}_canton", (cx - 1.85 + 0.01, cy + s * 0.55 - 0.005, 1.45), (cx - 1.85 + 0.17, cy + s * 0.55 + 0.005, 1.55), coll, blue)
    # the crowd held back: behind the rope on the hotel side, and along the far kerb
    spots = []
    for _ in range(600):
        if len(spots) >= 22:
            break
        if rng.random() < 0.55:
            x, y, z = rng.uniform(-14.5, -7.8), rng.uniform(-2.7, -1.9), S
        else:
            x, y, z = rng.uniform(-26, 8), rng.uniform(-15.95, -15.3), S
        if any((x - a) ** 2 + (y - b) ** 2 < 0.55 ** 2 for a, b in spots) or abs(x + 9.0) < 1.2 or abs(x + 12.0) < 0.8:
            continue
        spots.append((x, y))
        figure(coll, M, 500 + len(spots), x, y, z, rng)
    # a warm pool on the car from the hotel's canopy lamps, a cold rim from the moon side
    for name, loc, e, col in (("car_pool", (cx, cy + 1.2, 4.2), 900, (1.0, 0.66, 0.32)), ("car_rim", (cx - 3.0, cy - 4.0, 3.0), 300, (0.45, 0.75, 0.85))):
        L = bpy.data.lights.new(name, "POINT")
        L.energy, L.color, L.shadow_soft_size = e, col, 1.2
        o = bpy.data.objects.new(name, L)
        o.location = loc
        coll.objects.link(o)


def litter(coll, rng):
    paper = kit.flat_mat("A_litter", (0.3, 0.27, 0.2), rough=0.9)
    leaf = kit.flat_mat("A_leaf", (0.15, 0.08, 0.03), rough=0.9)
    for i in range(40):
        x, y = rng.uniform(-30, 10), rng.uniform(-15, -0.4)
        z = CURB + 0.002 if y > -3.5 else 0.003
        o = kit.box(f"litter{i}", (rng.uniform(0.12, 0.3), rng.uniform(0.09, 0.2), 0.004), coll, paper)
        o.location = (x, y, z)
        o.rotation_euler.z = rng.uniform(0, math.pi)
        o["walkable"] = True
    for i in range(80):
        y = rng.choice([rng.uniform(-3.9, -3.5), rng.uniform(-15.9, -15.5), rng.uniform(-3.4, -0.2)])
        o = kit.box(f"leafs{i}", (0.07, 0.04, 0.003), coll, leaf)
        o.location = (rng.uniform(-30, 10), y, (CURB if y > -3.5 else 0.0) + 0.003)
        o.rotation_euler.z = rng.uniform(0, math.pi)
        o["walkable"] = True


# --------------------------------------------------------------------------
# light, camera, render, export
# --------------------------------------------------------------------------

def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("night5")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.025, 0.055, 0.065, 1)
    g.i(bg, "Strength").default_value = 1.1
    out = g.node("ShaderNodeOutputWorld")
    g.link(g.o(bg, "Background"), g.i(out, "Surface"))
    sun = bpy.data.lights.new("moon", "SUN")
    sun.energy, sun.color, sun.angle = 0.25, (0.55, 0.6, 1.0), math.radians(8)
    so = bpy.data.objects.new("moon", sun)
    so.rotation_euler = (math.radians(55), 0, math.radians(200))
    scene.collection.objects.link(so)
    ar = bpy.data.lights.new("bounce", "AREA")
    ar.energy, ar.color, ar.size = 2600, (0.6, 0.35, 1.0), 60
    ao = bpy.data.objects.new("bounce", ar)
    ao.location = (-8, -20, 0.3)
    ao.rotation_euler = (math.radians(-75), 0, 0)
    scene.collection.objects.link(ao)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (-45, -45, 0), (45, 45, 26), fx, kit.volume_mat("A_haze5", (0.62, 0.68, 0.85), 0.004, 0.6))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)
    dressing.hdri_fill()


def grade():
    scene = bpy.context.scene
    vs = scene.view_settings
    if not kit.safe_set(vs, "view_transform", "AgX"):
        vs.view_transform = "Filmic"
    kit.safe_set(vs, "look", "AgX - Punchy")
    vs.exposure = 0.85
    import npr_look
    npr_look.setup_compositor({"kuwahara": None, "bloom": {"threshold": 1.0, "strength": 0.35, "size": 0.8},
                               "grade": None, "grain": 0.05})
    ng = scene.compositing_node_group
    hs = ng.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 1.18
    rl = [n for n in ng.nodes if n.bl_idname == "CompositorNodeRLayers"][0]
    to = [l for l in ng.links if l.from_node == rl][0].to_socket
    ng.links.new(rl.outputs["Image"], hs.inputs["Image"])
    ng.links.new(hs.outputs["Image"], to)


TIME = "night"     # night | day
CROWD = True       # False: the street is left empty for the game's own walking people


def daylight():
    """Late-afternoon October light: soft low sun, pale sky, lamps out, windows dim."""
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            if "Emission Strength" in n.inputs:
                n.inputs["Emission Strength"].default_value *= 0.06
            if n.bl_idname == "ShaderNodeEmission":
                n.inputs["Strength"].default_value *= 0.06
            if n.bl_idname == "ShaderNodeVolumePrincipled" or n.bl_idname == "ShaderNodeVolumeScatter":
                if "Density" in n.inputs:
                    n.inputs["Density"].default_value *= 0.35
    world = scene.world
    for n in world.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBackground":
            n.inputs["Color"].default_value = (0.42, 0.5, 0.62, 1)
            n.inputs["Strength"].default_value = 0.8
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 3.4, (1.0, 0.84, 0.64), math.radians(3)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(62), 0, math.radians(235))   # low, from the south-west
    scene.collection.objects.link(so)
    sky = bpy.data.lights.new("skyfill", "SUN")
    sky.energy, sky.color, sky.use_shadow = 0.9, (0.6, 0.72, 1.0), False
    ko = bpy.data.objects.new("skyfill", sky)
    ko.rotation_euler = (math.radians(20), 0, math.radians(40))
    scene.collection.objects.link(ko)
    scene.view_settings.exposure = -0.35
    lot = bpy.data.materials.get("lot") or next((m for m in bpy.data.materials if m.name.lower().endswith("lot")), None)
    if lot and lot.use_nodes:      # the cut-away blocks read as a dark cut, like the night version
        for n in lot.node_tree.nodes:
            if "Base Color" in n.inputs:
                n.inputs["Base Color"].default_value = (0.03, 0.03, 0.035, 1)
    for m in bpy.data.materials:   # puddles: dull wet stone by day, not sky-blue holes
        if m.name.lower().startswith(("wet", "a_wet", "puddle", "m_wet")) and m.use_nodes:
            for n in m.node_tree.nodes:
                if "Base Color" in n.inputs:
                    n.inputs["Base Color"].default_value = (0.08, 0.08, 0.085, 1)
                if "Roughness" in n.inputs:
                    n.inputs["Roughness"].default_value = 0.35


def build(camera="close"):
    global CAMERA
    CAMERA = camera
    kit.reset_scene()
    rng = random.Random(1912)
    M = materials()
    dressing.ROUND = 5
    dressing.texture_set({k: M[k] for k in ("brick", "cobble", "stone", "wood", "wood_dark", "teal", "flags", "roof")})
    dressing.moss_and_dirt(M["ashlar"], moss=0.0, dirt=0.35, dirt_h=1.0)
    root = kit.get_collection("Street")
    ground(root, M)
    hotel(kit.get_collection("Hotel", root), M, rng)
    neighbours(kit.get_collection("Neighbours", root), M, rng)
    furn = kit.get_collection("Furniture", root)
    for i, (x, y) in enumerate(ARC_LAMPS):
        toward = (0, -1) if abs(y + 3.15) < 0.1 else (0, 1) if abs(y + 15.85) < 0.1 else (1, 0)
        if abs(x - 3.15) < 0.1:
            toward = (1, 0)
        arc_lamp(furn, M, i, x, y, toward)
    overhead(furn, M)
    streetcar(furn, M)
    touring_car(furn, M, CAR, 180)
    n = crowd(kit.get_collection("Crowd", root), M, rng) if CROWD else 0
    dc = kit.get_collection("Dressing", root)
    props(dc, M)
    setpiece(kit.get_collection("SetPiece", root), M, rng)
    litter(dc, rng)
    lighting(M)
    for o in bpy.data.objects:   # Eevee's shadow pool is limited: small room lights cast none
        if o.type == "LIGHT" and o.data.type == "POINT" and o.data.energy < 300:
            o.data.use_shadow = False
    cam = kit.setup_camera(dict(LOC["cameras"][camera]))
    kit.setup_render(96)
    grade()
    if TIME == "day":
        daylight()
    print(f"[build] crowd={n}")
    return cam


def export_game(out_dir, cam, camera="close"):
    """Same format as export_scene_data.py, for prototype/assets/gilpatrick5/."""
    from export_scene_data import write_png_rgb
    scene = bpy.context.scene
    W, H = scene.render.resolution_x, scene.render.resolution_y
    dst = os.path.join(ROOT, "prototype", "assets", "gilpatrick5" if camera == "close" else "gilpatrick5_" + camera)
    if not CROWD or TIME != "night":
        dst += "_" + TIME            # gilpatrick5_map_night / gilpatrick5_map_day: empty street, people added in the game
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(os.path.join(out_dir, "beauty.png"), os.path.join(dst, "beauty.png"))
    shutil.copyfile(os.path.join(out_dir, "walkmask.png"), os.path.join(dst, "walkmask.png"))
    img = bpy.data.images.load(os.path.join(out_dir, "depth.png"))
    img.colorspace_settings.name = "Non-Color"
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    d = px.reshape(H, W, 4)[::-1, :, 0]
    v = np.round(np.clip(d, 0, 1) * 65535).astype(np.uint16)
    rgb = np.zeros((H, W, 3), dtype=np.uint8)
    rgb[..., 0], rgb[..., 1] = v >> 8, v & 255
    write_png_rgb(os.path.join(dst, "depth16.png"), rgb)
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    pts = {}
    for name, p in LOC["story_points"].items():
        vv = world_to_camera_view(scene, cam, Vector(p))
        pts[name] = {"x": round(vv.x * W, 1), "y": round((1 - vv.y) * H, 1),
                     "depth_m": round(-(inv @ Vector(p)).z, 3), "world": list(p)}
    data = {"location": "gilpatrick5", "camera": camera, "width": W, "height": H,
            "depth_near_m": LOC["depth_near"], "depth_far_m": LOC["depth_far"],
            "pixels_per_metre": W / cam.data.ortho_scale, "rot_x": 60, "rot_z": 45, "points": pts}
    json.dump(data, open(os.path.join(dst, "scene.json"), "w"), indent=1)
    print(f"[export] {dst}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", default="close", choices=sorted(LOC["cameras"]))
    ap.add_argument("--passes", default="beauty,depth,walkmask")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--save-blend", default=None)
    ap.add_argument("--time", default="night", choices=("night", "day"))
    ap.add_argument("--no-crowd", action="store_true")
    ap.add_argument("--scale", type=int, default=100, help="resolution percent (tests)")
    a = ap.parse_args(argv)
    global TIME, CROWD
    TIME, CROWD = a.time, not a.no_crowd
    t0 = time.time()
    cam = build(a.camera)
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    scene.render.resolution_percentage = a.scale
    print(f"[build] {time.time() - t0:.1f}s")
    out = os.path.join(ROOT, "renders", "gilpatrick5", a.camera + ("" if CROWD and TIME == "night" else "_" + TIME))
    os.makedirs(out, exist_ok=True)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    passes = a.passes.split(",")
    times = {}
    if "beauty" in passes:
        scene.render.filepath = os.path.join(out, "beauty.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times["beauty"] = time.time() - t
    if "depth" in passes:
        times["depth"], *_ = kit.render_depth(out, cam, LOC["depth_near"], LOC["depth_far"])
    if "walkmask" in passes:
        times["walkmask"] = kit.render_walkmask(out)
    if a.camera in ("close", "map") and all(p in passes for p in ("beauty", "depth", "walkmask")):
        export_game(out, cam, a.camera)
    print("[done] " + "  ".join(f"{k}={v:.1f}s" for k, v in times.items()))


if __name__ == "__main__":
    main()
