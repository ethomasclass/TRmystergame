"""Hotel Gilpatrick lobby, night of Oct 14, 1912: the game's first interior.

A modest commercial-hotel lobby of the period, cut away like a doll's house so the
iso camera (same 60/45 view and the same 87 px/m as the street) looks in over the
two missing front walls.  Painted materials from the street kit.
  * tile floor, dark wainscot, papered walls, cornice
  * front desk with marble top, the register, a bell, key cubbies with brass keys, a clock
  * a stair with a turned banister, a door to the kitchen passage (after the shot
    Schrank was hustled into the hotel and held near the kitchen until police came)
  * leather chairs, a table, potted palms, a brass spittoon, a rug
  * electric light (1912 hotel: incandescent fixtures), cool night at the windows

  blender -b -P BullMooseCase/scenes/gilpatrick_lobby.py -- [--scale 50] [--passes beauty,depth,walkmask]
Writes renders/gilpatrick_lobby/ and prototype/assets/gilpatrick_lobby/ (beauty, walkmask, depth16, scene.json).
"""
import argparse
import json
import math
import os
import shutil
import sys
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "assets"))
import blockout_kit as kit  # noqa: E402
import painted_assets as pa  # noqa: E402
from painted_materials import G  # noqa: E402
import gilpatrick5 as street  # noqa: E402
import dressing  # noqa: E402
import set_kit as S  # noqa: E402

FLOW = os.path.join(ROOT, "textures", "flow_lobby")   # items painted in Flow, keyed (see flow/in/lobby)

# room: x -7..7 (west wall at -7), y -5..5 (north wall at +5); the camera looks in from +x/-y
X0, X1, Y0, Y1, HWALL = -7.0, 7.0, -5.0, 5.0, 4.2
CAM = {"target": (0.0, 0.0, 1.0), "rot_x": 60, "rot_z": 45, "ortho_scale": 22.0, "distance": 80.0, "resolution": (1920, 1080)}
POINTS = {
    "lobby_start": (5.75, -1.6, 0.0),      # just inside the revolving door
    "lobby_exit": (7.0, -1.6, 0.0),       # the revolving door
    "clerk": (2.26, 1.91, 0.0),            # out by the west end of the desk (Pass 3: keeps the register clear to click)
    "town": (-3.16, -3.2, 0.0), "egg": (1.24, -2.39, 0.6),
    "clue_register": (5.85, 2.25, 1.12),  # on the open (door) end of the desk
    "register_stand": (5.85, 1.2, 0.0),
    "kitchen_door": (3.15, 4.6, 0.0),
    "stairs": (-5.2, -2.6, 0.0),
}


def mats():
    M = street.materials()
    M["tile_a"] = pa.painted("L_tile_a", (0.17, 0.16, 0.14), (0.30, 0.285, 0.25), (0.42, 0.40, 0.35), scale=3.0, grime=0.35)
    M["tile_b"] = pa.painted("L_tile_b", (0.03, 0.05, 0.05), (0.06, 0.09, 0.085), (0.10, 0.14, 0.13), scale=3.0, grime=0.35)
    M["paper"] = pa.painted("L_wallpaper", (0.05, 0.075, 0.06), (0.10, 0.14, 0.11), (0.16, 0.21, 0.16), stretch=(1, 1, 6), grime=0.3)
    M["marble"] = pa.painted("L_marble", (0.22, 0.21, 0.19), (0.38, 0.36, 0.33), (0.55, 0.53, 0.49), scale=2.4, grime=0.2, spec=0.5)
    M["rug"] = pa.painted("L_rug", (0.10, 0.02, 0.015), (0.22, 0.05, 0.03), (0.34, 0.12, 0.05), scale=2.0)
    M["leaf"] = pa.painted("L_palm", (0.01, 0.04, 0.015), (0.03, 0.09, 0.03), (0.08, 0.17, 0.06))
    M["bulb"] = kit.emission_mat("L_bulb", (1.0, 0.78, 0.5), 14.0)
    M["night_glass"] = kit.emission_mat("L_night_glass", (0.25, 0.45, 0.55), 0.55)
    M["clockface"] = kit.emission_mat("L_clockface", (0.85, 0.8, 0.66), 0.35)
    M["paperpage"] = kit.emission_mat("L_page", (0.8, 0.74, 0.6), 0.5)
    # CC0 surfaces (assets_ext, CREDITS.md), painted down in textures/painted_ext
    M["floor"] = pa.painted("L_floor", (0.2, 0.19, 0.17), (0.32, 0.3, 0.27), (0.45, 0.43, 0.39), scale=3.0, grime=0.25)
    dressing.tex_mix(M["floor"], "Tiles074", "ground", 3.0, 0.9, "MIX", (1.05, 1.0, 0.92))
    M["panel"] = M["wood_dark"].copy()
    M["panel"].name = "L_panel"
    dressing.tex_mix(M["panel"], "dark_paneled_wood", "wall", 1.4, 0.75, "MIX", (0.8, 0.62, 0.48))
    dressing.tex_mix(M["marble"], "Marble012", "ground", 1.2, 0.7, "MIX", (1.0, 0.97, 0.9))
    dressing.tex_mix(M["leather"], "brown_leather", "wall", 0.8, 0.6, "MIX", (0.9, 0.7, 0.55))
    dressing.tex_mix(M["rug"], "Fabric026", "ground", 0.7, 0.55, "MULTIPLY", (1.0, 0.85, 0.8))
    dressing.tex_mix(M["paper"], "wallpaper_damask", "wall", 1.1, 0.85, "MIX", (1.15, 1.2, 1.12))
    return M


