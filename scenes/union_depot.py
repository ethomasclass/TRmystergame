"""Union Depot, Milwaukee, late on Oct 14, 1912: George Baer's private railroad car on a siding.

The room is half train shed, half car: a brick platform with iron columns, a bench and a baggage cart
in front, and along the back a private car cut open like a doll's house so the camera sees inside:
mahogany panels, a plush settee, a writing desk, brass lamps and a row of night windows. Baer waits
inside. Baer's being in Milwaukee that night is the game's fiction (flagged on the end card).

  blender -b -P BullMooseCase/scenes/union_depot.py
Writes renders/union_depot/ and prototype/assets/union_depot/.
"""
import argparse
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gilpatrick_lobby as L  # noqa: E402
import set_kit as S  # noqa: E402
from gilpatrick_lobby import kit, pa, dressing, street, G, ROOT, X0, X1, Y0, Y1, HWALL  # noqa: E402

GROW = 1.24             # same grander scale as the Pfister and the packing house
POINTS = {
    "lobby_start": (0.6, 4.3, 0.6),
    "lobby_exit": (0.6, 4.93, 0.6),
    "town": (1.68, -3.7, 0.0), "egg": (-3.86, -4.68, 0.78),
    "clerk": (-0.79, -1.85, 0.6),          # George Baer, in his car
    "clue_letter": (2.2, -1.3, 1.38),     # the 1902 letter on his writing desk
    "letter_stand": (2.2, -2.5, 0.6),
    "clue_ledger": (-3.3, -1.45, 1.36),   # settlement ledger on the car table
    "ledger_stand": (-3.3, -2.5, 0.6),
    "clue_order": (-1.0, 3.0, 1.16),      # coal handbill on the baggage cart
    "order_stand": (-1.0, 2.2, 0.6),
    "clue_coal": (3.22, -1.12, 1.5),      # porter's log on the car cabinet
    "coal_stand": (3.0, -2.5, 0.6),
    "kitchen_door": (0.0, 0.0, 0.0),
    "stairs": (-6.0, 1.0, 0.0),
}


FLOOR = 0.6                    # car floor and platform top
CAR_Y0, CAR_Y1 = -3.1, -0.9    # Baer's private car on the near track, cut open on the south side
CAR_X0, CAR_X1 = -5.0, 3.6
PLAT_Y = 1.8                   # back platform edge


def mats():
    M = L.mats()
    M.update({
        "brick": S.brick("U2_brick", soot=0.7, tint=(0.6, 0.38, 0.3)),
        "plaster": S.plaster("U2_plaster", (0.3, 0.29, 0.25), (0.48, 0.46, 0.4), (0.6, 0.58, 0.5), brick_tint=(0.6, 0.38, 0.3), patch=0.55),
        "flags": S.wet_stone("U2_flags"),
        "ballast": pa.painted("U2_ballast", (0.04, 0.04, 0.04), (0.09, 0.09, 0.085), (0.16, 0.15, 0.14), scale=9.0, grime=0.4),
        "sleeper": S.planks("U2_sleeper", dark=(0.04, 0.03, 0.02), mid=(0.09, 0.07, 0.05), light=(0.16, 0.12, 0.08), wear=0.8),
        "rail": S.rust("U2_rail", fac=0.5),
        "carbody": S.planks("U2_carbody", dark=(0.08, 0.02, 0.015), mid=(0.2, 0.06, 0.04), light=(0.32, 0.12, 0.07), wear=0.3, fac=0.5),
        "carpet": S.rug("U2_carpet", field=(0.22, 0.03, 0.03), border=(0.1, 0.05, 0.02)),
        "plush": pa.painted("U2_plush", (0.18, 0.025, 0.025), (0.38, 0.06, 0.05), (0.55, 0.14, 0.09), scale=3.0, grime=0.4),
        "stained": S.glass("U2_stained", (0.9, 0.55, 0.25), 0.7, 1.5),
        "brass": kit.flat_mat("U_brass", (0.6, 0.45, 0.18), rough=0.35),
        "steel": S.rust("U2_steel", fac=0.2),
        "floorwood": S.planks("U2_office"),
        "steam": kit.volume_mat("U2_steam", (0.85, 0.87, 0.9), 0.5, 0.2),
        "skylight": S.glass("U2_sky", (0.3, 0.45, 0.55), 0.35, 0.15),
        "glass_warm": kit.emission_mat("U2_glass_warm", (1.0, 0.82, 0.5), 4.0),
    })
    return M


