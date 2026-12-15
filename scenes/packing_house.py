"""A packing house in Milwaukee's Menomonee Valley, late on Oct 14, 1912: J. Ogden Armour's scene.

The house is unnamed: Milwaukee's packing district was the Menomonee Valley, while Armour & Co.
itself was in Chicago (the end card says so). There is no gore. Dressed sides hang in shadow on
the rail over sawdust, and steam rises from the scalding vats behind a half wall. A federal
inspector's desk stands by the door, and the time clock and work rules are on the north wall.
A catwalk with a broken rail runs along the west wall. Armour waits in the foreman's glass office
in the north-east corner. See PACKINGHOUSE_PLAN.md.

  blender -b -P BullMooseCase/scenes/packing_house.py -- [--scale 50] [--passes beauty,depth,walkmask]
Writes renders/packing_house/ and prototype/assets/packing_house/.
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

PEND = HWALL     # lamps hang where they always did
HWALL = 4.95     # walls and roof timbers are higher, so a person fits under them on the catwalk
GROW = 1.24   # Ellis: "slightly bigger scale": built at the lobby's size, then grown ~25% in floor area; props keep their size
POINTS = {
    "lobby_start": (6.1, -1.6, 0.0),
    "lobby_exit": (6.95, -1.6, 0.0),
    "town": (0.8, -1.5, 0.0), "egg": (2.45, Y1 - 0.1, 1.3),
    "clerk": (1.75, 1.75, 0.0),             # Armour, at the foot of his office stairs
    "clue_stamp": (4.4, -3.9, 0.84),      # inspector's desk by the door
    "stamp_stand": (4.6, -2.7, 0.0),
    "clue_log": (5.6, -3.9, 0.84),
    "log_stand": (5.7, -2.7, 0.0),
    "clue_rules": (1.9, Y1 - 0.1, 1.75),  # north wall, by the time clock
    "rules_stand": (1.6, 3.8, 0.0),
    "clue_ledger": (3.5, 4.65, 1.0),      # pay ledger on the shelf under the clock
    "ledger_stand": (3.4, 3.7, 0.0),
    "clue_jungle": (6.4, Y1 - 0.1, 2.9),  # clipping pinned up inside the office
    "jungle_stand": (6.3, 4.0, 1.4),
    "clue_letter": (5.4, 4.5, 2.2),       # company letter on the office desk
    "letter_stand": (5.2, 3.5, 1.4),
    "clue_rail": (-5.5, 3.8, 3.3),       # the broken catwalk rail
    "rail_stand": (-5.2, 4.5, 2.4),       # up on the catwalk itself
    "kitchen_door": (0.0, 0.0, 0.0),
    "stairs": (1.8, 3.0, 0.0),
}
OFF_X, OFF_Y, OFF_Z = 4.4, 2.0, 1.4      # the foreman's office: raised on posts in the north-east corner
CW_Z, CW_Y = 2.4, 3.8                    # catwalk along the north wall, west half


def mats():
    M = L.mats()
    M.update({
        "sawdust": S.planks("P3_floor", dark=(0.06, 0.04, 0.025), mid=(0.15, 0.1, 0.06), light=(0.3, 0.22, 0.13), wear=0.6, fac=0.8),
        "brick": S.brick("P3_brick", soot=0.8, tint=(0.55, 0.36, 0.3)),
        "whitewash": S.plaster("P3_whitewash", (0.25, 0.24, 0.2), (0.4, 0.39, 0.33), (0.52, 0.5, 0.43), brick_tint=(0.6, 0.4, 0.32), patch=0.58),
        "stone": S.wet_stone("P3_found"),
        "rust": S.rust("P3_rust", fac=0.6),
        "steel": S.rust("P3_steel", fac=0.25),
        "vat": S.rust("P3_vat", base=pa.painted("P3_copper", (0.05, 0.035, 0.025), (0.12, 0.08, 0.055), (0.22, 0.15, 0.1), stretch=(4, 4, 1), rough=0.45, spec=0.5), fac=0.4),
        "gutter": kit.flat_mat("P_gutter", (0.02, 0.02, 0.02), rough=0.3),
        "steam": kit.volume_mat("P3_steam", (0.9, 0.9, 0.88), 0.55, 0.2),
        "glass_warm": kit.emission_mat("P3_glass_warm", (1.0, 0.8, 0.5), 3.0),
        "office_glass": S.glass("P3_office_glass", (0.5, 0.45, 0.3), 0.18, 0.25),
        "muslin": pa.painted("P3_muslin", (0.36, 0.31, 0.25), (0.66, 0.6, 0.5), (0.86, 0.82, 0.72), rough=0.85),
        "cord": kit.flat_mat("P3_cord", (0.3, 0.22, 0.14), rough=0.8),
    })
    return M


def box(name, lo, hi, c, m, walk=False, bev=0.01):
    return L.box(name, lo, hi, c, m, walk=walk, bev=bev)


def light(name, loc, e, col, size=0.15):
    return S.light(name, loc, e, col, size)


def room(c, M):
    box("floor", (X0, Y0, -0.2), (X1, Y1, 0.0), c, M["sawdust"], walk=True, bev=0)
    for k, (x, y) in enumerate(((-3.0, -1.6), (0.6, -0.6), (3.0, 0.6), (-1.0, -3.4))):   # floor drains
        box(f"drain{k}", (x - 0.45, y - 0.2, 0), (x + 0.45, y + 0.2, 0.006), c, M["gutter"], walk=True, bev=0)
        for j in range(7):
            box(f"drainbar{k}_{j}", (x - 0.42 + j * 0.13, y - 0.18, 0.006), (x - 0.38 + j * 0.13, y + 0.18, 0.012), c, M["rust"], walk=True, bev=0)
    # north and west walls: whitewashed brick (scaling), stone footing, tall arched windows high up
    box("wall_n", (X0 - 0.3, Y1, 0), (X1 + 0.3, Y1 + 0.3, HWALL), c, M["whitewash"], bev=0)
    box("wall_w", (X0 - 0.3, Y0 + 0.8, 0), (X0, Y1 + 0.3, HWALL), c, M["brick"], bev=0)
    box("foot_n", (X0, Y1 - 0.08, 0), (X1, Y1, 0.6), c, M["stone"], bev=0.01)
    for k, x in enumerate((-5.2, -2.6, 0.0, 2.6)):
        box(f"win_n{k}", (x - 0.6, Y1 - 0.02, 2.75), (x + 0.6, Y1 + 0.02, 3.9), c, M["night_glass"], bev=0)
        for j in range(1, 4):
            box(f"win_nm{k}{j}", (x - 0.6 + j * 0.3, Y1 - 0.05, 2.75), (x - 0.57 + j * 0.3, Y1 - 0.02, 3.9), c, M["iron"], bev=0)
        box(f"win_nh{k}", (x - 0.6, Y1 - 0.05, 3.3), (x + 0.6, Y1 - 0.02, 3.34), c, M["iron"], bev=0)
    for k, y in enumerate((-2.6, 0.6)):
        box(f"win_w{k}", (X0 + 0.01, y - 0.5, 1.4), (X0 + 0.04, y + 0.5, 3.2), c, M["night_glass"], bev=0)
        box(f"win_wh{k}", (X0, y - 0.6, 3.2), (X0 + 0.1, y + 0.6, 3.4), c, M["brick"], bev=0.01)
        box(f"win_wsill{k}", (X0, y - 0.6, 1.3), (X0 + 0.14, y + 0.6, 1.4), c, M["stone"], bev=0.01)
        for j in range(5):
            box(f"win_wm{k}{j}", (X0 + 0.03, y - 0.5 + j * 0.25 - 0.018, 1.4), (X0 + 0.07, y - 0.5 + j * 0.25 + 0.018, 3.2), c, M["iron"], bev=0)
        for j in range(4):
            box(f"win_wt{k}{j}", (X0 + 0.03, y - 0.5, 1.4 + j * 0.59), (X0 + 0.07, y + 0.5, 1.435 + j * 0.59), c, M["iron"], bev=0)
    # the cut front: broken brick walls on a stone foundation, jagged, a gap for the street door on the east
    import random
    rnd = random.Random(4)
    x = X0
    while x < X1 - 2.0:
        h = 0.12 + rnd.uniform(0.0, 0.33) if x < -1.5 or x > 1.5 else 0.05 + rnd.uniform(0, 0.18)   # kept low so the detective is never hidden behind it
        box(f"front_b{x:.1f}", (x, Y0 - 0.3, 0.35), (x + 0.42, Y0, 0.35 + h), c, M["brick"], bev=0.01)
        x += 0.42
    box("front_found", (X0 - 0.3, Y0 - 0.35, -0.6), (X1 + 0.3, Y0, 0.35), c, M["stone"], bev=0.02)
    S.light("front_fill", (0.0, Y0 - 2.5, 1.5), 400, (0.35, 0.6, 0.85), 4.0)
    box("west_found", (X0 - 0.35, Y0, -0.6), (X0, Y1, 0.35), c, M["stone"], bev=0.02)
    box("wall_w_low", (X0 - 0.3, Y0, 0.35), (X0, Y0 + 0.8, 2.2), c, M["brick"], bev=0)
    box("east_low", (X1, 0.0, 0), (X1 + 0.3, Y1, 0.7), c, M["brick"], bev=0.01)
    box("east_found", (X1, Y0, -0.6), (X1 + 0.35, Y1, 0.0), c, M["stone"], bev=0.02)
    L.card("plant_sign", "pk_plant_sign", c, (-2.6, Y1 - 0.08, 2.35), 2.2)
    # overhead timbers with knee braces
    for k, x in enumerate((-4.6, -1.3, 2.0)):
        S.beam(f"truss{k}", (x - 0.14, 2.4, HWALL - 0.3), (x + 0.14, Y1, HWALL), c, M)
        b = kit.box(f"truss_knee{k}", (0.12, 0.12, 1.0), c, M["wood_dark"])
        b.location, b.rotation_euler = (x, Y1 - 0.5, HWALL - 0.65), (math.radians(-40), 0, 0)


def catwalk(c, M):
    """steel catwalk along the north wall over the vats, broken rail at its west end, a stair down"""
    x0, x1 = -6.9, 1.4
    box("cw_deck", (x0, CW_Y, CW_Z - 0.08), (x1, Y1 - 0.1, CW_Z), c, M["steel"], bev=0.005)
    for j in range(int((x1 - x0) / 0.25)):
        box(f"cw_slat{j}", (x0 + j * 0.25, CW_Y, CW_Z), (x0 + j * 0.25 + 0.04, Y1 - 0.1, CW_Z + 0.015), c, M["iron"], bev=0)
    for k, x in enumerate((-6.2, -3.2, -0.2, 1.3)):
        box(f"cw_post{k}", (x - 0.06, CW_Y, 0), (x + 0.06, CW_Y + 0.12, CW_Z), c, M["rust"], bev=0.005)
    # rail along the front: posts, top and mid rails, broken off and bent at the west end (the clue)
    for k in range(int((x1 - (x0 + 1.4)) / 0.3) + 1):
        x = x0 + 1.4 + k * 0.3
        kit.cylinder(f"cw_rp{k}", 0.022, 1.0, c, M["rust"], segments=6).location = (x, CW_Y + 0.03, CW_Z)
    for zz in (0.5, 1.0):
        r = kit.cylinder(f"cw_rail{zz}", 0.02, x1 - (x0 + 1.4), c, M["rust"], segments=6)
        r.location, r.rotation_euler = (x0 + 1.4, CW_Y + 0.03, CW_Z + zz), (0, math.radians(90), 0)
    bent = kit.cylinder("cw_broken", 0.02, 0.9, c, M["rust"], segments=6)
    bent.location, bent.rotation_euler = (x0 + 1.4, CW_Y + 0.03, CW_Z + 1.0), (math.radians(55), math.radians(-60), 0)
    S.slope_rail("cw_end", (x1 - 0.05, CW_Y + 0.05, CW_Z), (x1 - 0.05, Y1 - 0.12, CW_Z), c, M, h=1.0, rail="rust", post="rust", r=0.02, newels=(False, False))
    # a real stair at the west end, along the wall: twelve plate treads a person can climb
    n, run, sx0, sx1 = 12, 0.28, X0 + 0.12, X0 + 1.5   # widened Dec 14
    for k in range(n - 1):
        y, z = CW_Y - (k + 1) * run, CW_Z - (k + 1) * CW_Z / n
        box(f"cw_step{k}", (sx0, y, z - 0.05), (sx1, y + run + 0.03, z), c, M["steel"], bev=0.004)
        box(f"cw_nose{k}", (sx0, y - 0.01, z - 0.06), (sx1, y + 0.03, z + 0.004), c, M["iron"], bev=0)
    S.slope_rail("cw_stair_rail", (sx1, CW_Y - n * run + 0.2, 0.05), (sx1, CW_Y, CW_Z), c, M, h=0.95, rail="rust", post="rust", r=0.02)
    for k, xx in enumerate((sx0, sx1)):      # the stringers under the treads
        S.stringer(f"cw_stringer{k}", (xx, CW_Y - n * run, 0.0), (xx, CW_Y, CW_Z), c, M["rust"])
    # pipes along the north wall
    for k, z in enumerate((1.6, 1.85)):
        p = kit.cylinder(f"npipe{k}", 0.07, 8.3, c, M["rust"], segments=10)
        p.location, p.rotation_euler = (x0, Y1 - 0.25 - k * 0.18, z), (0, math.radians(90), 0)


def vats_and_tables(c, M):
    """three riveted rendering tanks under the catwalk, steaming; pipes from the wall; a cutting table"""
    for k, (x, r) in enumerate(((-4.2, 0.85), (-1.9, 0.95), (0.3, 0.75))):
        y = 3.1
        kit.cylinder(f"vat{k}", r, 1.6, c, M["vat"], segments=28).location = (x, y, 0.35)
        kit.cylinder(f"vat_rim{k}", r + 0.06, 0.1, c, M["rust"], segments=28).location = (x, y, 1.9)
        for j, zz in enumerate((0.55, 1.15, 1.75)):
            kit.cylinder(f"vat_band{k}{j}", r + 0.02, 0.05, c, M["iron"], segments=28).location = (x, y, zz)
        for j in range(4):
            a = j * math.pi / 2 + 0.4
            kit.cylinder(f"vat_leg{k}{j}", 0.05, 0.4, c, M["iron"], segments=6).location = (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), 0)
        kit.cylinder(f"vat_pipe{k}", 0.08, 1.2, c, M["rust"], segments=10).location = (x, y + r - 0.1, 1.95)
        kit.cylinder(f"vat_tap{k}", 0.05, 0.25, c, M["brass"], segments=8).location = (x, y - r - 0.05, 0.5)
        st = kit.cylinder(f"steam{k}", r * 0.7, 1.6, kit.get_collection("FX"), M["steam"], segments=12, radius_top=r * 1.3)
        st.location = (x, y, 2.0)
        st["is_fog"] = True
    box("cut_table", (-3.2, -0.6, 0.85), (-0.8, 0.3, 0.95), c, M["wood"], bev=0.02)
    for x in (-3.1, -0.95):
        for y in (-0.5, 0.15):
            box(f"ct_leg{x}{y}", (x, y, 0), (x + 0.08, y + 0.08, 0.85), c, M["steel"], bev=0)
    kit.blob("cleaver", 0.12, (1.6, 0.5, 0.1), c, M["steel"]).location = (-1.6, -0.15, 0.97)


def rail_and_sides(c, M):
    """the overhead trolley beam with hooks; dressed sides hang mid-floor, clear of Armour at the office stairs"""
    box("ibeam", (-6.2, 1.1, 3.35), (4.2, 1.3, 3.55), c, M["rust"], bev=0.01)
    box("ibeam_flange", (-6.2, 1.02, 3.32), (4.2, 1.38, 3.37), c, M["rust"], bev=0.005)
    for k, x in enumerate((-5.6, -1.8, 2.0)):
        box(f"ibeam_hanger{k}", (x - 0.04, 1.16, 3.55), (x + 0.04, 1.24, HWALL), c, M["iron"], bev=0)
    for k, x in enumerate((-2.2, -1.5, -0.8, -0.1, 0.6)):
        kit.cylinder(f"trolley{k}", 0.1, 0.12, c, M["iron"], segments=10).location = (x, 1.2, 3.2)
        kit.cylinder(f"hookchain{k}", 0.012, 0.35, c, M["steel"], segments=6).location = (x, 1.2, 2.85)
        L.card(f"side{k}", f"pk_carcass_{k % 3}", c, (x, 1.2, 2.05), 0.5)
    for k, x in enumerate((-4.6, -3.8, -3.0)):
        kit.cylinder(f"hook{k}", 0.012, 0.3, c, M["steel"], segments=6).location = (x, 1.2, 2.9)
    for k, (x, y) in enumerate(((-3.6, -4.0), (0.0, -4.2))):   # hook racks at the front
        for dx in (-0.7, 0.7):
            box(f"rack{k}{dx}", (x + dx - 0.04, y - 0.04, 0), (x + dx + 0.04, y + 0.04, 1.9), c, M["rust"], bev=0)
        box(f"racktop{k}", (x - 0.75, y - 0.03, 1.85), (x + 0.75, y + 0.03, 1.92), c, M["rust"], bev=0)
        for j in range(5):
            kit.cylinder(f"rackhook{k}{j}", 0.012, 0.25, c, M["steel"], segments=6).location = (x - 0.5 + j * 0.25, y, 1.6)


def trolley_lines(c, M):
    """the set piece: two more overhead rails the length of the floor, hung with muslin-wrapped sides of beef,
    floor drains under them, a time-card rack by the clock and a glazed inspector's booth by the door"""
    rng = __import__("random").Random(14)
    for li, (y, x0, x1) in enumerate(((-0.9, -6.2, 3.4), (-2.55, -6.2, 2.6))):
        box(f"rail{li}", (x0, y - 0.08, 3.38), (x1, y + 0.08, 3.52), c, M["rust"], bev=0.01)
        box(f"rail{li}_fl", (x0, y - 0.15, 3.34), (x1, y + 0.15, 3.38), c, M["rust"], bev=0.005)
        x = x0 + 0.5
        while x < x1 - 0.3:
            box(f"rail{li}_h{x:.1f}", (x - 0.03, y - 0.03, 3.52), (x + 0.03, y + 0.03, HWALL), c, M["iron"], bev=0)
            x += 2.4
        x = x0 + 0.45
        k = 0
        while x < x1 - 0.3:
            if rng.random() < 0.82:
                kit.cylinder(f"tr{li}_{k}", 0.08, 0.1, c, M["iron"], segments=10).location = (x, y, 3.24)
                kit.cylinder(f"ch{li}_{k}", 0.01, 0.3, c, M["steel"], segments=6).location = (x, y, 2.92)
                h = 1.25 + rng.random() * 0.2
                b = kit.blob(f"beef{li}_{k}", 0.3, (0.85, 0.6, h / 0.6), c, M["muslin"], rng=rng, lumpy=0.12)
                b.location, b.rotation_euler = (x, y, 2.95 - h), (0, 0, rng.uniform(-0.5, 0.5))   # blob origin is its base
                for t in (0.3, 0.62):   # the cords that bind the cloth
                    r = kit.cylinder(f"cord{li}_{k}_{t}", 0.27, 0.03, c, M["cord"], segments=12)
                    r.location, r.scale = (x, y, 2.95 - h + h * t), (1.0, 0.72, 1)
                    r.rotation_euler = b.rotation_euler
            x += 0.62 + rng.random() * 0.12
            k += 1
    for k, (x, y) in enumerate(((-4.6, -1.7), (-1.4, -1.75), (1.6, -1.7), (-3.0, 0.3))):   # floor drains
        box(f"drain{k}", (x - 0.3, y - 0.2, -0.01), (x + 0.3, y + 0.2, 0.006), c, M["gutter"], bev=0)
        for j in range(6):
            box(f"drainbar{k}_{j}", (x - 0.28 + j * 0.11, y - 0.19, 0.0), (x - 0.25 + j * 0.11, y + 0.19, 0.012), c, M["iron"], bev=0)
        sm = kit.cylinder(f"drainsteam{k}", 0.25, 1.4, kit.get_collection("FX"), M["steam"], segments=10, radius_top=0.6)
        sm.location = (x, y, 0.02)
    # time-card rack beside the clock: a board with rows of pale cards
    box("card_board", (0.25, Y1 - 0.06, 1.05), (1.35, Y1 - 0.01, 2.15), c, M["wood_dark"], bev=0.01)
    for r_ in range(5):
        for col in range(6):
            if rng.random() < 0.85:
                box(f"tcard{r_}_{col}", (0.32 + col * 0.17, Y1 - 0.09, 1.12 + r_ * 0.2), (0.44 + col * 0.17, Y1 - 0.06, 1.12 + r_ * 0.2 + 0.16 + rng.random() * 0.02), c, M["muslin"], bev=0)
    # the inspector's booth: timber posts, a half wall and glass on the west and south sides, a little roof
    for k, (x, y) in enumerate(((3.7, -4.6), (3.7, -3.25), (6.4, -4.6))):
        box(f"booth_post{k}", (x - 0.05, y - 0.05, 0), (x + 0.05, y + 0.05, 2.5), c, M["wood_dark"], bev=0.01)
    box("booth_half_w", (3.66, -4.6, 0), (3.74, -3.25, 1.0), c, M["wood_dark"], bev=0.01)
    box("booth_glass_w", (3.69, -4.55, 1.0), (3.71, -3.3, 2.3), c, M["office_glass"], bev=0)
    box("booth_beam", (3.6, -4.68, 2.45), (6.5, -4.52, 2.55), c, M["wood_dark"], bev=0.01)   # open top, so the desk shows
    box("booth_beam_w", (3.62, -4.68, 2.45), (3.78, -3.2, 2.55), c, M["wood_dark"], bev=0.01)
    light("booth_lamp", (5.0, -3.9, 2.3), 120, (1.0, 0.78, 0.5), 0.2)