def card(name, img, c, loc, w, wall="n", rot=0.0, emit=0.0):
    """A flat picture (Flow painting, keyed) hung on a wall: wall n faces -y, w faces +x, top lies on a desk."""
    im = bpy.data.images.load(os.path.join(FLOW, img + ".png"), check_existing=True)
    h = w * im.size[1] / im.size[0]
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (w, h, 1)
    o.rotation_euler = {"n": (math.radians(90), 0, 0), "w": (math.radians(90), 0, math.radians(90)), "top": (0, 0, rot)}[wall]
    for cl in list(o.users_collection):
        cl.objects.unlink(o)
    c.objects.link(o)
    m = bpy.data.materials.new("F_" + name)
    g = G(m)
    t = g.node("ShaderNodeTexImage")
    t.image = im
    p = g.node("ShaderNodeBsdfPrincipled")
    g.link(g.o(p, "BSDF"), g.i(g.node("ShaderNodeOutputMaterial"), "Surface"))
    g.link(g.o(t, "Color"), g.i(p, "Base Color"))
    g.link(g.o(t, "Alpha"), g.i(p, "Alpha"))
    p.inputs["Roughness"].default_value = 0.75
    if emit:
        g.link(g.o(t, "Color"), g.i(p, "Emission Color"))
        p.inputs["Emission Strength"].default_value = emit
    o.data.materials.append(m)
    return o


def wall_items(c):
    YN = Y1 - 0.065
    card("calendar", "calendar", c, (-0.9, YN, 1.9), 0.42)                 # under the balcony
    card("no_spitting", "no_spitting", c, (1.2, YN, 1.7), 0.5)
    card("timetable", "timetable", c, (X1 - 0.08, 1.6, 2.1), 0.5, wall="w")
    card("poster", "poster", c, (X0 + 0.07, 0.4, 2.3), 0.62, wall="w")
    card("founder", "founder", c, (X0 + 0.07, -1.6, 2.7), 0.55, wall="w")
    card("steamer", "steamer", c, (-3.2, YN, 1.8), 0.8)


def box(name, lo, hi, c, m, walk=False, bev=0.01):
    return street.box(name, lo, hi, c, m, walkable=walk, bev=bev)


GROW = 1.12                                 # Ellis: roomier; furniture keeps its size, the floor and aisles grow
LH = 5.05                                   # wall and timber height here: clears a person's head on the gallery
MEZZ_X, MEZZ_Y, MEZZ_Z = 1.6, 2.5, 2.75     # the balcony runs west of x=MEZZ_X, north of y=MEZZ_Y
KDOOR = (2.6, 3.7)                          # kitchen doorway in the north wall (x range)


