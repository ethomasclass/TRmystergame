"""Central Police Station, Milwaukee, late on Oct 14, 1912: the game's second interior.

Plausible 1912 station main room (no interior photographs to hand; the building stood at
Broadway, 1885-1930): a tall raised desk-sergeant's bench with a brass rail and the booking
ledger, a call-box/telegraph board on the wall, notice boards, wooden benches, a pot-bellied
stove, electric bulbs, and at the back a barred door onto the holding cells, where the
shooter sits.  Same cut-away camera, kit and painted look as gilpatrick_lobby.py.

  blender -b -P BullMooseCase/scenes/police_station.py -- [--scale 50] [--passes beauty,depth,walkmask]
Writes renders/police_station/ and prototype/assets/police_station/.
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
sys.path.insert(0, HERE)
import gilpatrick_lobby as L  # noqa: E402  (room size, camera, card(), materials)
import set_kit as S  # noqa: E402
from gilpatrick_lobby import kit, pa, dressing, street, G, ROOT, X0, X1, Y0, Y1, HWALL  # noqa: E402

GROW = 1.12
POINTS = {
    "town": (-5.59, -3.0, 0.0), "egg": (6.29, -3.72, 2.1),
    "lobby_start": (-2.75, -4.2, 0.0),     # just inside the street entrance (front wall, west)
    "lobby_exit": (-2.75, -5.15, 0.0),      # the tiled vestibule
    "clerk": (-2.45, 2.1, 0.6),            # the desk sergeant, up on his platform
    "clue_register": (-4.1, 1.3, 1.77),    # the booking ledger on the bench
    "register_stand": (-3.5, 0.42, 0.6),    # up on the platform, before the bench
    "clue_notes": (1.3, -3.0, 0.84),       # Schrank's papers on the front desk
    "notes_stand": (1.3, -1.9, 0.0),
    "prisoner": (2.95, 3.9, 0.2),          # Schrank, in the middle cell
    "prisoner_stand": (2.95, 2.0, 0.2),    # on the tiled step outside the bars
    "kitchen_door": (0.0, 0.0, 0.0),       # (unused name kept for the exporter)
    "stairs": (-6.3, -1.4, 0.0),
}
PLAT_Z = 0.6           # the desk sergeant's platform (west)
CELL_Z = 0.2           # the cell block's tiled step (north)
CELL_Y = 2.6           # bars line
BAY = (-1.2, 6.8)      # cell block x range
DOOR = (-3.6, -1.9)    # street entrance in the front wall (x range)


def mats():
    M = L.mats()
    M.update({
        "planks": S.planks("P2_planks", wear=0.3, fac=0.95),
        "plaster": S.plaster("P2_plaster", (0.3, 0.3, 0.24), (0.47, 0.47, 0.38), (0.62, 0.62, 0.52), brick_tint=(0.8, 0.5, 0.4)),
        "brick": S.brick("P2_brick", soot=0.8, tint=(0.5, 0.33, 0.27)),
        "checker": S.checker("P2_checker", 0.42, a=(0.6, 0.58, 0.52), b=(0.05, 0.05, 0.05), wear=0.6),
        "marble": S.checker("P2_marble_cap", 50.0, a=(0.55, 0.53, 0.5), b=(0.55, 0.53, 0.5), wear=0.2),
        "rust": S.rust("P2_rust", fac=0.35),
        "green_glass": kit.emission_mat("P2_green_glass", (0.15, 0.6, 0.3), 1.5),
        "board": kit.flat_mat("P_cork", (0.16, 0.1, 0.05), rough=0.9),
        "glass_warm": kit.emission_mat("P2_glass_warm", (1.0, 0.82, 0.55), 3.0),
        "bed": pa.painted("P2_blanket", (0.08, 0.09, 0.1), (0.16, 0.18, 0.2), (0.26, 0.28, 0.3)),
    })
    return M


def box(name, lo, hi, c, m, walk=False, bev=0.01):
    return L.box(name, lo, hi, c, m, walk=walk, bev=bev)


def crumble(name, x, y0, y1, ztop, c, M, along="y", seed=0):
    """a broken wall end: brick courses stepping down unevenly"""
    import random
    rnd = random.Random(seed)
    z = 0.0
    while z < ztop:
        d = (ztop - z) / ztop * 0.9 + rnd.uniform(-0.15, 0.25)
        if along == "y":
            box(f"{name}_{z:.2f}", (x - 0.25, y0, z), (x + 0.02, y0 + max(0.12, d), z + 0.075), c, M["brick"], bev=0.004)
        else:
            box(f"{name}_{z:.2f}", (y0, x - 0.25, z), (y0 + max(0.12, d), x + 0.02, z + 0.075), c, M["brick"], bev=0.004)
        z += 0.08


def room(c, M):
    box("floor", (X0, Y0, -0.2), (X1, Y1, 0.0), c, M["planks"], walk=True, bev=0)
    for k in range(6):   # a few loose, darker boards
        x = -1.5 + k * 1.35
        box(f"board{k}", (x, -2.5 + (k % 3) * 0.9, 0.0), (x + 0.9, -2.35 + (k % 3) * 0.9, 0.006), c, M["wood_dark"], walk=True, bev=0)
    # back (north) wall: sooty brick with high barred windows into the cells
    box("wall_n", (X0 - 0.25, Y1, 0), (X1 + 0.3, Y1 + 0.3, HWALL), c, M["brick"], bev=0)
    for k, x in enumerate((0.3, 2.9, 5.5)):
        box(f"cwin{k}", (x - 0.55, Y1 - 0.01, 2.3), (x + 0.55, Y1 + 0.02, 3.4), c, M["night_glass"], bev=0)
        for j in range(6):
            kit.cylinder(f"cwinbar{k}_{j}", 0.018, 1.1, c, M["iron"], segments=6).location = (x - 0.45 + j * 0.18, Y1 - 0.05, 2.3)
        box(f"cwinsill{k}", (x - 0.65, Y1 - 0.12, 2.2), (x + 0.65, Y1, 2.3), c, M["stone"], bev=0.01)
    # west wall: plaster gone in patches over wainscot, the cut edge broken brick
    box("wall_w", (X0 - 0.25, Y0 + 0.6, 0), (X0, Y1, HWALL), c, M["plaster"], bev=0)
    box("wains_w", (X0, Y0 + 0.6, 0), (X0 + 0.06, Y1, 1.1), c, M["panel"])
    box("wains_nw", (X0, Y1 - 0.06, 0), (-1.3, Y1, 1.1), c, M["panel"])
    box("plaster_nw", (X0, Y1 - 0.05, 1.1), (-1.3, Y1, HWALL - 0.15), c, M["plaster"], bev=0)
    box("pipe_run", (X0 + 0.1, Y1 - 0.12, 3.6), (-1.4, Y1 - 0.07, 3.66), c, M["iron"], bev=0.01)
    box("pipe_drop", (-6.2, Y1 - 0.12, 2.2), (-6.14, Y1 - 0.07, 3.66), c, M["iron"], bev=0.01)
    crumble("crumble_w", X0, Y0, Y0 + 0.6, HWALL, c, M, seed=3)
    # east wall: brick, crumbling at its cut end
    box("wall_e", (X1, -2.0, 0), (X1 + 0.3, Y1 + 0.3, 3.0), c, M["brick"], bev=0)
    crumble("crumble_e", X1 + 0.27, -2.9, -2.0, 2.9, c, M, seed=7)
    S.light("east_fill", (X1 + 3.0, 0.5, 2.0), 260, (0.35, 0.6, 0.85), 2.0)
    # front: a low wall with a marble cap, open at the entrance; a tiled vestibule outside
    for k, (x0, x1) in enumerate(((X0, DOOR[0]), (DOOR[1], X1))):
        box(f"front{k}", (x0, Y0 - 0.25, 0), (x1, Y0, 0.38), c, M["plaster"], bev=0)
        box(f"frontcap{k}", (x0 - 0.02, Y0 - 0.3, 0.38), (x1 + 0.02, Y0 + 0.05, 0.48), c, M["marble"], bev=0.02)
    box("eastlow", (X1, Y0, 0), (X1 + 0.25, -2.9, 0.38), c, M["plaster"], bev=0)
    box("eastlowcap", (X1 - 0.05, Y0 - 0.3, 0.38), (X1 + 0.3, -2.9, 0.48), c, M["marble"], bev=0.02)
    box("vestibule", (DOOR[0] - 0.3, Y0 - 1.6, -0.2), (DOOR[1] + 0.3, Y0 + 0.02, 0.0), c, M["checker"], walk=True, bev=0)
    box("vest_entry", (DOOR[0], Y0 - 0.3, -0.05), (DOOR[1], Y0 + 0.6, 0.004), c, M["checker"], walk=True, bev=0)


def cells(c, M):
    """three cells behind bars on a tiled step along the back wall"""
    box("cell_step", (BAY[0], CELL_Y - 1.0, 0), (BAY[1], Y1, CELL_Z), c, M["checker"], walk=True, bev=0.01)
    for k in range(3):   # concrete step nosing at the front edge, two stair blocks
        pass
    box("cell_nose", (BAY[0], CELL_Y - 1.04, CELL_Z - 0.04), (BAY[1], CELL_Y - 0.96, CELL_Z + 0.01), c, M["stone"], walk=True, bev=0.005)
    box("cell_floor", (BAY[0], CELL_Y, CELL_Z), (BAY[1], Y1, CELL_Z + 0.01), c, M["concrete"], bev=0)
    S.cell_bars("bars", BAY[0] + 0.05, BAY[1] - 0.05, CELL_Y, c, M, h=3.1 - CELL_Z, door=None)
    for o in [o for o in bpy.data.objects if o.name.startswith("bars_")]:
        o.location.z += CELL_Z
    for k, x in enumerate((BAY[0], 1.65, 4.25, BAY[1])):    # partitions: posts and side bars
        box(f"cpost{k}", (x - 0.08, CELL_Y - 0.08, CELL_Z), (x + 0.08, CELL_Y + 0.08, 3.25), c, M["rust"], bev=0.01)
        if 0 < k < 3:
            for j in range(int((Y1 - CELL_Y) / 0.16)):
                kit.cylinder(f"cside{k}_{j}", 0.02, 2.9, c, M["iron"], segments=6).location = (x, CELL_Y + 0.15 + j * 0.16, CELL_Z)
    box("bars_header", (BAY[0], CELL_Y - 0.1, 3.1), (BAY[1], CELL_Y + 0.1, 3.3), c, M["rust"], bev=0.01)
    box("cellblock_plate", (1.95, CELL_Y - 0.16, 3.12), (3.95, CELL_Y - 0.1, 3.3), c, M["brass"], bev=0.01)
    for k in range(9):   # rivets along the header
        kit.blob(f"hdr_rivet{k}", 0.03, (1, 0.6, 1), c, M["brass"]).location = (BAY[0] + 0.4 + k * 0.95, CELL_Y - 0.11, 3.2)
    # Schrank's cell: a stool, his coat on the hook, a tin plate untouched, a blanket folded
    box("schrank_stool", (3.4, 3.2, CELL_Z), (3.75, 3.55, CELL_Z + 0.45), c, M["wood"], bev=0.02)
    box("schrank_plate", (3.45, 3.25, CELL_Z + 0.45), (3.7, 3.5, CELL_Z + 0.47), c, M["iron"], bev=0.005)
    box("schrank_coat", (4.05, Y1 - 0.2, 1.0), (4.4, Y1 - 0.06, 1.95), c, M["coat"][0] if "coat" in M else M["wood_dark"], bev=0.05)
    box("schrank_blanket", (2.2, Y1 - 0.8, CELL_Z + 0.45), (2.7, Y1 - 0.15, CELL_Z + 0.55), c, M["bed"], bev=0.03)
    for k, x in enumerate((0.2, 2.95, 5.5)):   # each cell: a cot, a bucket, a lock on its door
        box(f"cot{k}", (x - 0.9, Y1 - 0.85, CELL_Z), (x + 0.6, Y1 - 0.12, CELL_Z + 0.45), c, M["bed"], bev=0.04)
        box(f"cotframe{k}", (x - 0.92, Y1 - 0.87, CELL_Z), (x + 0.62, Y1 - 0.1, CELL_Z + 0.3), c, M["rust"], bev=0.01)
        box(f"lock{k}", (x + 0.35, CELL_Y - 0.1, 1.0), (x + 0.55, CELL_Y + 0.02, 1.25), c, M["brass"], bev=0.01)
    dressing.prop("wooden_bucket_01", (5.9, 3.4, CELL_Z), 0, c, 0.8)
    S.pipe_rail("cellrail_w", [(BAY[0] + 0.05, CELL_Y - 1.0), (BAY[0] + 0.05, CELL_Y - 0.1)], 0.95, c, M)


def bench_desk(c, M):
    """the desk sergeant's raised platform: high bench, brass rail, steps at the front-left and on the east"""
    PX0, PX1, PY0 = X0, -1.9, -0.1
    box("plat", (PX0, PY0, 0), (PX1, Y1, PLAT_Z), c, M["planks"], walk=True, bev=0.01)
    box("plat_face", (PX0, PY0 - 0.03, 0), (PX1, PY0, PLAT_Z), c, M["panel"], bev=0.005)
    S.stair("plat_steps", -6.9, -5.7, PY0, 3, PLAT_Z / 3, 0.32, c, M, dirn=-1, tread="wood_dark", body="wood")
    for o in [o for o in bpy.data.objects if o.name.startswith("plat_steps")]:
        pass
    # the steps climb north from the floor: rebuild them the right way round
    for o in [o for o in bpy.data.objects if o.name.startswith("plat_steps")]:
        bpy.data.objects.remove(o, do_unlink=True)
    for k in range(3):
        y0 = PY0 - (3 - k) * 0.32
        box(f"pstep{k}", (-6.9, y0, 0), (-5.7, y0 + 0.34, (k + 1) * PLAT_Z / 3), c, M["wood"], walk=True, bev=0.01)
    S.pipe_rail("prail_f", [(-5.6, PY0 - 0.04), (PX1 - 0.04, PY0 - 0.04), (PX1 - 0.04, Y1 - 0.1)], 0.95 + PLAT_Z, c, M)
    S.pipe_rail("prail_s", [(-5.62, PY0 - 0.96), (-5.62, PY0 - 0.04)], 0.95 + PLAT_Z * 0.6, c, M)
    # the bench: tall panelled front facing the room, a sloped top with the ledger
    box("bench", (-5.4, 1.0, PLAT_Z), (-2.9, 1.7, PLAT_Z + 1.1), c, M["panel"], bev=0.02)
    box("bench_top", (-5.5, 0.92, PLAT_Z + 1.1), (-2.8, 1.78, PLAT_Z + 1.16), c, M["wood_dark"], bev=0.015)
    for k in range(4):
        x = -5.25 + k * 0.6
        box(f"bench_panel{k}", (x, 0.96, PLAT_Z + 0.2), (x + 0.45, 1.0, PLAT_Z + 0.95), c, M["wood"], bev=0.005)
    L.card("ledger", "station_ledger", c, (-4.1, 1.3, PLAT_Z + 1.165), 0.62, wall="top")
    box("inkstand", (-3.3, 1.25, PLAT_Z + 1.16), (-3.1, 1.45, PLAT_Z + 1.24), c, M["brass"], bev=0.01)
    box("bookstack", (-5.3, 1.1, PLAT_Z + 1.16), (-4.9, 1.6, PLAT_Z + 1.4), c, M["leather"], bev=0.02)
    kit.cylinder("oil_lamp", 0.06, 0.3, c, M["brass"], segments=10).location = (-4.8, 1.2, PLAT_Z + 1.16)
    kit.blob("oil_lamp_glass", 0.07, (1, 1, 1.5), c, M["glass_warm"]).location = (-4.8, 1.2, PLAT_Z + 1.5)
    S.light("oil_lamp_l", (-4.8, 1.0, PLAT_Z + 1.55), 60, (1.0, 0.7, 0.4), 0.05)
    dressing.prop("GreenChair_01", (-4.0, 2.3, PLAT_Z), 180, c, 0.95)
    # behind him: a tall wardrobe for the station books, the call-box board and the clock
    WZ = PLAT_Z + 2.0                         # a cupboard, not a doorway: two panelled doors with brass knobs on a plinth
    box("wardrobe", (-4.9, Y1 - 0.6, PLAT_Z), (-3.3, Y1 - 0.06, WZ), c, M["wood_dark"], bev=0.02)
    box("wardrobe_plinth", (-4.96, Y1 - 0.66, PLAT_Z), (-3.24, Y1 - 0.06, PLAT_Z + 0.14), c, M["panel"], bev=0.01)
    box("wardrobe_cornice", (-5.0, Y1 - 0.7, WZ), (-3.2, Y1 - 0.06, WZ + 0.1), c, M["wood"], bev=0.02)
    for k, (a, b) in enumerate(((-4.84, -4.12), (-4.08, -3.36))):
        for j, (z0, z1) in enumerate(((0.22, 0.95), (1.03, 1.9))):
            box(f"wardrobe_pan{k}{j}", (a + 0.08, Y1 - 0.625, PLAT_Z + z0), (b - 0.08, Y1 - 0.6, PLAT_Z + z1), c, M["wood"], bev=0.01)
        kit.blob(f"wardrobe_knob{k}", 0.035, (1, 1, 1), c, M["brass"]).location = (-4.15 if k == 0 else -4.05, Y1 - 0.64, PLAT_Z + 1.0)
    for k in range(5):                        # record books and boxes on top
        box(f"wardrobe_box{k}", (-4.8 + k * 0.28, Y1 - 0.5, WZ + 0.1), (-4.56 + k * 0.28, Y1 - 0.15, WZ + 0.32 + 0.05 * (k % 3)), c, M["leather"], bev=0.01)