def clock_wall(c, M):
    L.card("time_clock", "pk_time_clock", c, (2.9, Y1 - 0.08, 1.9), 0.9)
    box("ledger_shelf", (3.1, 4.4, 0.95), (3.9, 4.95, 1.0), c, M["wood"], bev=0.01)
    L.card("pay_ledger", "pk_pay_ledger", c, (3.5, 4.65, 1.0), 0.6, wall="top")
    L.card("rules", "pk_work_rules", c, (1.9, Y1 - 0.08, 1.75), 0.62)


def office(c, M):
    """the foreman's office up on timber posts, glazed on two sides, a stair up from the west"""
    box("off_floor", (OFF_X, OFF_Y, OFF_Z - 0.18), (X1, Y1, OFF_Z), c, M["wood"], walk=True, bev=0.01)
    for k, (x, y) in enumerate(((OFF_X + 0.1, OFF_Y + 0.1), (X1 - 0.2, OFF_Y + 0.1), (OFF_X + 0.1, Y1 - 0.3), (5.7, OFF_Y + 0.1))):
        box(f"off_post{k}", (x - 0.1, y - 0.1, 0), (x + 0.1, y + 0.1, OFF_Z - 0.18), c, M["wood_dark"], bev=0.01)
    for k, x in enumerate((OFF_X + 0.1, 5.7)):
        b = kit.box(f"off_brace{k}", (0.09, 0.09, 1.2), c, M["wood_dark"])
        b.location, b.rotation_euler = (x + 0.4, OFF_Y + 0.1, OFF_Z - 0.6), (0, math.radians(40), 0)
    # stair along x up to the west doorway
    for k in range(7):
        x = 2.0 + k * 0.34
        box(f"off_step{k}", (x, 2.06, 0), (x + 0.36, 3.2, (k + 1) * OFF_Z / 7), c, M["wood"], walk=True, bev=0.01)
    for k, y in enumerate((2.1, 3.18)):
        S.slope_rail(f"off_rail{k}", (2.1, y, 0.2), (OFF_X, y, OFF_Z), c, M, h=0.9, rail="iron", post="iron", r=0.02, newels=(True, False))
    # walls: dado, glazing in mullions, cornice
    Z = OFF_Z
    for name, lo, hi in (("s", (OFF_X, OFF_Y - 0.04), (X1, OFF_Y + 0.04)), ("w", (OFF_X - 0.04, 3.2), (OFF_X + 0.04, Y1))):
        box(f"off_dado_{name}", (*lo, Z), (*hi, Z + 0.9), c, M["panel"], bev=0.005)
        box(f"off_glass_{name}", (lo[0] + 0.01, lo[1] + 0.01, Z + 0.9), (hi[0] - 0.01, hi[1] - 0.01, Z + 2.3), c, M["office_glass"], bev=0)
        box(f"off_head_{name}", (lo[0] - 0.02, lo[1] - 0.02, Z + 2.3), (hi[0] + 0.02, hi[1] + 0.02, Z + 2.42), c, M["wood_dark"], bev=0.005)
    for j in range(9):
        x = OFF_X + 0.3 * j
        box(f"off_mull_s{j}", (x - 0.02, OFF_Y - 0.05, Z + 0.9), (x + 0.02, OFF_Y + 0.05, Z + 2.3), c, M["wood_dark"], bev=0)
    for j in range(7):
        y = 3.2 + 0.3 * j
        box(f"off_mull_w{j}", (OFF_X - 0.05, y - 0.02, Z + 0.9), (OFF_X + 0.05, y + 0.02, Z + 2.3), c, M["wood_dark"], bev=0)
    for j in range(1, 3):
        box(f"off_tran_s{j}", (OFF_X, OFF_Y - 0.05, Z + 0.9 + j * 0.47), (X1, OFF_Y + 0.05, Z + 0.93 + j * 0.47), c, M["wood_dark"], bev=0)
    box("off_desk", (5.0, 4.2, Z), (6.2, 4.85, Z + 0.78), c, M["wood_dark"], bev=0.015)
    L.card("letter", "pk_company_letter", c, (5.4, 4.5, Z + 0.785), 0.38, wall="top", rot=0.15)
    L.card("jungle", "pk_jungle_clipping", c, (6.4, Y1 - 0.09, Z + 1.5), 0.55)
    box("off_cabinet", (6.6, 2.6, Z), (6.95, 3.6, Z + 1.5), c, M["wood_dark"], bev=0.015)
    kit.cylinder("off_lamp_post", 0.02, 0.35, c, M["brass"]).location = (6.0, 4.6, Z + 0.78)
    kit.blob("off_lamp", 0.14, (1.3, 1.3, 0.6), c, M["glass_warm"]).location = (6.0, 4.6, Z + 1.15)
    light("off_lamp_l", (6.0, 4.4, Z + 1.0), 160, (1.0, 0.75, 0.45), 0.1)
    S.pendant("off_pend", (5.4, 3.4, Z + 2.4), c, M, e=200, cord=0.3)