def room(c, M):
    # checkerboard marble, with the front wall stepping back east of the lounge
    box("floor_w", (X0, Y0, -0.2), (-0.6, Y1, 0.0), c, M["checker"], walk=True, bev=0)
    box("floor_e", (-0.6, Y0 + 1.0, -0.2), (X1, Y1, 0.0), c, M["checker"], walk=True, bev=0)
    for name, lo, hi, m in (("rug_lounge", (-5.6, -4.1), (-2.4, -1.9), "rug"), ("rug_mid", (-1.4, -0.4), (1.6, 1.6), "rug"),
                            ("rug_desk", (2.8, -0.6), (5.8, 1.4), "rug")):
        box(name, (*lo, 0.0), (*hi, 0.012), c, M["rug_" + name[4:]], walk=True, bev=0)
        box(name + "_b", (lo[0] - 0.12, lo[1] - 0.12, 0.0), (hi[0] + 0.12, hi[1] + 0.12, 0.008), c, M["gold"], walk=True, bev=0)
    # west wall and north wall: cracked plaster over dark wainscot; the north wall has the kitchen doorway
    box("wall_w", (X0 - 0.25, Y0, 0), (X0, Y1 + 0.25, LH), c, M["plaster"], bev=0)
    box("wall_n_a", (X0 - 0.25, Y1, 0), (KDOOR[0], Y1 + 0.25, LH), c, M["plaster"], bev=0)
    box("wall_n_b", (KDOOR[1], Y1, 0), (X1, Y1 + 0.25, LH), c, M["plaster"], bev=0)
    box("wall_n_lintel", (KDOOR[0], Y1, 2.45), (KDOOR[1], Y1 + 0.25, LH), c, M["plaster"], bev=0)
    box("wains_w", (X0, Y0, 0), (X0 + 0.06, Y1, 1.15), c, M["panel"])
    box("wains_na", (X0, Y1 - 0.06, 0), (KDOOR[0] - 0.12, Y1, 1.15), c, M["panel"])
    box("wains_nb", (KDOOR[1] + 0.12, Y1 - 0.06, 0), (X1, Y1, 1.15), c, M["panel"])
    box("rail_w", (X0, Y0, 1.13), (X0 + 0.1, Y1, 1.21), c, M["wood"])
    box("rail_na", (X0, Y1 - 0.1, 1.13), (KDOOR[0] - 0.12, Y1, 1.21), c, M["wood"])
    box("rail_nb", (KDOOR[1] + 0.12, Y1 - 0.1, 1.13), (X1, Y1, 1.21), c, M["wood"])
    for k, (lo, hi) in enumerate((((KDOOR[0] - 0.14, Y1 - 0.12, 0), (KDOOR[0], Y1 + 0.05, 2.6)),
                                  ((KDOOR[1], Y1 - 0.12, 0), (KDOOR[1] + 0.14, Y1 + 0.05, 2.6)),
                                  ((KDOOR[0] - 0.14, Y1 - 0.12, 2.45), (KDOOR[1] + 0.14, Y1 + 0.05, 2.62)))):
        box(f"kframe{k}", lo, hi, c, M["wood_dark"], bev=0.01)
    # the kitchen beyond: orange-lit, a range and shelves seen through the doorway
    box("kitchen_floor", (KDOOR[0] - 0.4, Y1, -0.2), (KDOOR[1] + 0.4, Y1 + 2.0, 0.0), c, M["planks"], bev=0)
    box("kitchen_back", (KDOOR[0] - 0.6, Y1 + 2.0, 0), (KDOOR[1] + 0.6, Y1 + 2.2, 2.8), c, M["plaster_warm"], bev=0)
    box("kitchen_range", (KDOOR[0] - 0.2, Y1 + 1.35, 0), (KDOOR[1] + 0.1, Y1 + 1.95, 0.9), c, M["iron"], bev=0.02)
    box("kitchen_hood", (KDOOR[0] - 0.1, Y1 + 1.6, 1.9), (KDOOR[1], Y1 + 2.0, 2.3), c, M["iron"], bev=0.02)
    for k in range(3):
        box(f"kitchen_pot{k}", (KDOOR[0] + 0.1 + k * 0.32, Y1 + 1.5, 0.9), (KDOOR[0] + 0.32 + k * 0.32, Y1 + 1.72, 1.08), c, M["brass"], bev=0.03)
    box("kitchen_shelf", (KDOOR[0] - 0.4, Y1 + 1.85, 1.45), (KDOOR[1] + 0.4, Y1 + 2.0, 1.5), c, M["wood"], bev=0)
    light("kitchen_glow", ((KDOOR[0] + KDOOR[1]) / 2, Y1 + 0.9, 1.6), 1100, (1.0, 0.5, 0.2), 0.3)
    # east: the hotel's outer brick wall north of the entrance, with night windows
    box("wall_e", (X1, 1.0, 0), (X1 + 0.3, Y1 + 0.25, HWALL), c, M["brick"], bev=0)
    for k, y in enumerate((2.2, 4.0)):
        box(f"win_e{k}", (X1 + 0.29, y - 0.5, 0.95), (X1 + 0.31, y + 0.5, 2.75), c, M["night_glass"], bev=0)
        box(f"winf_e{k}", (X1 + 0.28, y - 0.6, 0.85), (X1 + 0.40, y + 0.6, 0.95), c, M["stone"], bev=0.01)
        box(f"winh_e{k}", (X1 + 0.28, y - 0.6, 2.75), (X1 + 0.38, y + 0.6, 2.9), c, M["stone"], bev=0.01)
        for j, (a, b, z0, z1) in enumerate(((-0.5, -0.44, 0.95, 2.75), (0.44, 0.5, 0.95, 2.75), (-0.5, 0.5, 0.95, 1.02), (-0.5, 0.5, 2.68, 2.75), (-0.5, 0.5, 1.82, 1.89), (-0.02, 0.02, 0.95, 2.75))):
            box(f"winsash{k}{j}", (X1 + 0.3, y + a, z0), (X1 + 0.35, y + b, z1), c, M["wood_dark"], bev=0)
    box("corner_e", (X1, 0.7, 0), (X1 + 0.4, 1.0, HWALL), c, M["stone"], bev=0.02)
    # cut front edge: a low plaster wall with a stone cap, stepping back past the lounge
    box("skirt_s1", (X0, Y0 - 0.25, 0), (-0.6, Y0, 0.45), c, M["plaster"], bev=0)
    box("skirt_s1c", (X0 - 0.02, Y0 - 0.28, 0.45), (-0.6, Y0 + 0.03, 0.52), c, M["stone"], bev=0.01)
    box("skirt_j", (-0.85, Y0, 0), (-0.6, Y0 + 1.0, 0.45), c, M["plaster"], bev=0)
    box("skirt_s2", (-0.6, Y0 + 0.75, 0), (X1 - 1.4, Y0 + 1.0, 0.45), c, M["plaster"], bev=0)
    box("skirt_s2c", (-0.88, Y0 + 0.72, 0.45), (X1 - 1.4, Y0 + 1.03, 0.52), c, M["stone"], bev=0.01)
    box("skirt_e", (X1, Y0 + 1.0, 0), (X1 + 0.25, -2.9, 0.45), c, M["plaster"], bev=0)
    # the street step outside the revolving door: wet stone
    box("street_step", (X1 - 0.2, -3.2, -0.25), (X1 + 1.6, 0.4, -0.02), c, M["wet_stone"], bev=0.02)