def wall_things(c, M):
    YN = Y1 - 0.065
    L.card("callbox_face", "callbox_board", c, (-6.0, Y1 - 0.075, 2.3), 1.1)
    L.card("sign_station", "sign_station", c, (-2.4, Y1 - 0.08, 3.75), 1.8)
    L.card("roster", "duty_roster", c, (X0 + 0.08, -1.6, 2.0), 1.45, wall="w")
    L.card("wanted", "poster_wanted", c, (X0 + 0.07, -3.4, 2.1), 0.55, wall="w")
    box("noticeboard", (X0 + 0.02, 0.0, 1.5), (X0 + 0.06, 1.3, 2.5), c, M["board"], bev=0.01)
    for k, (img, y, z, w) in enumerate((("notice_wanted", 0.3, 2.0, 0.36), ("notice_reward", 0.75, 2.05, 0.33), ("notice_loiter", 1.1, 1.75, 0.3))):
        L.card(f"notice{k}", img, c, (X0 + 0.07, y, z), w, wall="w")
    L.card("rally", "poster_rally", c, (X1 - 0.08, 0.6, 2.4), 0.5, wall="w")
    face = kit.blob("clock", 0.28, (1, 0.12, 1), c, M["clockface"])
    face.location = (-2.4, Y1 - 0.1, 2.75)
    kit.blob("clock_rim", 0.33, (1, 0.08, 1), c, M["wood_dark"]).location = (-2.4, Y1 - 0.06, 2.70)
    S.clock_hands("clock", (-2.4, Y1 - 0.15, 3.03), 0.28, c, M, 11, 55)
    box("clock_case", (-2.55, Y1 - 0.14, 1.85), (-2.25, Y1 - 0.06, 2.5), c, M["wood_dark"], bev=0.02)     # pendulum case: glass front, brass bob
    box("clock_case_glass", (-2.5, Y1 - 0.15, 1.92), (-2.3, Y1 - 0.14, 2.4), c, M["clockface"], bev=0)
    box("clock_pend", (-2.41, Y1 - 0.16, 2.06), (-2.39, Y1 - 0.15, 2.4), c, M["iron"], bev=0)
    kit.blob("clock_bob", 0.055, (1, 0.3, 1), c, M["brass"]).location = (-2.4, Y1 - 0.165, 2.04)