def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("packing_night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.015, 0.03, 0.04, 1)
    g.i(bg, "Strength").default_value = 0.6
    g.link(g.o(bg, "Background"), g.i(g.node("ShaderNodeOutputWorld"), "Surface"))
    c = kit.get_collection("Packing")
    S.pendant("cw_lamp", (-2.0, 4.3, HWALL), c, M, e=300, cord=0.1, shade="iron")
    for k, (x, y, e) in enumerate(((-3.0, 2.0, 380), (-0.6, 1.9, 380), (1.8, 0.0, 300), (-3.6, -2.4, 280), (5.0, -3.0, 300), (-5.4, -1.7, 260), (-0.6, -1.75, 300))):
        S.pendant(f"cage{k}", (x, y, PEND), c, M, e=e, cord=1.1 + 0.3 * (k % 2), shade="iron")
    for k, x in enumerate((-5.2, -2.6, 0.0, 2.6)):
        a = bpy.data.lights.new(f"moon{k}", "AREA")
        a.energy, a.color, a.size = 120, (0.35, 0.6, 0.85), 1.2
        o = bpy.data.objects.new(f"moon{k}", a)
        o.location, o.rotation_euler = (x, Y1 + 0.8, 3.4), (math.radians(-60), 0, 0)
        scene.collection.objects.link(o)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (X0 - 1, Y0 - 1, 0), (X1 + 2, Y1 + 1, 4.5), fx, kit.volume_mat("P_haze", (0.85, 0.85, 0.8), 0.028, 0.5))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