def mezzanine(c, M):
    """the gallery over the north-west of the lobby, on posts with knee braces, a stair climbing beyond"""
    box("mezz_deck", (X0, MEZZ_Y, MEZZ_Z - 0.28), (MEZZ_X, Y1, MEZZ_Z), c, M["wood_dark"], bev=0.01)
    box("mezz_floor", (X0, MEZZ_Y + 0.05, MEZZ_Z), (MEZZ_X - 0.05, Y1, MEZZ_Z + 0.02), c, M["rug"], bev=0)
    box("mezz_fascia", (X0, MEZZ_Y - 0.06, MEZZ_Z - 0.5), (MEZZ_X + 0.06, MEZZ_Y + 0.08, MEZZ_Z), c, M["wood"], bev=0.01)
    S.balustrade("mezz_bal", (X0 + 1.62, MEZZ_Y + 0.05), (MEZZ_X - 0.02, MEZZ_Y + 0.05), MEZZ_Z, c, M, post="rail_red")
    S.balustrade("mezz_bal_e", (MEZZ_X - 0.02, MEZZ_Y + 0.05), (MEZZ_X - 0.02, Y1 - 0.1), MEZZ_Z, c, M, post="rail_red")
    for k, x in enumerate((-4.4, -1.4, MEZZ_X - 0.1)):
        box(f"mezz_post{k}", (x - 0.13, MEZZ_Y - 0.06, 0), (x + 0.13, MEZZ_Y + 0.2, MEZZ_Z - 0.28), c, M["wood"], bev=0.02)
        box(f"mezz_base{k}", (x - 0.18, MEZZ_Y - 0.11, 0), (x + 0.18, MEZZ_Y + 0.25, 0.3), c, M["wood_dark"], bev=0.02)
        for d in (-1, 1):
            b = kit.box(f"mezz_brace{k}{d}", (0.11, 0.11, 0.85), c, M["wood_dark"])
            b.location = (x + d * 0.3, MEZZ_Y + 0.07, MEZZ_Z - 0.58)
            b.rotation_euler = (0, math.radians(-40) * d, 0)
    # the gallery is a real floor: two guest rooms open off it, their doors shut for the night
    for k, (x, num) in enumerate(((-4.9, "12"), (-1.2, "14"))):
        z = MEZZ_Z + 0.02
        box(f"gdoor_f{k}", (x - 0.56, Y1 - 0.09, z), (x + 0.56, Y1 - 0.01, z + 2.18), c, M["wood_dark"], bev=0.01)
        box(f"gdoor{k}", (x - 0.46, Y1 - 0.12, z), (x + 0.46, Y1 - 0.05, z + 2.08), c, M["wood"], bev=0.01)
        for j, (a, b) in enumerate(((0.18, 0.85), (1.0, 1.9))):
            box(f"gdoor_p{k}{j}", (x - 0.34, Y1 - 0.135, z + a), (x + 0.34, Y1 - 0.11, z + b), c, M["wood_dark"], bev=0.01)
        kit.blob(f"gdoor_k{k}", 0.035, (1, 1, 1), c, M["brass"]).location = (x + 0.39, Y1 - 0.16, z + 0.95)
        box(f"gdoor_plate{k}", (x - 0.1, Y1 - 0.15, z + 1.6), (x + 0.1, Y1 - 0.13, z + 1.76), c, M["brass"], bev=0.005)
        box(f"gdoor_mat{k}", (x - 0.45, Y1 - 0.75, z), (x + 0.45, Y1 - 0.2, z + 0.012), c, M["rug_lounge"], bev=0)
    # the grand staircase: up the west wall from the lounge to the gallery, newel lamp at the foot
    GX0, GX1, GY0, GN, GRISE, GRUN = X0 + 0.1, X0 + 1.55, MEZZ_Y - 12 * 0.32, 12, MEZZ_Z / 12, 0.32
    S.stair("grandstair", GX0, GX1, GY0, GN, GRISE, GRUN, c, M, runner="rug")
    box("grandstair_string", (GX1 - 0.02, GY0, 0), (GX1 + 0.1, MEZZ_Y, 0.25), c, M["wood_dark"], bev=0.01)
    S.slope_rail("grand_rail", (GX1 + 0.04, GY0 + 0.05, 0.2), (GX1 + 0.04, MEZZ_Y + 0.02, MEZZ_Z + 0.04), c, M, h=0.92, rail="rail_red", newels=(False, False))
    box("grand_newel", (GX1 - 0.07, GY0 - 0.25, 0), (GX1 + 0.17, GY0 - 0.01, 1.15), c, M["wood_dark"], bev=0.02)
    box("grand_newel_cap", (GX1 - 0.11, GY0 - 0.29, 1.15), (GX1 + 0.21, GY0 + 0.03, 1.22), c, M["wood"], bev=0.02)
    kit.cylinder("newel_lamp_post", 0.025, 0.55, c, M["brass"], segments=8).location = (GX1 + 0.05, GY0 - 0.13, 1.22)
    kit.blob("newel_lamp_globe", 0.13, (1, 1, 1.15), c, M["bulb"]).location = (GX1 + 0.05, GY0 - 0.13, 1.86)
    light("newel_lamp", (GX1 + 0.2, GY0 - 0.25, 1.85), 160, (1.0, 0.72, 0.42), 0.12)
    box("grand_landing_rug", (GX0 + 0.1, GY0 - 1.3, 0.0), (GX1 - 0.1, GY0 - 0.05, 0.012), c, M["rug_lounge"] if "rug_lounge" in M else M["rug"], bev=0)
    # overhead timbers: a beam over the gallery front and two cross beams with braces
    S.beam("beam_front", (X0, MEZZ_Y - 0.12, LH - 0.28), (X1 - 0.3, MEZZ_Y + 0.14, LH), c, M)
    for k, x in enumerate((-4.4, -1.4, 3.0)):
        S.beam(f"beam_x{k}", (x - 0.13, MEZZ_Y, LH - 0.26), (x + 0.13, Y1, LH - 0.02), c, M)
    # under the gallery: a door to the back stair, coat hooks, a framed print
    box("back_door", (-2.8, Y1 - 0.12, 0), (-1.9, Y1 - 0.04, 2.3), c, M["wood"], bev=0.02)
    box("back_door_f", (-2.95, Y1 - 0.1, 0), (-1.75, Y1 - 0.02, 2.42), c, M["wood_dark"], bev=0.01)
    box("hook_rail", (-1.2, Y1 - 0.1, 1.7), (0.4, Y1 - 0.04, 1.8), c, M["wood_dark"], bev=0.01)
    for k, x in enumerate((-0.9, -0.3)):
        box(f"coat{k}", (x - 0.2, Y1 - 0.3, 0.75), (x + 0.2, Y1 - 0.06, 1.72), c, M["coat"][k % len(M["coat"])], bev=0.06)
    box("hat_case", (-1.0, Y1 - 0.6, 0), (-0.3, Y1 - 0.15, 0.45), c, M["leather"], bev=0.03)


