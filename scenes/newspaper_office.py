"""The night newsroom of a Milwaukee evening paper (unnamed), late on Oct 14, 1912.

Rolltop and reporters' desks, typewriters, a telegraph desk where the wires come in, a wall of pinned
clippings, the editor's desk under a green-shaded lamp, stacks of the late edition. A night editor and a
telegraph operator (both invented) are still at work.

  blender -b -P BullMooseCase/scenes/newspaper_office.py
Writes renders/newspaper_office/ and prototype/assets/newspaper_office/.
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

GROW = 1.24
CLIP_Y = (0.4, 1.3, 2.2, 3.1)    # four clippings pinned on the west wall
POINTS = {
    "lobby_start": (6.1, -1.6, 0.0),
    "lobby_exit": (6.95, -1.6, 0.0),
    "town": (1.8, 0.9, 0.0), "egg": (2.0, Y1 - 0.06, 0.2),
    "clerk": (-4.0, 3.1, 0.0),            # the night editor, behind his desk
    "operator": (5.95, 3.85, 0.0),          # the telegraph operator at the wire desk
    "operator_stand": (4.5, 2.3, 0.0),
    "clue_telegram": (3.3, 4.5, 0.8),     # Perkins telegram on the telegraph desk
    "telegram_stand": (3.1, 3.3, 0.0),
    "clue_notes": (-2.87, -2.6, 0.82),    # a reporter's notes (the trust-suit tally) on the near desk by the aisle
    "notes_stand": (-2.3, -1.6, 0.0),
    "clue_baer": (-2.87, -0.4, 0.85),     # a copy of Baer's 1902 letter, on a reporter's desk clear of the editor
    "baer_stand": (-2.3, 0.6, 0.0),
    "kitchen_door": (-3.2, 0.2, 0.0),
    "stairs": (-6.0, -2.0, 0.0),
    "press_a": (0.75, -4.35, -2.6 + 3.3),   # rotary press: top far corner
    "press_b": (4.3, -1.55, -2.6 + 0.4),    # near low corner
    "press_web": (2.4, -2.95, -2.6 + 1.65), # the paper web between the decks
    "press_out": (2.45, -1.1, -2.6 + 1.1),  # the folder delivery
}
for k, y in enumerate(CLIP_Y):
    POINTS[f"clue_clip{k}"] = (X0 + 0.08, y, 1.6)
    POINTS[f"clip{k}_stand"] = (X0 + 1.2, y, 0.0)


ST_X1 = 0.7       # the pressroom stair (widened Dec 14: room for two people to pass) runs down the pit's west wall, between PIT_X0 and here
PIT_X0, PIT_X1, PIT_Y1, PIT_Z = -0.85, 4.6, -1.0, -2.6     # the pressroom below, open at the front right


def mats():
    M = L.mats()
    M.update({
        "plaster": S.plaster("N2_plaster", (0.3, 0.29, 0.24), (0.5, 0.48, 0.41), (0.64, 0.61, 0.52), brick_tint=(0.58, 0.36, 0.28), patch=0.55, crack=0.7),
        "boards": S.planks("N2_boards", wear=0.7),
        "brick": S.brick("N2_brick", soot=0.6, tint=(0.55, 0.34, 0.27)),
        "concrete": S.wet_stone("N2_pitfloor"),
        "pressiron": S.rust("N2_press", fac=0.3),
        "green": kit.flat_mat("N_green", (0.05, 0.25, 0.12), rough=0.4),
        "black": kit.flat_mat("N_black", (0.03, 0.03, 0.03), rough=0.5),
        "brass": kit.flat_mat("N_brass", (0.6, 0.45, 0.18), rough=0.35),
        "red": kit.flat_mat("N2_red", (0.5, 0.05, 0.03), rough=0.4),
        "cork": pa.painted("N2_cork", (0.2, 0.12, 0.06), (0.34, 0.22, 0.12), (0.46, 0.32, 0.18), scale=6.0),
        "newsprint": pa.painted("N_newsprint", (0.45, 0.43, 0.38), (0.6, 0.58, 0.52), (0.72, 0.7, 0.64), scale=8.0),
        "glass_warm": kit.emission_mat("N2_glass_warm", (1.0, 0.85, 0.55), 4.0),
    })
    return M


def box(name, lo, hi, c, m, walk=False, bev=0.01):
    return L.box(name, lo, hi, c, m, walk=walk, bev=bev)


def light(name, loc, e, col, size=0.15):
    return S.light(name, loc, e, col, size)


def room(c, M):
    # the floor, cut round the pressroom hole
    box("floor_w", (X0, Y0, -0.2), (PIT_X0, Y1, 0.0), c, M["boards"], walk=True, bev=0)
    box("floor_n", (PIT_X0, PIT_Y1, -0.2), (X1, Y1, 0.0), c, M["boards"], walk=True, bev=0)
    box("floor_e", (PIT_X1, Y0, -0.2), (X1, PIT_Y1, 0.0), c, M["boards"], walk=True, bev=0)
    import random
    rnd = random.Random(7)
    for k in range(5, 18):                    # splintered board ends along the hole's north edge
        x = PIT_X0 + 0.3 * k
        box(f"splinter{k}", (x, PIT_Y1 - rnd.uniform(0.05, 0.35), -0.12), (x + 0.22, PIT_Y1, -0.02), c, M["boards"], bev=0.005)
    box("joist_edge", (ST_X1, PIT_Y1 - 0.05, -0.45), (PIT_X1, PIT_Y1 + 0.1, -0.2), c, M["wood_dark"], bev=0.01)
    # the pit: concrete floor, brick walls
    box("pit_floor", (PIT_X0, Y0 - 0.3, PIT_Z - 0.2), (PIT_X1, PIT_Y1, PIT_Z), c, M["concrete"], bev=0)
    box("pit_w", (PIT_X0 - 0.05, Y0 - 0.3, PIT_Z), (PIT_X0 + 0.15, PIT_Y1, -0.2), c, M["brick"], bev=0)
    box("pit_e", (PIT_X1 - 0.15, Y0 - 0.3, PIT_Z), (PIT_X1 + 0.05, PIT_Y1, -0.2), c, M["brick"], bev=0)
    box("pit_n", (PIT_X0, PIT_Y1 - 0.02, PIT_Z), (PIT_X1, PIT_Y1 + 0.13, -0.2), c, M["brick"], bev=0)
    # a real stair down to the press, thirteen treads along the west wall of the pit
    n, run = 13, 0.255
    for k in range(n - 1):
        y = PIT_Y1 - 0.02 - (k + 1) * run
        box(f"pit_step{k}", (PIT_X0 + 0.15, y, PIT_Z), (ST_X1, y + run + 0.01, PIT_Z * (k + 1) / n), c, M["boards"], walk=True, bev=0.008)
        box(f"pit_nose{k}", (PIT_X0 + 0.15, y - 0.015, PIT_Z * (k + 1) / n - 0.05), (ST_X1 + 0.02, y + 0.03, PIT_Z * (k + 1) / n + 0.004), c, M["iron"], bev=0)
    S.slope_rail("pit_stair_rail", (ST_X1, PIT_Y1 + 0.05, 0.0), (ST_X1, PIT_Y1 - n * run + 0.2, PIT_Z + 0.1), c, M, h=0.92, rail="wood_dark", post="iron", r=0.02, newels=(False, True))
    S.balustrade("pit_rail_n", (ST_X1, PIT_Y1 + 0.05), (PIT_X1, PIT_Y1 + 0.05), 0.0, c, M, h=0.95, rail="wood_dark", post="iron")
    S.balustrade("pit_rail_w", (PIT_X0 - 0.05, Y0 + 0.3), (PIT_X0 - 0.05, PIT_Y1), 0.0, c, M, h=0.95, rail="wood_dark", post="iron")
    S.balustrade("pit_rail_e", (PIT_X1 + 0.05, Y0 + 0.3), (PIT_X1 + 0.05, PIT_Y1), 0.0, c, M, h=0.95, rail="wood_dark", post="iron")
    # walls: cracked plaster over brick, dark wainscot, tall arched windows with rain behind
    box("wall_n", (X0 - 0.25, Y1, PIT_Z), (X1, Y1 + 0.25, HWALL), c, M["plaster"], bev=0)
    box("wall_w", (X0 - 0.25, Y0, PIT_Z), (X0, Y1 + 0.25, HWALL), c, M["plaster"], bev=0)
    box("wains_n", (X0, Y1 - 0.05, 0), (X1, Y1, 1.0), c, M["panel"])
    box("wains_w", (X0, Y0, 0), (X0 + 0.05, Y1, 1.0), c, M["panel"])
    box("front_cut", (X0 - 0.25, Y0 - 0.3, PIT_Z - 0.2), (PIT_X0, Y0, 0.0), c, M["brick"], bev=0)
    box("front_cut_e", (PIT_X1, Y0 - 0.3, PIT_Z - 0.2), (X1, Y0, 0.0), c, M["brick"], bev=0)
    for k, (x0, x1) in enumerate(((-5.0, -3.6), (-1.0, 0.4))):
        box(f"win{k}", (x0, Y1 - 0.02, 0.95), (x1, Y1, 2.85), c, M["night_glass"], bev=0)
        a = kit.cylinder(f"win_arch{k}", (x1 - x0) / 2, 0.02, c, M["night_glass"], segments=20)
        a.rotation_euler, a.location = (math.radians(90), 0, 0), ((x0 + x1) / 2, Y1 - 0.01, 2.85)
        for j in range(1, 4):
            box(f"winm{k}{j}", (x0 + j * (x1 - x0) / 4 - 0.02, Y1 - 0.05, 0.95), (x0 + j * (x1 - x0) / 4 + 0.02, Y1 - 0.02, 3.5 if j == 2 else 3.4), c, M["wood_dark"], bev=0)
        for j in range(1, 4):
            box(f"winh{k}{j}", (x0, Y1 - 0.05, 0.95 + j * 0.62), (x1, Y1 - 0.02, 0.98 + j * 0.62), c, M["wood_dark"], bev=0)
        box(f"win_sill{k}", (x0 - 0.1, Y1 - 0.14, 0.87), (x1 + 0.1, Y1, 0.95), c, M["wood_dark"], bev=0)
    box("win_w", (X0 + 0.0, -3.8, 0.95), (X0 + 0.02, -2.2, 2.85), c, M["night_glass"], bev=0)
    for j, (a, b, z0, z1) in enumerate(((-3.88, -3.8, 0.87, 2.93), (-2.2, -2.12, 0.87, 2.93), (-3.88, -2.12, 2.85, 2.95), (-3.8, -2.2, 1.87, 1.94),
                                        (-3.02, -2.98, 0.95, 2.85))):
        box(f"win_w_bar{j}", (X0, a, z0), (X0 + 0.07, b, z1), c, M["wood_dark"], bev=0)
    box("win_w_sill", (X0, -3.92, 0.87), (X0 + 0.15, -2.08, 0.95), c, M["wood_dark"], bev=0.01)
    box("door_n", (1.6, Y1 - 0.06, 0), (2.4, Y1 - 0.02, 2.2), c, M["wood_dark"], bev=0.01)
    box("door_n_frame", (1.5, Y1 - 0.08, 2.2), (2.5, Y1 - 0.02, 2.3), c, M["wood"], bev=0.01)
    # timber posts and beams with iron brackets
    for k, (x, y) in enumerate(((-1.6, 0.6), (2.6, 0.6))):
        box(f"post{k}", (x - 0.14, y - 0.14, 0), (x + 0.14, y + 0.14, HWALL - 0.3), c, M["wood_dark"], bev=0.01)
        S.beam(f"beam_y{k}", (x - 0.14, y, HWALL - 0.3), (x + 0.14, Y1, HWALL), c, M)
        for s in (-1, 1):
            b = kit.box(f"brk{k}{s}", (0.05, 0.05, 0.8), c, M["iron"])
            b.location, b.rotation_euler = (x + s * 0.3, y, HWALL - 0.6), (0, math.radians(45 * s), 0)
    S.beam("beam_x", (-1.6, 0.46, HWALL - 0.3), (2.6, 0.74, HWALL), c, M)
    for k, z in enumerate((3.4, 3.6)):
        p = kit.cylinder(f"wpipe{k}", 0.05, Y1 - Y0, c, M["iron"], segments=8)
        p.location, p.rotation_euler = (X0 + 0.15 + k * 0.12, Y0, z), (math.radians(-90), 0, 0)
    # the clippings: a cork board on the west wall
    box("cork", (X0 + 0.02, -0.2, 1.0), (X0 + 0.07, 3.7, 2.3), c, M["cork"], bev=0.01)
    box("cork_frame", (X0 + 0.01, -0.28, 0.92), (X0 + 0.06, 3.78, 2.38), c, M["wood_dark"], bev=0.01)
    for k, (y, img) in enumerate(zip(CLIP_Y, ("nw_clip_northern_securities", "nw_clip_us_steel", "nw_clip_rat_in_corner", "nw_clip_pinchot"))):
        L.card(f"clip{k}", img, c, (X0 + 0.085, y, 1.6 + 0.06 * (k % 2)), 0.62, wall="w", emit=0.1)
    for k, (y, z) in enumerate(((-0.05, 1.3), (0.85, 2.05), (1.75, 1.15), (2.65, 2.0), (3.5, 1.4))):
        box(f"scrap{k}", (X0 + 0.07, y - 0.12, z), (X0 + 0.08, y + 0.12, z + 0.25), c, M["paperpage"], bev=0)


def press(c, M):
    """the rotary press down in the pit: frames, inked rollers, gears, a paper web, a catwalk"""
    z = PIT_Z
    box("press_base", (1.2, -4.4, z), (4.0, -1.8, z + 0.4), c, M["pressiron"], bev=0.03)
    for name, x in (("fw", 1.3), ("fe", 3.7)):
        box(f"press_{name}", (x, -4.3, z + 0.4), (x + 0.2, -1.9, z + 2.1), c, M["pressiron"], bev=0.03)
    for k, (y, zz, r, m) in enumerate(((-4.0, 0.8, 0.3, "iron"), (-3.4, 1.1, 0.25, "black"), (-2.9, 0.9, 0.3, "iron"),
                                         (-2.4, 1.4, 0.22, "black"), (-3.1, 1.75, 0.2, "brass"), (-3.8, 1.6, 0.18, "black"))):
        r_ = kit.cylinder(f"roller{k}", r, 2.3, c, M[m], segments=20)
        r_.location, r_.rotation_euler = (1.4, y, z + zz), (0, math.radians(90), 0)
    for k, (y, zz, r) in enumerate(((-3.6, 1.2, 0.45), (-2.6, 0.75, 0.32))):
        g = kit.cylinder(f"gear{k}", r, 0.08, c, M["pressiron"], segments=24)
        g.location, g.rotation_euler = (3.9, y, z + zz), (0, math.radians(90), 0)
    roll = kit.cylinder("paper_roll", 0.5, 2.0, c, M["paperpage"], segments=24)
    roll.location, roll.rotation_euler = (1.5, -1.6 + 0.0, z + 1.1), (0, math.radians(90), 0)
    web = kit.box("paper_web", (2.0, 1.6, 0.01), c, M["paperpage"])
    web.location, web.rotation_euler = (2.5, -2.4, z + 1.7), (math.radians(-25), 0, 0)
    box("press_cat", (1.2, -4.6, z + 2.1), (4.0, -4.3, z + 2.15), c, M["iron"], bev=0)
    # the set piece: the full two-deck web press, built tall enough to rise out of the pit (idle until 6 AM)
    top = z + 3.3
    for name, x in (("gw", 0.75), ("ge", 4.05)):   # tall side frames, ribbed
        box(f"pframe_{name}", (x, -4.35, z + 0.4), (x + 0.22, -1.55, top), c, M["pressiron"], bev=0.04)
        for j in range(5):
            box(f"prib_{name}{j}", (x - 0.03, -4.3 + j * 0.65, z + 0.5), (x + 0.25, -4.18 + j * 0.65, top - 0.1), c, M["iron"], bev=0.01)
    for k in range(14):   # two decks of inked and steel cylinders
        deck, j = divmod(k, 7)
        y = -4.05 + j * 0.38; zz = z + 1.35 + deck * 1.2 + (0.18 if j % 2 else 0)
        r = 0.2 if j % 2 else 0.16
        cy = kit.cylinder(f"pcyl{k}", r, 3.1, c, M["black" if (j + deck) % 3 else "steel" if "steel" in M else "iron"], segments=20)
        cy.location, cy.rotation_euler = (0.85, y, zz), (0, math.radians(90), 0)
    for k, (y, zz, r) in enumerate(((-3.9, 1.6, 0.6), (-2.4, 2.5, 0.5), (-3.1, 3.0, 0.3))):   # big gear train on the east frame
        g = kit.cylinder(f"pgear{k}", r, 0.1, c, M["pressiron"], segments=30)
        g.location, g.rotation_euler = (4.3, y, z + zz), (0, math.radians(90), 0)
        hub = kit.cylinder(f"pgearhub{k}", r * 0.25, 0.14, c, M["brass"], segments=16)
        hub.location, hub.rotation_euler = (4.38, y, z + zz), (0, math.radians(90), 0)
    for k, zz in enumerate((1.2, 2.4)):   # the paper web snaking through both decks
        w = kit.box(f"pweb{k}", (3.0, 1.9, 0.012), c, M["paperpage"])
        w.location, w.rotation_euler = (2.4, -2.95, z + zz + 0.45), (math.radians(-14 if k else 12), 0, 0)
    box("pfolder", (1.6, -1.55, z), (3.3, -1.1, z + 1.6), c, M["pressiron"], bev=0.04)   # the folder, where papers come out
    box("pfolder_chute", (1.9, -1.2, z + 1.0), (3.0, -1.05, z + 1.15), c, M["paperpage"], bev=0.005)
    for k in range(4):   # stacked fresh papers at the delivery
        box(f"pstack{k}", (2.0 + k * 0.28, -1.0, z), (2.24 + k * 0.28, -0.85, z + 0.25 + 0.06 * k), c, M["newsprint"], bev=0.005)
    # bundles, rolls, a workbench with tools, a fire extinguisher
    for k, (x, y, h) in enumerate(((4.2, -3.7, 0.6), (4.2, -1.6, 0.5))):
        box(f"bundle{k}", (x - 0.3, y - 0.25, z), (x + 0.3, y + 0.25, z + h), c, M["newsprint"], bev=0.01)
    for k, (x, y) in enumerate(((4.2, -3.0), (4.2, -2.4))):
        kit.cylinder(f"proll{k}", 0.22, 0.6, c, M["paperpage"], segments=16).location = (x, y, z)
    kit.cylinder("extinguisher", 0.08, 0.5, c, M["red"], segments=10).location = (PIT_X1 - 0.25, -1.3, z)
    S.pendant("pit_lamp", (2.6, -3.0, -0.1), c, M, e=420, cord=0.5, shade="iron")
    light("pit_stair_fill", (-0.1, -4.4, z + 2.3), 260, (1.0, 0.75, 0.45), 0.8)
    light("pit_fill", (2.6, -3.6, z + 1.4), 160, (1.0, 0.75, 0.45), 1.0)


def composing(c, M):
    """Linotype machines in the composing room behind a glass partition, east of the pit; and a glazed screen over the pit"""
    M["office_glass"] = S.glass("N2_part_glass", (0.5, 0.45, 0.3), 0.18, 0.25)
    for k, x in enumerate((5.25, 6.35)):
        y0 = -4.35
        box(f"lino_base{k}", (x - 0.45, y0, 0), (x + 0.45, y0 + 0.8, 1.0), c, M["pressiron"], bev=0.03)
        kb = kit.box(f"lino_keys{k}", (0.85, 0.42, 0.08), c, M["black"])
        kb.location, kb.rotation_euler = (x, y0 + 1.0, 0.98), (math.radians(-28), 0, 0)
        for j in range(12):
            box(f"lino_key{k}_{j}", (x - 0.38 + j * 0.065, y0 + 0.88, 1.02), (x - 0.34 + j * 0.065, y0 + 1.1, 1.05), c, M["paperpage"], bev=0)
        mg = kit.box(f"lino_mag{k}", (0.8, 0.1, 1.05), c, M["pressiron"])
        mg.location, mg.rotation_euler = (x, y0 + 0.45, 1.55), (math.radians(-22), 0, 0)
        box(f"lino_top{k}", (x - 0.38, y0 + 0.12, 2.0), (x + 0.38, y0 + 0.5, 2.15), c, M["iron"], bev=0.02)
        kit.cylinder(f"lino_pot{k}", 0.16, 0.32, c, M["brass"], segments=14).location = (x + 0.32, y0 + 0.2, 1.0)
        box(f"lino_copy{k}", (x - 0.25, y0 + 0.55, 1.35), (x + 0.12, y0 + 0.6, 1.62), c, M["paperpage"], bev=0)
        kit.cylinder(f"lino_stool{k}", 0.17, 0.55, c, M["wood_dark"], segments=12).location = (x, y0 + 1.4, 0)
        light(f"lino_lamp{k}", (x - 0.1, y0 + 0.9, 1.9), 60, (1.0, 0.8, 0.5), 0.08)
    # the composing-room partition: timber frame, half wall, glass
    for k, x in enumerate((4.75, 5.8, 6.85)):
        box(f"cpart_post{k}", (x - 0.05, -2.5, 0), (x + 0.05, -2.4, 2.6), c, M["wood_dark"], bev=0.01)
    box("cpart_half", (4.7, -2.5, 0), (5.8, -2.4, 0.9), c, M["wood_dark"], bev=0.01)
    box("cpart_glass", (4.75, -2.47, 0.9), (5.8, -2.43, 2.5), c, M["office_glass"] if "office_glass" in M else M["night_glass"], bev=0)
    box("cpart_head", (4.7, -2.53, 2.5), (6.9, -2.37, 2.62), c, M["wood_dark"], bev=0.01)
    # a glazed screen along the pit's north rail: the pressroom behind glass
    for k in range(5):
        x = ST_X1 + k * (PIT_X1 - ST_X1) / 4
        box(f"pscreen_post{k}", (x - 0.04, PIT_Y1 + 0.02, 0.95), (x + 0.04, PIT_Y1 + 0.1, 2.4), c, M["wood_dark"], bev=0.005)
    box("pscreen_glass", (ST_X1, PIT_Y1 + 0.04, 0.95), (PIT_X1, PIT_Y1 + 0.07, 2.35), c, M["office_glass"] if "office_glass" in M else M["night_glass"], bev=0)
    box("pscreen_head", (ST_X1 - 0.05, PIT_Y1, 2.35), (PIT_X1 + 0.05, PIT_Y1 + 0.12, 2.45), c, M["wood_dark"], bev=0.005)


def desks(c, M):
    def desk(name, x0, y0, x1, y1, h=0.76):
        box(name, (x0, y0, h - 0.05), (x1, y1, h), c, M["wood_dark"], bev=0.01)
        box(name + "_ped", (x0, y0, 0), (x0 + 0.45, y1, h - 0.05), c, M["wood_dark"], bev=0.01)
        box(name + "_ped2", (x1 - 0.45, y0, 0), (x1, y1, h - 0.05), c, M["wood_dark"], bev=0.01)

    def typewriter(name, x, y, h=0.76):
        box(name, (x - 0.2, y - 0.15, h), (x + 0.2, y + 0.15, h + 0.12), c, M["black"], bev=0.02)
        box(name + "_roll", (x - 0.24, y + 0.08, h + 0.12), (x + 0.24, y + 0.16, h + 0.2), c, M["black"], bev=0.02)

    def green_lamp(name, x, y, h=0.76, e=50):
        kit.cylinder(name + "_post", 0.02, 0.3, c, M["brass"]).location = (x, y, h)
        kit.cylinder(name + "_shade", 0.16, 0.1, c, M["green"], segments=16, radius_top=0.05).location = (x, y, h + 0.3)
        kit.blob(name + "_bulb", 0.05, (1, 1, 1), c, M["glass_warm"]).location = (x, y, h + 0.29)
        light(name + "_l", (x, y - 0.1, h + 0.25), e, (1.0, 0.8, 0.5), 0.08)

    for k, (x, y) in enumerate(((-5.9, -3.0), (-3.2, -3.0), (-5.9, -0.8), (-3.2, -0.8))):
        desk(f"rdesk{k}", x, y, x + 1.5, y + 0.8)
        typewriter(f"type{k}", x + 0.9, y + 0.4)
        box(f"rchair{k}", (x + 0.6, y - 0.6, 0), (x + 1.1, y - 0.1, 0.45), c, M["wood"], bev=0.02)
        box(f"paperpile{k}", (x + 0.15, y + 0.2, 0.76), (x + 0.5, y + 0.6, 0.79 + 0.03 * k), c, M["paperpage"], bev=0)
        green_lamp(f"rlamp{k}", x + 0.3, y + 0.65)
        kit.cylinder(f"bin{k}", 0.15, 0.35, c, M["iron"], segments=10).location = (x + 1.75, y + 0.2, 0)
    for k, (x, y, r) in enumerate(((-4.0, -1.8, 20), (-1.3, -2.3, -30), (-4.0, 0.4, 70), (0.0, 1.4, 10), (-1.9, -4.2, 40))):
        p = kit.box(f"floorpaper{k}", (0.22, 0.3, 0.004), c, M["paperpage"])
        p.location, p.rotation_euler = (x, y, 0.003), (0, 0, math.radians(r))
    # the night editor's desk
    desk("edesk", -2.6, 2.4, -0.4, 3.4)
    box("edesk_spike", (-2.3, 2.9, 0.76), (-2.27, 2.93, 1.0), c, M["iron"], bev=0)
    box("edesk_papers", (-1.2, 2.65, 0.76), (-0.6, 3.05, 0.78), c, M["paperpage"], bev=0)
    green_lamp("elamp", -1.9, 3.1, e=80)
    box("echair", (-1.9, 3.5, 0), (-1.3, 4.1, 0.5), c, M["leather"], bev=0.03)
    # the telegraph desk on the north wall
    desk("tdesk", 2.6, Y1 - 0.9, 5.4, Y1 - 0.1, 0.78)
    box("sounder", (4.0, Y1 - 0.6, 0.78), (4.3, Y1 - 0.4, 0.95), c, M["brass"], bev=0.01)
    box("key", (4.4, Y1 - 0.7, 0.78), (4.6, Y1 - 0.55, 0.84), c, M["brass"], bev=0.005)
    box("pigeonholes", (2.8, Y1 - 0.35, 0.78), (5.2, Y1 - 0.1, 1.9), c, M["wood_dark"], bev=0.01)
    for k in range(5):
        box(f"slot_paper{k}", (3.0 + k * 0.45, Y1 - 0.34, 1.0 + 0.25 * (k % 3)), (3.3 + k * 0.45, Y1 - 0.3, 1.12 + 0.25 * (k % 3)), c, M["paperpage"], bev=0)
    L.card("telegram", "pf_perkins_telegram", c, (3.3, Y1 - 0.55, 0.785), 0.4, wall="top", rot=0.1, emit=0.12)
    box("wire_spool", (2.7, Y1 - 0.75, 0.78), (2.95, Y1 - 0.5, 0.88), c, M["paperpage"], bev=0.02)
    green_lamp("tlamp", 5.0, Y1 - 0.6, 0.78, 70)
    # files, radiator, coat tree, clock, bookcase, bundles by the door
    for k, x in enumerate((5.8, 6.3)):
        box(f"files{k}", (x, Y1 - 0.6, 0), (x + 0.45, Y1 - 0.05, 1.4), c, M["green"], bev=0.01)
    S.radiator("radiator", -3.2, Y1 - 0.2, 1.2, c, M, along="x", m="iron")
    S.coat_tree("coats", -6.5, -4.2, c, M)
    dressing.prop("vintage_grandfather_clock_01", (0.9, Y1 - 0.3, 0.0), 0, c)
    for k, (x, y) in enumerate(((5.6, 0.4), (6.2, 0.5))):
        box(f"stack{k}", (x - 0.3, y - 0.22, 0), (x + 0.3, y + 0.22, 0.35 + 0.12 * k), c, M["newsprint"], bev=0.01)
    dressing.prop("wooden_crate_01", (6.3, -4.3, 0), 10, c, 0.9)
    kit.cylinder("ext_up", 0.08, 0.5, c, M["red"], segments=10).location = (1.2, Y1 - 0.2, 0)


def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("news_night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.015, 0.03, 0.045, 1)
    g.i(bg, "Strength").default_value = 0.7
    g.link(g.o(bg, "Background"), g.i(g.node("ShaderNodeOutputWorld"), "Surface"))
    c = kit.get_collection("News")
    for k, (x, y, e) in enumerate(((-3.6, -1.6, 300), (-1.0, 2.4, 260), (3.8, 2.6, 260), (5.6, -2.2, 220), (-5.4, 2.0, 200))):
        S.pendant(f"pend{k}", (x, y, HWALL), c, M, e=e, cord=0.8, shade="green" if k % 2 else "iron")
    for k, x in enumerate((-4.3, -0.3)):
        a = bpy.data.lights.new(f"rain{k}", "AREA")
        a.energy, a.color, a.size = 160, (0.35, 0.6, 0.85), 1.4
        o = bpy.data.objects.new(f"rain{k}", a)
        o.location, o.rotation_euler = (x, Y1 + 0.8, 2.6), (math.radians(-70), 0, 0)
        scene.collection.objects.link(o)
    S.light("teal_front", (0.0, Y0 - 3.0, 2.0), 400, (0.35, 0.6, 0.85), 5.0)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (X0 - 1, Y0 - 1, PIT_Z), (X1 + 2, Y1 + 1, 4.5), fx, kit.volume_mat("N2_haze", (0.85, 0.85, 0.8), 0.015, 0.5))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


def grow(arch):
    S.grow_room(GROW, arch)


def build():
    kit.reset_scene()
    M = mats()
    c = kit.get_collection("News")
    room(c, M)
    arch = set(bpy.data.objects)
    press(c, M)
    composing(c, M)
    desks(c, M)
    lighting(M)
    S.add_arch(arch, "cpart", "pscreen")
    grow(arch)
    S.exit_door("street_door", (X1 * GROW, -1.6 * GROW), c, M, span=(-Y1 * GROW + (-1.6 * GROW), (-1.6 * GROW) - Y0 * GROW))
    import room_finish
    room_finish.finish("newspaper_office", c, M, GROW)
    cam = S.big_cam(L.CAM, 23.5, rot_z=30, target=(0.2, 0.0, 0.6))
    kit.setup_render(64)
    street.grade()
    bpy.context.scene.view_settings.exposure = 0.8
    return cam


def points():
    """the press keeps its size and moves as one piece, so its four markers move with it"""
    p = S.grow_points(POINTS, GROW)
    q = S.grow_point((2.4, -2.95, -1.0), GROW)
    for k in ("press_a", "press_b", "press_web", "press_out"):
        p[k] = (POINTS[k][0] + q[0] - 2.4, POINTS[k][1] + q[1] + 2.95, POINTS[k][2])
    p["press_shift"] = (q[0] - 2.4, q[1] + 2.95, 0.0)
    return p


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", default="beauty,depth,walkmask")
    ap.add_argument("--samples", type=int, default=64)
    a = ap.parse_args(argv)
    t0 = time.time()
    cam = build()
    L.nav_floor(cam, "newspaper_office", points())
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    out = os.path.join(ROOT, "renders", "newspaper_office")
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
        pts = points()
        L.export_game(out, cam, "newspaper_office", pts)
    print(f"[done] {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