def box(name, lo, hi, c, m, walk=False, bev=0.01):
    return L.box(name, lo, hi, c, m, walk=walk, bev=bev)


def light(name, loc, e, col, size=0.15):
    return S.light(name, loc, e, col, size)


def lamp_post(name, x, y, z, c, M):
    kit.cylinder(f"{name}_post", 0.06, 2.6, c, M["iron"], segments=10).location = (x, y, z)
    box(f"{name}_arm", (x - 0.45, y - 0.03, z + 2.45), (x + 0.45, y + 0.03, z + 2.5), c, M["iron"], bev=0)
    for s in (-1, 1):
        kit.blob(f"{name}_globe{s}", 0.13, (1, 1, 1.2), c, M["glass_warm"]).location = (x + s * 0.42, y, z + 2.32)
    light(f"{name}_l", (x, y, z + 2.2), 320, (1.0, 0.78, 0.45), 0.3)


def shed(c, M):
    box("ballast", (X0 - 0.3, Y0 - 0.3, -0.25), (X1 + 0.3, PLAT_Y, 0.0), c, M["ballast"], walk=True, bev=0)
    for t, yc in enumerate((-2.0, 0.6)):          # two tracks
        for j in range(int((X1 - X0) / 0.55) + 1):
            x = X0 + j * 0.55
            box(f"sl{t}_{j}", (x, yc - 0.85, 0.0), (x + 0.22, yc + 0.85, 0.07), c, M["sleeper"], walk=True, bev=0.005)
        for r in (-0.6, 0.6):
            box(f"rail{t}{r}", (X0 - 0.3, yc + r - 0.04, 0.07), (X1 + 0.3, yc + r + 0.04, 0.17), c, M["rail"], walk=True, bev=0)
    # the near platform strip at the front, with a bench and a lamp
    box("front_plat", (X0 - 0.3, Y0 - 0.3, -0.4), (X1 + 0.3, -4.0, 0.3), c, M["flags"], walk=True, bev=0.02)
    box("front_bench", (-4.6, -4.75, 0.3), (-3.2, -4.4, 0.75), c, M["wood"], bev=0.02)
    lamp_post("lp_front", -2.2, -4.5, 0.3, c, M)
    # the back platform, stone-edged, raised
    box("plat", (X0 - 0.3, PLAT_Y, -0.2), (X1 + 0.3, Y1, FLOOR), c, M["flags"], walk=True, bev=0.02)
    box("plat_edge", (X0 - 0.3, PLAT_Y - 0.08, 0), (X1 + 0.3, PLAT_Y + 0.25, FLOOR + 0.02), c, M["marble"], walk=True, bev=0.01)
    box("front_step", (4.6, -4.0, 0), (6.6, -3.66, 0.15), c, M["flags"], walk=True, bev=0.01)
    for k, x in enumerate((4.6,)):      # broad steps down to the tracks (the locomotive stands where a west flight would go)
        for j in range(4):
            box(f"plat_step{k}{j}", (x - 0.8, PLAT_Y - 0.3 * (j + 1), 0), (x + 0.8, PLAT_Y - 0.3 * j, FLOOR - j * 0.15), c, M["flags"], walk=True, bev=0.01)
    # brick arcade back wall: arched openings, cracked plaster panels between
    box("wall_n", (X0 - 0.3, Y1, 0), (X1 + 0.3, Y1 + 0.4, HWALL + 0.6), c, M["brick"], bev=0)
    for k, x in enumerate((-5.4, -2.4, 0.6)):
        box(f"arcade{k}", (x - 0.9, Y1 - 0.02, FLOOR), (x + 0.9, Y1 + 0.01, FLOOR + 2.6), c, M["plaster"], bev=0)
        station_door(k, x, c, M, open_=(k == 2))
        box(f"pier{k}", (x + 0.9, Y1 - 0.3, FLOOR), (x + 1.2, Y1, FLOOR + 3.0), c, M["brick"], bev=0.01)
    box("wall_w", (X0 - 0.4, -4.0, 0), (X0 - 0.1, Y1, 2.6), c, M["brick"], bev=0)
    # iron arched trusses and a partly glazed roof, cut away over the near half
    for k, x in enumerate((-4.5, -0.5, 3.5)):
        for j in range(12):
            a0, a1 = math.pi * j / 12, math.pi * (j + 1) / 12
            p0 = (Y1 - 3.0 - 3.6 * math.cos(a0), HWALL - 0.6 + 1.6 * math.sin(a0))
            p1 = (Y1 - 3.0 - 3.6 * math.cos(a1), HWALL - 0.6 + 1.6 * math.sin(a1))
            if p0[0] < -0.6:
                continue
            ln = math.dist(p0, p1)
            b = kit.box(f"truss{k}_{j}", (0.1, ln, 0.14), c, M["iron"])
            b.location = (x, (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            b.rotation_euler = (math.atan2(p1[1] - p0[1], p1[0] - p0[0]), 0, 0)
        box(f"col{k}", (x - 0.1, Y1 - 0.5, FLOOR), (x + 0.1, Y1 - 0.3, HWALL - 0.6), c, M["iron"], bev=0)
    for k, x in enumerate((-2.5, 1.5)):
        box(f"pipe_n{k}", (X0, Y1 - 0.45 - k * 0.2, 3.6 + k * 0.25), (X1, Y1 - 0.3 - k * 0.2, 3.75 + k * 0.25), c, M["rail"], bev=0.02)


def station_door(k, x, c, M, open_=False):
    """double doors with a glazed fanlight, in a wood frame; the right-hand pair stands open to the street hall"""
    y, z, hw, h = Y1 - 0.03, FLOOR, 0.58, 2.4     # 2.1 m to the eye: the game draws people 18% larger
    a = kit.cylinder(f"door_arch{k}", hw, 0.02, c, M["glass_warm"] if open_ else M["night_glass"], segments=24)
    a.rotation_euler, a.location = (math.radians(90), 0, 0), (x, y, z + h + 0.1)
    for j in range(3):                                   # fanlight bars
        b = kit.box(f"door_fan{k}{j}", (0.03, 0.03, hw), c, M["wood_dark"])
        t = math.radians(-50 + 50 * j)
        b.location, b.rotation_euler = (x + math.sin(t) * hw / 2, y - 0.03, z + h + 0.1 + math.cos(t) * hw / 2), (0, t, 0)
    box(f"door_trans{k}", (x - hw - 0.1, y - 0.1, z + h), (x + hw + 0.1, y, z + h + 0.1), c, M["wood_dark"], bev=0.01)
    for s in (-1, 1):
        box(f"door_jamb{k}{s}", (x + s * hw - (0.1 if s < 0 else 0), y - 0.1, z), (x + s * hw + (0.1 if s > 0 else 0), y, z + h), c, M["wood_dark"], bev=0.01)
    box(f"door_sill{k}", (x - hw, y - 0.3, z), (x + hw, y, z + 0.015), c, M["brass"], walk=True, bev=0)
    if open_:
        box("door_hall", (x - hw, y - 0.005, z), (x + hw, y, z + h), c, kit.emission_mat("UD_hall", (0.55, 0.3, 0.12), 1.3), bev=0)
        box("door_mat", (x - 0.5, y - 1.1, z), (x + 0.5, y - 0.35, z + 0.014), c, M["carpet"], walk=True, bev=0)
        for s in (-1, 1):                                # both leaves folded back against the wall of the hall, seen edge on
            box(f"door_leaf{k}{s}", (x + s * (hw - 0.025) - 0.025, y - 0.5, z + 0.02), (x + s * (hw - 0.025) + 0.025, y - 0.02, z + h - 0.02), c, M["wood"], bev=0.005)
        light("door_hall_l", (x, y - 0.5, z + 1.7), 130, (1.0, 0.72, 0.4), 0.2)
        box("street_sign", (x - 0.55, y - 0.13, z + h + 0.72), (x + 0.55, y - 0.08, z + h + 0.98), c, M["iron"], bev=0.01)
        from mathutils import Matrix
        kit.text_label("street_sign_t", "TO STREET", 0.17, Matrix.Translation((x, y - 0.14, z + h + 0.785)) @ Matrix.Rotation(math.radians(90), 4, "X"), M["glass_warm"], c)
        return
    for s in (-1, 1):
        x0, x1 = sorted((x, x + s * hw))
        box(f"door_leaf{k}{s}", (x0 + 0.005, y - 0.05, z + 0.02), (x1 - 0.005, y, z + h), c, M["wood"], bev=0.005)
        box(f"door_pane{k}{s}", (x0 + 0.1, y - 0.06, z + 1.0), (x1 - 0.1, y - 0.05, z + h - 0.15), c, M["night_glass"], bev=0)
        box(f"door_pan{k}{s}", (x0 + 0.1, y - 0.065, z + 0.18), (x1 - 0.1, y - 0.05, z + 0.85), c, M["wood_dark"], bev=0.01)
        kit.blob(f"door_knob{k}{s}", 0.03, (1, 1, 1), c, M["brass"]).location = (x + s * 0.06, y - 0.08, z + 0.95)


def car(c, M):
    """Baer's private car, cut open lengthwise: red-panelled, stained glass, a sitting room and a study"""
    z = FLOOR
    box("car_floor", (CAR_X0, CAR_Y0, 0.3), (CAR_X1, CAR_Y1, z), c, M["carbody"], walk=True, bev=0.01)
    box("car_carpet", (CAR_X0 + 0.2, CAR_Y0 + 0.1, z), (CAR_X1 - 0.2, CAR_Y1 - 0.1, z + 0.01), c, M["carpet"], walk=True, bev=0)
    for k, x in enumerate((CAR_X0 + 1.2, CAR_X1 - 1.2)):           # bogies
        box(f"bogie{k}", (x - 0.9, CAR_Y0 + 0.2, 0.15), (x + 0.9, CAR_Y1 - 0.2, 0.3), c, M["steel"], bev=0.02)
        for dx in (-0.55, 0.55):
            for y in (CAR_Y0 + 0.3, CAR_Y1 - 0.3):
                w = kit.cylinder(f"wheel{k}{dx}{y}", 0.22, 0.08, c, M["steel"], segments=16)
                w.rotation_euler, w.location = (math.radians(90), 0, 0), (x + dx, y, 0.22)
    # back wall (north) with stained-glass windows, two ends, a low cut sill on the near side
    box("car_wall_n", (CAR_X0, CAR_Y1, z), (CAR_X1, CAR_Y1 + 0.1, z + 2.3), c, M["carbody"], bev=0.01)
    for k in range(6):
        x = CAR_X0 + 0.9 + k * 1.4
        box(f"car_win{k}", (x - 0.35, CAR_Y1 - 0.01, z + 1.0), (x + 0.35, CAR_Y1 + 0.0, z + 1.9), c, M["stained"], bev=0)
        box(f"car_drape{k}", (x - 0.5, CAR_Y1 - 0.06, z + 0.9), (x - 0.35, CAR_Y1, z + 2.1), c, M["plush"], bev=0.02)
    box("car_end_w", (CAR_X0, CAR_Y0, z), (CAR_X0 + 0.1, CAR_Y1 + 0.1, z + 2.3), c, M["carbody"], bev=0.01)
    # the east end has a real doorway onto the observation deck, its door hooked open against the outside
    for k, (a, b) in enumerate(((CAR_Y0, -2.62), (-1.52, CAR_Y1 + 0.1))):
        box(f"car_end_e{k}", (CAR_X1 - 0.1, a, z), (CAR_X1, b, z + 2.3), c, M["carbody"], bev=0.01)
    box("car_end_head", (CAR_X1 - 0.1, -2.62, z + 2.08), (CAR_X1, -1.52, z + 2.3), c, M["carbody"], bev=0.01)
    box("car_door_e", (CAR_X1 + 0.01, -1.5, z + 0.02), (CAR_X1 + 0.06, -0.96, z + 2.04), c, M["wood_dark"], bev=0.01)
    box("car_roof", (CAR_X0 - 0.1, CAR_Y1 - 0.3, z + 2.3), (CAR_X1 + 0.1, CAR_Y1 + 0.2, z + 2.5), c, M["iron"], bev=0.04)
    box("car_skirt", (CAR_X0, CAR_Y0 - 0.02, 0.3), (CAR_X1, CAR_Y0 + 0.06, z - 0.02), c, M["carbody"], bev=0.005)
    # observation platform with a brass rail and steps at the east end
    box("obs_deck", (CAR_X1, CAR_Y0 + 0.1, 0.35), (CAR_X1 + 0.9, CAR_Y1 - 0.1, z), c, M["wood"], walk=True, bev=0.01)
    xr = CAR_X1 + 0.85
    S.slope_rail("obs_rail", (xr, CAR_Y0 + 0.15, z), (xr, -2.62, z), c, M, h=0.9, rail="brass", post="brass", r=0.02)
    S.slope_rail("obs_rail2", (xr, -1.52, z), (xr, CAR_Y1 - 0.15, z), c, M, h=0.9, rail="brass", post="brass", r=0.02)
    S.slope_rail("obs_rail3", (CAR_X1, CAR_Y0 + 0.15, z), (xr, CAR_Y0 + 0.15, z), c, M, h=0.9, rail="brass", post="brass", r=0.02, newels=(False, False))
    S.slope_rail("obs_rail4", (CAR_X1, CAR_Y1 - 0.15, z), (xr, CAR_Y1 - 0.15, z), c, M, h=0.9, rail="brass", post="brass", r=0.02, newels=(False, False))
    for j in range(2):
        box(f"obs_step{j}", (CAR_X1 + 0.9 + j * 0.3, -2.6, 0), (CAR_X1 + 1.2 + j * 0.3, -1.54, z - 0.2 * (j + 1)), c, M["iron"], walk=True, bev=0.01)
    # sitting room (west): sofa, armchair, table with the settlement ledger
    box("sofa_seat", (-4.8, -1.5, z), (-3.8, -1.0, z + 0.45), c, M["plush"], bev=0.05)
    box("sofa_back", (-4.8, -1.05, z + 0.45), (-3.8, -0.95, z + 1.0), c, M["plush"], bev=0.04)
    box("car_table", (-3.7, -1.75, z + 0.7), (-2.9, -1.2, z + 0.75), c, M["mahogany"] if "mahogany" in M else M["panel"], bev=0.02)
    box("car_table_leg", (-3.35, -1.5, z), (-3.25, -1.4, z + 0.7), c, M["panel"], bev=0)
    L.card("settle_ledger", "ud_settlement_ledger", c, (-3.3, -1.45, z + 0.755), 0.5, wall="top", rot=0.1, emit=0.12)
    # a club chair turned to the table (west): seat, back on its east side, two arms
    box("armchair", (-2.6, -1.62, z + 0.1), (-1.98, -1.0, z + 0.44), c, M["plush"], bev=0.05)
    box("armchair_back", (-2.1, -1.62, z + 0.4), (-1.94, -1.0, z + 1.0), c, M["plush"], bev=0.05)
    for j, yy in enumerate((-1.68, -1.08)):
        box(f"armchair_arm{j}", (-2.58, yy, z + 0.1), (-1.96, yy + 0.14, z + 0.64), c, M["plush"], bev=0.04)
    box("drinks", (-1.6, -1.3, z), (-0.8, -0.95, z + 1.05), c, M["panel"], bev=0.02)
    for j in range(4):
        kit.cylinder(f"decanter{j}", 0.04, 0.2, c, M["glass_warm"], segments=8).location = (-1.5 + j * 0.2, -1.12, z + 1.05)
    # study (east): bookcase, writing desk with the letter, the porter's log on the cabinet
    box("bookcase", (0.0, -1.25, z), (1.0, -0.95, z + 1.9), c, M["wood_dark"], bev=0.02)
    for j in range(4):
        box(f"books{j}", (0.05, -1.2, z + 0.2 + j * 0.45), (0.95, -1.0, z + 0.5 + j * 0.45), c, M["leather"], bev=0)
    box("desk", (1.6, -1.6, z), (2.8, -1.0, z + 0.78), c, M["panel"], bev=0.02)
    L.card("letter", "ud_divine_right_letter", c, (2.2, -1.3, z + 0.785), 0.24, wall="top", rot=0.2, emit=0.12)
    kit.cylinder("desk_lamp", 0.03, 0.35, c, M["brass"]).location = (2.6, -1.15, z + 0.78)
    kit.blob("desk_shade", 0.12, (1, 1, 0.7), c, M["glass_warm"]).location = (2.6, -1.15, z + 1.15)
    light("desk_l", (2.4, -1.5, z + 1.2), 90, (1.0, 0.75, 0.45), 0.1)
    box("cabinet", (3.0, -1.3, z), (3.45, -0.95, z + 0.9), c, M["wood_dark"], bev=0.02)
    L.card("porters_log", "ud_porters_log", c, (3.22, -1.12, z + 0.905), 0.38, wall="top", rot=-0.15, emit=0.12)
    for k, x in enumerate((-3.8, -1.2, 1.4)):
        S.sconce(f"car_sconce{k}", (x, CAR_Y1 - 0.06, z + 1.6), c, M, e=45, wall="n")
    # the car's dress: gilt lining, a clerestory roof with little lit lights, the name board
    box("car_lining", (CAR_X0, CAR_Y1 + 0.1, z + 2.05), (CAR_X1, CAR_Y1 + 0.13, z + 2.12), c, M["brass"], bev=0)
    box("car_lining2", (CAR_X0, CAR_Y1 + 0.1, z + 0.75), (CAR_X1, CAR_Y1 + 0.13, z + 0.8), c, M["brass"], bev=0)
    box("clerestory", (CAR_X0 + 0.4, CAR_Y1 - 0.15, z + 2.5), (CAR_X1 - 0.4, CAR_Y1 + 0.15, z + 2.78), c, M["carbody"], bev=0.02)
    box("clere_roof", (CAR_X0 + 0.3, CAR_Y1 - 0.22, z + 2.78), (CAR_X1 - 0.3, CAR_Y1 + 0.22, z + 2.86), c, M["iron"], bev=0.03)
    for k in range(10):
        x = CAR_X0 + 0.8 + k * 0.78
        box(f"clere_win{k}", (x - 0.2, CAR_Y1 - 0.16, z + 2.56), (x + 0.2, CAR_Y1 - 0.15, z + 2.72), c, M["glass_warm"], bev=0)
    # the locomotive on the far track, nose east, steam up: smokebox, boiler, stack, dome, headlamp, pilot, drivers, cab
    LY, LZ = 0.6, 2.55   # full-size: boiler centre ~2.5 m, so it shows over the car roof
    boiler = kit.cylinder("loco_boiler", 0.85, 4.4, c, M["iron"], segments=28)
    boiler.rotation_euler, boiler.location = (0, math.radians(90), 0), (-6.9, LY, LZ)
    sb = kit.cylinder("loco_smokebox", 0.92, 0.9, c, M["steel"], segments=28)
    sb.rotation_euler, sb.location = (0, math.radians(90), 0), (-2.5, LY, LZ)
    door = kit.cylinder("loco_door", 0.66, 0.08, c, M["steel"], segments=28)
    door.rotation_euler, door.location = (0, math.radians(90), 0), (-1.6, LY, LZ)
    for k, x in enumerate((-1.95, -2.25)):
        kit.cylinder(f"loco_band{k}", 0.94, 0.05, c, M["brass"], segments=28).rotation_euler = (0, math.radians(90), 0)
        bpy.data.objects[f"loco_band{k}"].location = (x, LY, LZ)
    kit.cylinder("loco_stack", 0.24, 1.0, c, M["iron"], segments=16, radius_top=0.36).location = (-2.1, LY, LZ + 0.75)
    kit.cylinder("loco_dome", 0.3, 0.4, c, M["brass"], segments=16, radius_top=0.22).location = (-3.6, LY, LZ + 0.7)
    kit.cylinder("loco_bell", 0.14, 0.22, c, M["brass"], segments=12, radius_top=0.06).location = (-3.0, LY, LZ + 0.75)
    box("loco_lamp", (-1.75, LY - 0.22, LZ + 0.85), (-1.4, LY + 0.22, LZ + 1.25), c, M["iron"], bev=0.03)
    hl = kit.cylinder("loco_lamp_lens", 0.15, 0.04, c, kit.emission_mat("UD_headlamp", (1.0, 0.85, 0.55), 18.0), segments=16)
    hl.rotation_euler, hl.location = (0, math.radians(90), 0), (-1.39, LY, LZ + 1.05)
    sp = bpy.data.lights.new("loco_beam", "SPOT")
    sp.energy, sp.color, sp.spot_size, sp.spot_blend = 1800, (1.0, 0.85, 0.6), math.radians(28), 0.5
    o = bpy.data.objects.new("loco_beam", sp)
    o.location, o.rotation_euler = (-1.3, LY, LZ + 1.05), (math.radians(90), 0, math.radians(-90))
    bpy.context.scene.collection.objects.link(o)
    box("loco_beam_bar", (-1.65, LY - 0.9, 0.55), (-1.45, LY + 0.9, 0.85), c, M["iron"], bev=0.02)
    for k in range(7):   # the pilot (cowcatcher): slanted bars
        yy = LY - 0.8 + k * 0.27
        bar = kit.box(f"pilot{k}", (0.6, 0.05, 0.05), c, M["iron"])
        bar.location, bar.rotation_euler = (-1.2, yy, 0.42), (0, math.radians(-35), 0)
    box("loco_frame", (-7.2, LY - 0.6, 0.45), (-1.6, LY + 0.6, 1.7), c, M["iron"], bev=0.02)
    for k, x in enumerate((-3.4, -4.6, -5.8)):   # driving wheels, red, with a side rod
        for sy in (-1, 1):
            w = kit.cylinder(f"driver{k}{sy}", 0.82, 0.1, c, M["plush"], segments=24)
            w.rotation_euler, w.location = (math.radians(90), 0, 0), (x, LY + sy * 0.66, 0.85)
            hub = kit.cylinder(f"driverhub{k}{sy}", 0.14, 0.12, c, M["steel"], segments=12)
            hub.rotation_euler, hub.location = (math.radians(90), 0, 0), (x, LY + sy * 0.72, 0.85)
    box("side_rod", (-6.0, LY - 0.8, 0.76), (-3.2, LY - 0.74, 0.86), c, M["steel"], bev=0.01)
    box("cyl_block", (-2.6, LY - 1.05, 0.8), (-1.8, LY - 0.75, 1.5), c, M["iron"], bev=0.04)
    light("loco_key", (-1.0, LY - 2.0, 4.2), 350, (1.0, 0.78, 0.5), 1.5)
    S.light("loco_rim", (-3.5, LY + 2.0, 4.0), 300, (0.35, 0.6, 0.85), 2.0)
    fx = kit.get_collection("FX")
    for k, (x, y, z0, r, hgt) in enumerate(((-2.1, LY, LZ + 1.6, 0.3, 2.6), (-2.2, LY - 1.0, 0.3, 0.4, 1.4), (-4.4, LY - 1.0, 0.2, 0.5, 1.2))):
        st = kit.cylinder(f"loco_steam{k}", r, hgt, fx, M["steam"], segments=12, radius_top=r * 3.0)
        st.location = (x, y, z0)
        st["is_fog"] = True
    fx = kit.get_collection("FX")
    for k, (x, y, r) in enumerate(((-4.6, 0.5, 1.2), (-6.0, -2.4, 0.9), (-2.4, 1.2, 0.8))):
        st = kit.cylinder(f"steam{k}", r, 2.4, fx, M["steam"], segments=12, radius_top=r * 1.6)
        st.location = (x, y, 0.4)
        st["is_fog"] = True


def platform_dressing(c, M):
    z = FLOOR
    P = lambda pid, loc, rot=0, sc=1.0: dressing.prop(pid, loc, rot, c, sc)
    # baggage cart with the handbill
    box("cart_bed", (-1.8, 2.6, z + 0.45), (-0.2, 3.4, z + 0.55), c, M["wood"], bev=0.02)
    for x in (-1.6, -0.4):
        for y in (2.6, 3.4):
            w = kit.cylinder(f"cart_w{x}{y}", 0.22, 0.06, c, M["iron"], segments=14)
            w.rotation_euler, w.location = (math.radians(90), 0, 0), (x, y, z + 0.22)
    box("cart_handle", (-2.3, 2.95, z + 0.5), (-1.8, 3.05, z + 0.56), c, M["iron"], bev=0)
    L.card("handbill", "ud_coal_handbill", c, (-1.0, 3.0, z + 0.56), 0.36, wall="top", rot=0.3, emit=0.1)
    P("wooden_crate_01", (-0.8, 3.3, z + 0.55), 10, 0.7)
    for k, x in enumerate((-5.4, 2.7)):
        lamp_post(f"lp{k}", x, 2.3, z, c, M)
    box("bench_p", (-4.4, 4.3, z), (-3.0, 4.65, z + 0.45), c, M["wood"], bev=0.02)
    box("scale", (-1.3, 4.35, z), (-0.8, 4.85, z + 0.25), c, M["iron"], bev=0.02)
    kit.cylinder("scale_post", 0.04, 1.0, c, M["iron"]).location = (-1.05, 4.8, z + 0.25)
    kit.cylinder("scale_dial", 0.2, 0.04, c, M["brass"], segments=20).location = (-1.05, 4.8, z + 1.25)
    P("wooden_crate_02", (-6.3, 4.2, z), 0)
    P("wooden_crate_01", (-6.2, 3.4, z), 25)
    P("wooden_barrels_01", (2.6, 4.3, z), 0, 0.8)
    for k, (x, y) in enumerate(((-2.8, 4.4), (-2.5, 4.6), (2.0, 3.0))):
        kit.blob(f"sack{k}", 0.25, (1, 0.8, 1.1), c, M["rope"] if "rope" in M else M["wood"]).location = (x, y, z + 0.22)


def office(c, M):
    """the station master's office in the NE corner, cut open: plank floor, stove, desk, files"""
    z = FLOOR
    x0, y0 = 3.6, 2.6
    box("off_floor", (x0, y0, z), (X1, Y1, z + 0.03), c, M["floorwood"], walk=True, bev=0)
    box("off_wall_w", (x0 - 0.15, y0 + 1.0, z), (x0, Y1, z + 2.6), c, M["brick"], bev=0.01)
    box("off_wall_s", (x0, y0 - 0.15, z), (x0 + 0.8, y0, z + 1.2), c, M["brick"], bev=0.01)
    box("off_wall_s2", (x0 + 2.2, y0 - 0.15, z), (X1, y0, z + 0.9), c, M["brick"], bev=0.01)
    box("off_roof", (x0 - 0.3, Y1 - 1.15, z + 2.6), (X1 + 0.3, Y1, z + 2.75), c, M["iron"], bev=0.02)
    for k, x in enumerate((4.7, 6.1)):
        box(f"off_win{k}", (x - 0.4, Y1 - 0.02, z + 1.0), (x + 0.4, Y1 - 0.01, z + 2.1), c, M["night_glass"], bev=0)
    kit.cylinder("stove", 0.3, 0.8, c, M["iron"], segments=16).location = (4.4, 4.3, z)
    kit.cylinder("stove_pipe", 0.07, 2.0, c, M["iron"], segments=8).location = (4.4, 4.3, z + 0.8)
    light("stove_glow", (4.4, 3.8, z + 0.4), 60, (1.0, 0.45, 0.15), 0.1)
    box("sm_desk", (5.3, 3.9, z), (6.6, 4.6, z + 0.78), c, M["wood_dark"], bev=0.02)
    box("files", (6.5, 2.9, z), (6.95, 3.6, z + 1.5), c, M["steel"], bev=0.01)
    S.pendant("off_pend", (5.6, 4.2, z + 2.2), c, M, e=160, cord=0.4)


def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("depot_night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.015, 0.03, 0.045, 1)
    g.i(bg, "Strength").default_value = 0.7
    g.link(g.o(bg, "Background"), g.i(g.node("ShaderNodeOutputWorld"), "Surface"))
    light("car_fill", (-0.8, -2.2, 2.4), 260, (1.0, 0.72, 0.45), 2.5)
    S.light("teal_front", (0.0, Y0 - 3.0, 2.2), 450, (0.35, 0.6, 0.85), 5.0)
    light("plat_fill", (-1.5, 3.4, 3.2), 500, (1.0, 0.78, 0.5), 4.0)
    light("plat_fill2", (3.0, 3.4, 3.2), 250, (1.0, 0.78, 0.5), 2.0)
    S.light("teal_roof", (0.0, 3.0, HWALL + 2.0), 500, (0.35, 0.6, 0.85), 6.0)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (X0 - 1, Y0 - 1, 0), (X1 + 2, Y1 + 1, 5.5), fx, kit.volume_mat("U2_haze", (0.8, 0.85, 0.9), 0.02, 0.5))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


def grow(arch):
    S.grow_room(GROW, arch)


def build():
    kit.reset_scene()
    M = mats()
    c = kit.get_collection("Depot")
    shed(c, M)
    arch = set(bpy.data.objects)
    car(c, M)
    platform_dressing(c, M)
    office(c, M)
    lighting(M)
    S.add_arch(arch, "car_", "obs_", "bogie", "wheel", "off_", skip=("car_table", "car_sconce", "off_pend"))
    S.grow_room(GROW, arch, rigid=("loco_",))
    import room_finish
    room_finish.finish("union_depot", c, M, GROW)
    cam = S.big_cam(L.CAM, 24.0, rot_z=30, target=(0.2, 0.0, 1.2))
    kit.setup_render(64)
    street.grade()
    bpy.context.scene.view_settings.exposure = 1.0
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
    L.nav_floor(cam, "union_depot", S.grow_points(POINTS, GROW))
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    scene.render.resolution_percentage = a.scale
    out = os.path.join(ROOT, "renders", "union_depot")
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
        L.export_game(out, cam, "union_depot", S.grow_points(POINTS, GROW))
    print(f"[done] {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