def desk(c, M):
    """L-shaped front desk against the north-east, key pigeonholes with a carved crest behind it"""
    box("desk", (3.0, 1.9, 0), (6.2, 2.6, 1.05), c, M["panel"], bev=0.02)
    box("desk_top", (2.92, 1.82, 1.05), (6.3, 2.68, 1.12), c, M["marble"], bev=0.015)
    box("desk_ret", (3.0, 2.6, 0), (3.7, 4.0, 1.05), c, M["panel"], bev=0.02)
    box("desk_ret_top", (2.92, 2.6, 1.05), (3.78, 4.08, 1.12), c, M["marble"], bev=0.015)
    for k in range(5):
        x = 3.25 + k * 0.6
        box(f"desk_panel{k}", (x, 1.86, 0.2), (x + 0.44, 1.9, 0.85), c, M["wood"], bev=0.005)
    box("desk_kick", (3.0, 1.85, 0), (6.2, 1.9, 0.12), c, M["iron"], bev=0)
    card("register", "register", c, (5.85, 2.25, 1.125), 0.7, wall="top", emit=0.15)
    kit.blob("bell", 0.07, (1, 1, 0.7), c, M["brass"]).location = (4.4, 2.1, 1.16)
    box("blotter", (3.3, 2.0, 1.12), (3.75, 2.45, 1.125), c, M["leather"], bev=0)
    kit.cylinder("desklamp_post", 0.02, 0.42, c, M["brass"]).location = (3.35, 3.2, 1.12)
    kit.blob("desklamp_shade", 0.16, (1.4, 0.8, 0.45), c, M["green_glass"]).location = (3.35, 3.2, 1.56)
    light("desklamp", (3.35, 3.05, 1.4), 140, (1.0, 0.78, 0.5), 0.1)
    # pigeonholes with brass keys
    box("cubby", (4.0, Y1 - 0.45, 1.15), (6.8, Y1 - 0.06, 3.1), c, M["wood_dark"], bev=0.01)
    box("cubby_base", (3.9, Y1 - 0.55, 0), (6.9, Y1 - 0.06, 1.15), c, M["panel"], bev=0.02)
    for r in range(5):
        for k in range(8):
            x, z = 4.08 + k * 0.335, 1.22 + r * 0.36
            box(f"hole{r}_{k}", (x, Y1 - 0.47, z), (x + 0.28, Y1 - 0.22, z + 0.29), c, M["iron"], bev=0)
            if (r * 7 + k * 3) % 5:
                box(f"key{r}_{k}", (x + 0.12, Y1 - 0.49, z + 0.05), (x + 0.16, Y1 - 0.47, z + 0.22), c, M["brass"], bev=0)
    crest = kit.cylinder("cubby_crest", 1.4, 0.2, c, M["wood_dark"], segments=24)
    crest.rotation_euler = (math.radians(90), 0, 0)
    crest.scale = (1, 0.42, 1)
    crest.location = (5.4, Y1 - 0.05, 3.1)
    kit.blob("crest_medal", 0.2, (1, 0.3, 0.7), c, M["gold"]).location = (5.4, Y1 - 0.28, 3.32)
    face = kit.blob("clock", 0.26, (1, 0.12, 1), c, M["clockface"])
    face.location = (3.4, Y1 - 0.1, 2.75)
    kit.blob("clock_rim", 0.3, (1, 0.08, 1), c, M["wood_dark"]).location = (3.4, Y1 - 0.06, 2.71)
    S.clock_hands("clock", (3.4, Y1 - 0.145, 3.01), 0.26, c, M, 11, 10)
    dressing.prop("potted_plant_01", (3.25, 3.8, 1.12), 40, c, 0.5)