def furniture(c, M):
    P = lambda pid, loc, rot=0, sc=1.0: dressing.prop(pid, loc, rot, c, sc)
    # the pot-bellied stove in the middle, its pipe climbing and bending to the back wall
    sx, sy = 1.6, 0.4
    box("stove_plate", (sx - 0.6, sy - 0.6, 0), (sx + 0.6, sy + 0.6, 0.02), c, M["rust"], bev=0)
    kit.cylinder("stove", 0.38, 0.8, c, M["iron"]).location = (sx, sy, 0.3)
    kit.cylinder("stove_foot", 0.3, 0.3, c, M["iron"]).location = (sx, sy, 0.0)
    kit.blob("stove_top", 0.42, (1, 1, 0.45), c, M["iron"]).location = (sx, sy, 1.1)
    kit.cylinder("stove_pipe", 0.1, 2.0, c, M["iron"]).location = (sx, sy, 1.2)
    p2 = kit.cylinder("stove_pipe2", 0.1, Y1 - sy + 0.3, c, M["iron"])
    p2.location, p2.rotation_euler = (sx, sy, 3.2), (math.radians(-90), 0, 0)
    kit.blob("stove_glow", 0.1, (1.2, 0.3, 0.6), c, kit.emission_mat("P_stove_glow", (1.0, 0.35, 0.08), 5.0)).location = (sx, sy - 0.36, 0.65)
    S.light("stove", (sx, sy - 0.6, 0.6), 90, (1.0, 0.45, 0.15), 0.2)
    kit.blob("spittoon", 0.16, (1, 1, 0.8), c, M["brass"]).location = (-0.6, -0.4, 0.13)
    # the rolltop desk and filing cabinet in front of the cells
    box("rolltop", (3.4, 0.75, 0), (5.2, 1.5, 0.78), c, M["wood"], bev=0.02)
    box("rolltop_hutch", (3.4, 1.15, 0.78), (5.2, 1.5, 1.35), c, M["wood_dark"], bev=0.02)
    box("rolltop_blotter", (3.7, 0.85, 0.78), (4.6, 1.15, 0.785), c, M["green_glass"], bev=0)
    for k in range(5):
        box(f"rolltop_book{k}", (4.6 + k * 0.1, 1.2, 1.35), (4.68 + k * 0.1, 1.45, 1.6), c, M["leather"], bev=0.005)
    box("filing", (2.5, 0.8, 0), (3.2, 1.5, 1.3), c, M["wood_dark"], bev=0.02)
    for k in range(4):
        box(f"drawer{k}", (2.55, 0.76, 0.1 + k * 0.3), (3.15, 0.8, 0.35 + k * 0.3), c, M["wood"], bev=0.01)
    P("GreenChair_01", (4.3, 0.1, 0), 0, 0.9)
    # the front desk where his effects are laid out, with a green lamp
    box("fdesk", (0.2, -3.4, 0), (2.4, -2.7, 0.78), c, M["wood"], bev=0.02)
    box("fdesk_top", (0.12, -3.48, 0.78), (2.48, -2.62, 0.83), c, M["wood_dark"], bev=0.01)
    box("fdesk_cab", (-0.6, -3.5, 0), (0.1, -2.7, 1.1), c, M["wood_dark"], bev=0.02)
    L.card("effects_notes", "schrank_notes", c, (1.3, -3.0, 0.835), 0.36, wall="top", rot=0.25)
    for k in range(4):
        box(f"fbook{k}", (0.3 + k * 0.08, -3.3, 0.83), (0.36 + k * 0.08, -3.0, 1.05), c, M["leather"], bev=0.005)
    kit.cylinder("flamp_post", 0.02, 0.35, c, M["brass"]).location = (2.1, -3.2, 0.83)
    kit.blob("flamp_shade", 0.15, (1.4, 0.8, 0.45), c, M["green_glass"]).location = (2.1, -3.2, 1.2)
    S.light("flamp", (2.1, -3.05, 1.05), 90, (1.0, 0.78, 0.5), 0.1)
    P("GreenChair_01", (1.3, -2.2, 0), 180, 0.9)
    box("wastebasket", (-0.5, -2.4, 0), (-0.15, -2.05, 0.35), c, M["wood_dark"], bev=0.04)
    # boxes of files and coat trees on the east side
    for k, (x, y, z, s) in enumerate(((5.9, -1.6, 0, 0.55), (5.9, -1.0, 0, 0.5), (5.95, -1.3, 0.5, 0.45), (5.5, 0.0, 0, 0.5))):
        box(f"filebox{k}", (x - s / 2, y - s / 2, z), (x + s / 2, y + s / 2, z + s * 0.8), c, M["paperpage"] if k == 2 else M["wood"], bev=0.02)
    S.coat_tree("coat_tree_a", 6.2, -3.6, c, M)
    S.coat_tree("coat_tree_b", -0.6, 1.4, c, M)
    kit.blob("helmet", 0.17, (1, 1, 1.25), c, M["iron"]).location = (6.2, -3.6, 1.9)
    P("painted_wooden_bench", (X0 + 0.5, -1.8, 0), 90)