def grow(arch):
    S.grow_room(GROW, arch)


def build():
    kit.reset_scene()
    M = mats()
    c = kit.get_collection("Packing")
    room(c, M)
    catwalk(c, M)
    arch = set(bpy.data.objects)
    rail_and_sides(c, M)
    trolley_lines(c, M)
    vats_and_tables(c, M)
    inspector_desk(c, M)
    clock_wall(c, M)
    office(c, M)
    P = lambda pid, loc, rot=0, sc=1.0: dressing.prop(pid, loc, rot, c, sc)
    P("wooden_crate_01", (-6.2, -4.2, 0.0), 8)
    P("wooden_crate_02", (-6.3, -3.4, 0.0), -12)
    P("wooden_crate_01", (-6.2, -4.1, 0.62), 35, 0.9)
    P("wine_barrel_01", (-5.2, -4.3, 0), 0, 0.9) if False else P("barrel_03", (-5.2, -4.3, 0), 20)
    P("wooden_barrels_01", (3.0, -4.3, 0), 90, 0.9)
    P("wooden_bucket_01", (-1.6, 0.6, 0), 0)
    P("metal_tool_chest", (6.4, 0.45, 0.19), 90)
    P("picke_dirty_01", (1.2, -3.6, 0), 30)
    P("wooden_crate_02", (3.9, 1.3, 0), 5)
    P("wooden_crate_01", (6.3, 1.2, 0), -20)
    for k, (x, y, rot) in enumerate(((2.4, -1.8, 20), (-4.4, 0.9, -10))):   # hand carts
        b = kit.box(f"cart{k}", (1.2, 0.6, 0.08), c, M["wood"])
        b.location, b.rotation_euler = (x, y, 0.35), (0, 0, math.radians(rot))
        h = kit.box(f"carth{k}", (0.05, 0.6, 0.7), c, M["iron"])
        h.location, h.rotation_euler = (x - 0.6 * math.cos(math.radians(rot)), y - 0.6 * math.sin(math.radians(rot)), 0.7), (0, 0, math.radians(rot))
        for s in (-1, 1):
            w = kit.cylinder(f"cartw{k}{s}", 0.17, 0.05, c, M["iron"], segments=12)
            w.location, w.rotation_euler = (x + 0.3 * math.cos(math.radians(rot)) - s * 0.32 * math.sin(math.radians(rot)), y + 0.3 * math.sin(math.radians(rot)) + s * 0.32 * math.cos(math.radians(rot)), 0.17), (math.radians(90), 0, math.radians(rot))
    lighting(M)
    S.add_arch(arch, "off_", skip=("off_desk", "off_cabinet", "off_lamp", "off_pend"))
    grow(arch)
    S.exit_door("street_door", (X1 * GROW, -1.6 * GROW), c, M, w=1.6, h=2.6, double=True, glazed=False, trim="iron", low_mat="brick", span=(-1.6 * GROW, (-1.6 * GROW) - Y0 * GROW))
    import room_finish
    room_finish.finish("packing_house", c, M, GROW)
    cam = S.big_cam(L.CAM, 23.5, rot_z=30, target=(0.3, 0.3, 1.35))
    kit.setup_render(64)
    street.grade()
    bpy.context.scene.view_settings.exposure = 0.75
    return cam


def inspector_desk(c, M):
    box("insp_desk", (3.9, -4.4, 0), (6.2, -3.4, 0.82), c, M["wood_dark"], bev=0.015)
    L.card("stamp", "pk_inspected_stamp", c, (4.4, -3.9, 0.83), 0.5, wall="top", rot=0.3)
    L.card("logbook", "pk_inspector_logbook", c, (5.6, -3.9, 0.83), 0.72, wall="top", rot=-0.1)
    box("tag_spike", (5.05, -4.25, 0.82), (5.08, -4.22, 1.05), c, M["steel"], bev=0)
    box("insp_chair", (4.9, -4.9, 0), (5.4, -4.5, 0.48), c, M["wood"], bev=0.01)



def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", default="beauty,depth,walkmask")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=int, default=100)
    a = ap.parse_args(argv)
    t0 = time.time()
    cam = build()
    L.nav_floor(cam, "packing_house", S.grow_points(POINTS, GROW))
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    scene.render.resolution_percentage = a.scale
    out = os.path.join(ROOT, "renders", "packing_house")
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
        L.export_game(out, cam, "packing_house", S.grow_points(POINTS, GROW))
    print(f"[done] {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