def furniture(c, M):
    P = lambda pid, loc, rot=0, sc=1.0: dressing.prop(pid, loc, rot, c, sc)
    # lounge (front left): two leather chairs on the rug, spittoon, the grandfather clock and radiator on the west wall
    P("ArmChair_01", (-4.4, -2.6, 0), 135)
    P("ArmChair_01", (-3.3, -3.7, 0), 160)
    P("vintage_grandfather_clock_01", (X0 + 0.35, -2.95, 0.0), -90)
    S.radiator("radiator", X0 + 0.2, -3.95, 1.0, c, M)
    S.coat_tree("coat_tree_w", -5.9, -4.5, c, M)
    kit.blob("spittoon_a", 0.16, (1, 1, 0.8), c, M["brass"]).location = (-2.4, -4.3, 0.13)
    # the luggage cart and the settee under the gallery
    for k, x in enumerate((-5.95, -4.95)):
        kit.cylinder(f"cart_up{k}", 0.03, 1.8, c, M["brass"], segments=8).location = (x, 3.3, 0.25)
    box("cart_base", (-6.1, 2.95, 0.15), (-4.8, 3.65, 0.25), c, M["wood_dark"], bev=0.02)
    box("cart_top", (-6.0, 3.28, 2.02), (-4.9, 3.34, 2.08), c, M["brass"], bev=0.01)
    box("cart_case", (-5.85, 3.0, 0.25), (-5.1, 3.55, 0.75), c, M["leather"], bev=0.04)
    P("vintage_suitcase", (-5.4, 3.3, 0.75), 10, 0.9)
    kit.cylinder("umbrella_stand", 0.17, 0.65, c, M["brass"], segments=16).location = (-3.9, Y1 - 0.4, 0)
    P("Sofa_01", (-0.4, 3.8, 0), 0, 0.85)
    # the middle: a table and chairs, a big palm by the door, a coat tree
    P("round_wooden_table_01", (1.2, -2.3, 0), 0, 0.6)
    P("GreenChair_01", (0.2, -2.6, 0), 80)
    P("GreenChair_01", (2.2, -1.9, 0), 250)
    news = box("table_paper", (1.0, -2.5, 0.6), (1.45, -2.15, 0.61), c, M["paperpage"], bev=0)
    news.rotation_euler = (0, 0, 0.3)
    P("potted_plant_02", (4.6, -3.3, 0.0), 30, 2.2)
    S.coat_tree("coat_tree_e", 5.4, 0.6, c, M)
    kit.blob("spittoon_b", 0.16, (1, 1, 0.8), c, M["brass"]).location = (2.6, 1.6, 0.13)
    S.revolving_door("revolver", X1 + 0.3, -1.6, c, M)