def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("station_night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.015, 0.035, 0.045, 1)
    g.i(bg, "Strength").default_value = 0.6
    g.link(g.o(bg, "Background"), g.i(g.node("ShaderNodeOutputWorld"), "Surface"))
    c = kit.get_collection("Station")
    for k, (x, y, e) in enumerate(((-4.1, 1.8, 420), (0.3, 2.0, 360), (2.9, 1.9, 300), (5.5, 2.0, 300), (1.5, -2.6, 260))):
        S.pendant(f"pend{k}", (x, y, HWALL), c, M, e=e, cord=0.9 if k else 0.6)
    for k, x in enumerate((0.3, 2.9, 5.5)):   # moonlight through the barred cell windows
        a = bpy.data.lights.new(f"moon{k}", "AREA")
        a.energy, a.color, a.size = 160, (0.35, 0.6, 0.85), 1.0
        o = bpy.data.objects.new(f"moon{k}", a)
        o.location, o.rotation_euler = (x, Y1 + 0.8, 3.2), (math.radians(-60), 0, 0)
        scene.collection.objects.link(o)
    sp = bpy.data.lights.new("schrank_beam", "SPOT")
    sp.energy, sp.color, sp.spot_size, sp.spot_blend, sp.shadow_soft_size = 2600, (0.45, 0.7, 0.95), math.radians(16), 0.25, 0.05
    o = bpy.data.objects.new("schrank_beam", sp)
    o.location, o.rotation_euler = (2.9, Y1 - 0.15, 3.0), (math.radians(-40), 0, 0)
    scene.collection.objects.link(o)
    for k, x in enumerate((0.2, 2.95, 5.5)):   # a little light inside each cell so the bars read against it
        L = bpy.data.lights.new(f"cellfill{k}", "POINT")
        L.energy, L.color, L.shadow_soft_size = 140 if k != 1 else 60, (0.5, 0.65, 0.8), 0.6
        o = bpy.data.objects.new(f"cellfill{k}", L)
        o.location = (x, Y1 - 0.7, 2.4)
        scene.collection.objects.link(o)
    bl = bpy.data.lights.new("booking_lamp", "SPOT")
    bl.energy, bl.color, bl.spot_size, bl.spot_blend, bl.shadow_soft_size = 900, (1.0, 0.72, 0.4), math.radians(70), 0.5, 0.15
    o = bpy.data.objects.new("booking_lamp", bl)
    o.location, o.rotation_euler = (-4.1, 1.4, 3.0), (0, 0, 0)
    scene.collection.objects.link(o)
    a = bpy.data.lights.new("night_door", "AREA")
    a.energy, a.color, a.size = 300, (0.35, 0.6, 0.85), 2.0
    o = bpy.data.objects.new("night_door", a)
    o.location, o.rotation_euler = ((DOOR[0] + DOOR[1]) / 2, Y0 - 2.0, 1.8), (math.radians(70), 0, 0)
    scene.collection.objects.link(o)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (X0 - 1, Y0 - 1, 0), (X1 + 2, Y1 + 1, 4.5), fx, kit.volume_mat("P_haze", (0.85, 0.8, 0.7), 0.024, 0.5))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