def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("lobby_night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.02, 0.05, 0.06, 1)
    g.i(bg, "Strength").default_value = 0.7
    g.link(g.o(bg, "Background"), g.i(g.node("ShaderNodeOutputWorld"), "Surface"))
    c = kit.get_collection("Lobby")
    S.chandelier("chand_w", (-2.6, 0.0, HWALL), c, M, e=950, arms=10, r=0.85, drop=0.7)
    S.chandelier("chand_e", (1.0, -0.4, HWALL), c, M, e=650)
    for k, (loc, wall) in enumerate((((X0 + 0.06, -2.2, 2.75), "w"), ((X0 + 0.06, 0.9, 3.6), "w"),
                                      ((-3.4, Y1 - 0.06, 2.1), "n"), ((1.9, Y1 - 0.06, 2.1), "n"), ((4.2, Y1 - 0.06, 3.35), "n"))):
        S.sconce(f"sconce{k}", loc, c, M, e=70, wall=wall)
    light("mezz_glow", (-3.0, 3.7, MEZZ_Z + 1.7), 260, (1.0, 0.7, 0.42), 0.4)
    # teal night: through the revolving door and the east windows
    for k, (loc, rot, e) in enumerate((((X1 + 1.8, -1.6, 1.6), (0, math.radians(-90), 0), 520),
                                         ((X1 + 1.2, 3.0, 2.5), (0, math.radians(-90), 0), 200),
                                         ((X1 + 3.0, 2.5, 2.5), (0, math.radians(90), 0), 90))):
        a = bpy.data.lights.new(f"night{k}", "AREA")
        a.energy, a.color, a.size = e, (0.35, 0.65, 0.8), 2.4
        o = bpy.data.objects.new(f"night{k}", a)
        o.location, o.rotation_euler = loc, rot
        scene.collection.objects.link(o)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (X0 - 1, Y0 - 1, 0), (X1 + 2, Y1 + 1, 4.5), fx,
                         kit.volume_mat("L_haze", (0.95, 0.74, 0.5), 0.018, 0.5))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


def light(name, loc, e, col=(1.0, 0.76, 0.46), size=0.15):
    return S.light(name, loc, e, col, size)


def build():
    kit.reset_scene()
    M = mats()
    M.update(rich_mats())
    c = kit.get_collection("Lobby")
    room(c, M)
    mezzanine(c, M)
    arch = set(bpy.data.objects)
    desk(c, M)
    furniture(c, M)
    S.add_arch(arch, "revolver")
    wall_items(c)
    lighting(M)
    S.grow_room(GROW, arch)
    import room_finish
    room_finish.finish("gilpatrick_lobby", c, M, GROW)
    cam = S.big_cam(CAM, 21.0, H=1280, rot_z=30, target=(0.3, 0.2, 1.95))
    kit.setup_render(64)
    street.grade()
    bpy.context.scene.view_settings.exposure = 0.65
    return cam


def rich_mats():
    return {
        "checker": S.checker("L2_checker", 0.6, a=(0.5, 0.45, 0.36), b=(0.03, 0.026, 0.022), wear=0.75),
        "plaster": S.plaster("L2_plaster", (0.36, 0.31, 0.22), (0.55, 0.49, 0.37), (0.7, 0.64, 0.5)),
        "plaster_warm": S.plaster("L2_plaster_k", (0.4, 0.25, 0.12), (0.6, 0.4, 0.2), (0.75, 0.55, 0.3), crack=0.4),
        "brick": S.brick("L2_brick"),
        "planks": S.planks("L2_planks"),
        "wet_stone": S.wet_stone("L2_wet"),
        "rail_red": pa.painted("L2_rail_red", (0.09, 0.015, 0.01), (0.2, 0.04, 0.025), (0.32, 0.08, 0.04), stretch=(1, 1, 6)),
        "green_glass": kit.emission_mat("L2_green_glass", (0.15, 0.6, 0.3), 1.5),
        "glass_warm": kit.emission_mat("L2_glass_warm", (1.0, 0.82, 0.55), 3.0),
        "rug_lounge": S.rug("L2_rug_a"),
        "rug_mid": S.rug("L2_rug_b", field=(0.2, 0.06, 0.03), border=(0.03, 0.06, 0.07)),
        "rug_desk": S.rug("L2_rug_c", field=(0.16, 0.03, 0.04)),
    }


def nav_floor(cam, name, points):
    """measure every real floor before the passes repaint and squash the scene; export_game notes it in scene.json"""
    import nav_export
    points = dict(points)
    n = nav_export.export(cam, [points["lobby_start"]], os.path.join(ROOT, "prototype", "assets", name), name)
    json.dump(n, open(os.path.join(ROOT, "prototype", "assets", name, "nav.json"), "w"))


def export_game(out_dir, cam, name="gilpatrick_lobby", points=None):
    points = points or S.grow_points(POINTS, GROW)
    from export_scene_data import write_png_rgb
    scene = bpy.context.scene
    W, H = scene.render.resolution_x * scene.render.resolution_percentage // 100, scene.render.resolution_y * scene.render.resolution_percentage // 100
    dst = os.path.join(ROOT, "prototype", "assets", name)
    os.makedirs(dst, exist_ok=True)
    for f in ("beauty.png", "walkmask.png"):
        shutil.copyfile(os.path.join(out_dir, f), os.path.join(dst, f))
    if os.path.exists(os.path.join(out_dir, "light.png")):
        shutil.copyfile(os.path.join(out_dir, "light.png"), os.path.join(dst, "light.png"))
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
    for pn, p in points.items():
        vv = world_to_camera_view(scene, cam, Vector(p))
        pts[pn] = {"x": round(vv.x * W, 1), "y": round((1 - vv.y) * H, 1), "depth_m": round(-(inv @ Vector(p)).z, 3), "world": list(p)}
    data = {"location": name, "camera": "lobby", "width": W, "height": H,
            "depth_near_m": street.LOC["depth_near"], "depth_far_m": street.LOC["depth_far"],
            "pixels_per_metre": W / cam.data.ortho_scale, "rot_x": round(math.degrees(cam.rotation_euler.x)),
            "rot_z": round(math.degrees(cam.rotation_euler.z)), "points": pts, "light": os.path.exists(os.path.join(dst, "light.png"))}
    nj = os.path.join(dst, "nav.json")
    if os.path.exists(nj):
        data["nav"] = json.load(open(nj))
        for k, q in points.items():      # the height a person stands at by each marker
            pts[k]["z"] = round(q[2], 3)
    json.dump(data, open(os.path.join(dst, "scene.json"), "w"), indent=1)
    print(f"[export] {dst}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", default="beauty,depth,walkmask")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=int, default=100)
    a = ap.parse_args(argv)
    t0 = time.time()
    cam = build()
    nav_floor(cam, "gilpatrick_lobby", S.grow_points(POINTS, GROW))
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    scene.render.resolution_percentage = a.scale
    out = os.path.join(ROOT, "renders", "gilpatrick_lobby")
    os.makedirs(out, exist_ok=True)
    print(f"[build] {time.time() - t0:.1f}s")
    passes = a.passes.split(",")
    if "beauty" in passes:
        scene.render.filepath = os.path.join(out, "beauty.png")
        bpy.ops.render.render(write_still=True)
        import room_finish
        room_finish.light_pass(out)
    if "depth" in passes:
        kit.render_depth(out, cam, street.LOC["depth_near"], street.LOC["depth_far"])
    if "walkmask" in passes:
        kit.render_walkmask(out)
    if all(p in passes for p in ("beauty", "depth", "walkmask")):
        export_game(out, cam)
    print(f"[done] {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