def build():
    kit.reset_scene()
    M = mats()
    M["concrete"] = S.wet_stone("P2_concrete")
    c = kit.get_collection("Station")
    room(c, M)
    cells(c, M)
    bench_desk(c, M)
    arch = set(bpy.data.objects) - {o for o in bpy.data.objects if o.name.startswith(("schrank_", "cot", "lock", "bench", "ledger", "inkstand", "bookstack", "oil_lamp", "wardrobe", "GreenChair", "wooden_bucket")) or o.type == "LIGHT" or o.parent}
    wall_things(c, M)
    furniture(c, M)
    lighting(M)
    S.grow_room(GROW, arch, rigid=("stove_pipe",))
    S.exit_door("street_door", ((DOOR[0] + DOOR[1]) / 2 * GROW, Y0 * GROW), c, M, wall="s", w=1.45, h=2.5, double=True)
    import room_finish
    room_finish.finish("police_station", c, M, GROW)
    cam = S.big_cam(L.CAM, 21.0, rot_z=30, target=(0.0, 0.0, 1.0))
    kit.setup_render(64)
    street.grade()
    bpy.context.scene.view_settings.exposure = 0.95
    return cam


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", default="beauty,depth,walkmask")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=int, default=100)
    a = ap.parse_args(argv)
    t0 = time.time()
    cam = build()
    L.nav_floor(cam, "police_station", S.grow_points(POINTS, GROW))
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    scene.render.resolution_percentage = a.scale
    out = os.path.join(ROOT, "renders", "police_station")
    os.makedirs(out, exist_ok=True)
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
        L.export_game(out, cam, "police_station", S.grow_points(POINTS, GROW))
    print(f"[done] {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
