"""The Pfister Hotel, Milwaukee, late on Oct 14, 1912: the lobby lounge where Morgan and Taft wait.

The Pfister opened in 1893 at Jefferson and Wisconsin, a Romanesque Revival hotel known as the
"Grand Hotel of the West": a marble lobby, a grand stair, columns, painted allegorical ceilings
and a collection of Victorian paintings in gilt frames. The camera looks down, so the painted
ceiling cannot be seen; the paintings, the marble and the stair carry the room. Having Morgan and
Taft here that night is the game's deliberate fiction (flagged on the end card).

  blender -b -P BullMooseCase/scenes/pfister_hotel.py -- [--scale 50]
Writes renders/pfister_hotel/ and prototype/assets/pfister_hotel/.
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
from mathutils import Matrix  # noqa: E402
from gilpatrick_lobby import kit, pa, dressing, street, G, ROOT, X0, X1, Y0, Y1, HWALL  # noqa: E402

Y1 = 6.2         # this court is deeper than the others: room for a real double stair and a gallery to walk on
GROW = 1.18   # Ellis: "slightly bigger scale": the room is built at the lobby's size, then grown ~25% in floor area
POINTS = {
    "lobby_start": (6.1, -2.6, 0.0),
    "lobby_exit": (6.95, -2.6, 0.0),
    "clerk": (-4.4, 1.5, 0.0),            # J. P. Morgan, by the fireplace
    "taft": (3.2, 2.9, 0.0),              # President Taft, behind his sofa
    "taft_stand": (3.57, 1.06, 0.0),
    "register_stand": (-3.4, 0.2, 0.0),   # where you stand to talk to Morgan
    "egg": (-0.3, -2.35, 0.52), "egg_stand": (-0.3, -1.5, 0.0),
    "clue_menu": (2.0, -0.6, 0.73),       # banquet program on the side table
    "menu_stand": (1.6, -1.4, 0.0),
    "clue_cert": (-2.9, -2.6, 0.52),      # Morgan's share certificate, on a low table in front of his fireside group
    "cert_stand": (-2.3, -3.4, 0.0),
    "kitchen_door": (0.0, 0.0, 0.0),
    "stairs": (0.0, 0.6, 0.0),
}


GZ = 3.0          # gallery floor height
GY = 4.6          # north gallery front edge
AY0 = 3.3         # front edge of the landing and of the two arms of the stair (they run in front of the gallery)
GX = 5.6          # side galleries inside x = +-GX


def mats():
    M = L.mats()
    M.update({
        "floor": S.checker("PF2_marble", 0.9, a=(0.74, 0.71, 0.65), b=(0.64, 0.61, 0.55), rough=0.22, wear=0.2),
        "inlay": S.checker("PF2_inlay", 0.3, a=(0.5, 0.2, 0.12), b=(0.08, 0.07, 0.06), rough=0.25, wear=0.1),
        "wallm": S.plaster("PF2_wall", (0.5, 0.46, 0.38), (0.68, 0.64, 0.55), (0.82, 0.78, 0.68), patch=0.68, crack=0.6),
        "marble": S.checker("PF2_white", 50.0, a=(0.72, 0.7, 0.65), b=(0.72, 0.7, 0.65), rough=0.3, wear=0.15),
        "velvet": pa.painted("PF2_velvet", (0.22, 0.03, 0.025), (0.45, 0.07, 0.05), (0.65, 0.16, 0.1), scale=3.0, grime=0.5, top=0.4),
        "rail_red": pa.painted("PF2_rail_red", (0.12, 0.015, 0.015), (0.26, 0.04, 0.035), (0.38, 0.09, 0.06), stretch=(1, 1, 6)),
        "gilt": kit.flat_mat("P_gilt", (0.6, 0.42, 0.13), rough=0.3),
        "fire": kit.emission_mat("P_fire", (1.0, 0.45, 0.12), 6.0),
        "glass_warm": kit.emission_mat("PF2_glass_warm", (1.0, 0.85, 0.6), 4.0),
        "brick": S.brick("PF2_brick", soot=0.6, tint=(0.55, 0.36, 0.3)),
        "planks": S.planks("PF2_joists"),
        "rug_a": S.rug("PF2_rug_a"), "rug_b": S.rug("PF2_rug_b", field=(0.25, 0.06, 0.04), border=(0.04, 0.05, 0.1)),
        "rug_c": S.rug("PF2_rug_c", field=(0.18, 0.03, 0.04)), "rug_d": S.rug("PF2_rug_d", field=(0.22, 0.08, 0.04)),
    })
    return M


def box(name, lo, hi, c, m, walk=False, bev=0.01):
    return L.box(name, lo, hi, c, m, walk=walk, bev=bev)


def light(name, loc, e, col, size=0.15):
    return S.light(name, loc, e, col, size)


def room(c, M):
    box("floor", (X0, Y0, -0.2), (X1, Y1, 0.0), c, M["floor"], walk=True, bev=0)
    for k, (lo, hi) in enumerate((((-4.6, -4.2), (4.6, -4.0)), ((-4.6, 2.6), (4.6, 2.8)), ((-4.8, -4.2), (-4.6, 2.8)), ((4.6, -4.2), (4.8, 2.8)))):
        box(f"inlay{k}", (*lo, 0.0), (*hi, 0.004), c, M["inlay"], walk=True, bev=0)
    # back wall: dark panelled lower storey with tall arched windows, veined plaster above the gallery
    box("wall_n", (X0 - 0.3, Y1, 0), (X1 + 0.3, Y1 + 0.3, HWALL + 0.8), c, M["wallm"], bev=0)
    box("wall_w", (X0 - 0.3, Y0 + 0.6, 0), (X0, Y1, HWALL + 0.8), c, M["wallm"], bev=0)
    box("wains_n", (X0, Y1 - 0.08, 0), (X1, Y1, GZ - 0.3), c, M["panel"], bev=0)
    box("wains_w", (X0, Y0 + 0.6, 0), (X0 + 0.08, Y1, 1.2), c, M["panel"], bev=0)
    for k, x in enumerate((-3.6, 3.6)):
        box(f"win{k}", (x - 0.55, Y1 - 0.1, 0.5), (x + 0.55, Y1 - 0.09, 2.4), c, M["night_glass"], bev=0)
        arch = kit.cylinder(f"win_arch{k}", 0.55, 0.02, c, M["night_glass"], segments=20)
        arch.rotation_euler, arch.location = (math.radians(90), 0, 0), (x, Y1 - 0.09, 2.4)
        for j in range(1, 3):
            box(f"winm{k}{j}", (x - 0.55 + j * 0.37, Y1 - 0.12, 0.5), (x - 0.52 + j * 0.37, Y1 - 0.1, 2.9), c, M["gilt"], bev=0)
    for k, x in enumerate((-4.8, 0.0, 4.8)):    # upper storey arched windows behind the gallery
        box(f"uwin{k}", (x - 0.42, Y1 - 0.02, GZ + 0.35), (x + 0.42, Y1 - 0.01, GZ + 0.95), c, M["night_glass"], bev=0)
        a = kit.cylinder(f"uwin_arch{k}", 0.42, 0.02, c, M["night_glass"], segments=20)
        a.rotation_euler, a.location = (math.radians(90), 0, 0), (x, Y1 - 0.01, GZ + 0.95)
    # broken cut edges: brick piers at the front corners, floor joists showing under the torn front strip
    for k, (x0, x1) in enumerate(((X0 - 0.3, X0 + 0.9), (X1 - 0.9, X1 + 0.3))):
        box(f"pier{k}", (x0, Y0 - 0.3, -0.8), (x1, Y0 + 0.3, 1.4 - 0.5 * k), c, M["brick"], bev=0.01)
    box("front_sill", (X0, Y0 - 0.35, -0.8), (X1, Y0, -0.02), c, M["brick"], bev=0.01)
    for j in range(9):
        x = -3.6 + j * 0.9
        box(f"joist{j}", (x, Y0 - 0.32, -0.3), (x + 0.12, Y0, -0.05), c, M["planks"], bev=0.005)


COLS = ((-GX, -1.2), (GX, -1.2), (-GX, GY + 0.1), (GX, GY + 0.1), (-1.9, GY + 0.35), (1.9, GY + 0.35))


def gallery(c, M):
    """the U-shaped gallery on columns, gilt fascia, cream balusters with a red top rail"""
    for name, lo, hi in (("n", (X0, GY, GZ - 0.3), (X1, Y1, GZ)), ("w", (X0, -1.2, GZ - 0.3), (-GX, GY, GZ)), ("e", (GX, -1.2, GZ - 0.3), (X1, GY, GZ))):
        box(f"gal_{name}", lo, hi, c, M["wood_dark"], bev=0.01)
        box(f"gal_{name}_rug", (lo[0], lo[1], GZ), (hi[0], hi[1], GZ + 0.01), c, M["rail_red"], bev=0)
    for name, lo, hi in (("n", (-GX, GY - 0.08, GZ - 0.45), (GX, GY + 0.04, GZ)), ("w", (-GX - 0.04, -1.2, GZ - 0.45), (-GX + 0.08, GY, GZ)),
                         ("e", (GX - 0.08, -1.2, GZ - 0.45), (GX + 0.04, GY, GZ)), ("ws", (X0, -1.28, GZ - 0.45), (-GX, -1.16, GZ)),
                         ("es", (GX, -1.28, GZ - 0.45), (X1, -1.16, GZ))):
        box(f"fascia_{name}", lo, hi, c, M["gilt"], bev=0.01)
    for name, a, b in (("n1", (-4.7, GY), (-1.45, GY)), ("n3", (-1.45, GY), (1.45, GY)), ("n2", (1.45, GY), (4.7, GY)), ("w", (-GX, -1.2), (-GX, AY0)), ("e", (GX, -1.2), (GX, AY0)),
                       ("ws", (X0 + 0.1, -1.2), (-GX, -1.2)), ("es", (GX, -1.2), (X1 - 0.1, -1.2))):
        S.balustrade(f"bal_{name}", a, b, GZ, c, M, h=0.9, rail="rail_red", post="marble")
    for k, (x, y) in enumerate(COLS):
        kit.cylinder(f"col{k}", 0.3, GZ - 0.75, c, M["marble"], segments=24).location = (x, y, 0.35)
        box(f"colbase{k}", (x - 0.42, y - 0.42, 0), (x + 0.42, y + 0.42, 0.35), c, M["marble"], bev=0.03)
        kit.cylinder(f"colcap{k}", 0.3, 0.4, c, M["gilt"], segments=24, radius_top=0.46).location = (x, y, GZ - 0.4)
        kit.cylinder(f"colup{k}", 0.26, 1.6, c, M["marble"], segments=24).location = (x, y, GZ + 0.9)
        kit.cylinder(f"colupcap{k}", 0.26, 0.35, c, M["gilt"], segments=24, radius_top=0.4).location = (x, y, GZ + 2.5)


def grand_stair(c, M):
    """a central flight to a landing, then two arms up to the gallery"""
    for k in range(7):
        y = AY0 - (7 - k) * 0.32
        box(f"st_c{k}", (-1.3 + 0.03 * k, y, 0), (1.3 - 0.03 * k, y + 0.34, (k + 1) * 0.2), c, M["marble"], bev=0.01)
    box("st_land", (-1.4, AY0, 0), (1.4, GY - 0.05, 1.4), c, M["marble"], bev=0.01)
    box("st_land_rug", (-1.2, AY0 + 0.06, 1.4), (1.2, GY - 0.1, 1.41), c, M["rail_red"], bev=0)
    for side in (-1, 1):
        for k in range(8):
            x0 = side * (1.4 + k * 0.42)
            box(f"st_arm{side}_{k}", (min(x0, x0 + side * 0.44), AY0, 0), (max(x0, x0 + side * 0.44), GY - 0.05, 1.4 + (k + 1) * 0.2), c, M["marble"], bev=0.01)
        a, b = sorted((side * 4.74, side * (GX + 0.1)))
        box(f"st_top{side}", (a, AY0, GZ - 0.25), (b, GY + 0.02, GZ), c, M["marble"], bev=0.01)      # the arm arrives level with the gallery
        for k in range(8):     # red runner up the arm
            x0 = side * (1.4 + k * 0.42)
            box(f"st_run{side}_{k}", (min(x0, x0 + side * 0.42), AY0 + 0.25, 1.4 + (k + 1) * 0.2), (max(x0, x0 + side * 0.42), GY - 0.3, 1.41 + (k + 1) * 0.2), c, M["rail_red"], bev=0)
        ry = AY0 + 0.05
        S.slope_rail(f"st_bal_arm{side}", (side * 1.36, ry, 1.4), (side * 4.76, ry, GZ), c, M, h=0.95, rail="rail_red", post="marble")
        S.slope_rail(f"st_bal_top{side}", (side * 4.76, ry, GZ), (side * GX, ry, GZ), c, M, h=0.95, rail="rail_red", post="marble", newels=(False, False))
        S.slope_rail(f"st_bal_c{side}", (side * 1.27, AY0 - 2.2, 0.2), (side * 1.27, ry, 1.4), c, M, h=0.95, rail="rail_red", post="marble")
        kit.blob(f"st_newel_lamp{side}", 0.12, (1, 1, 1.2), c, M["glass_warm"]).location = (side * 1.27, AY0 - 2.2, 1.32)
        light(f"st_newel_l{side}", (side * 1.27, AY0 - 2.45, 1.5), 50, (1.0, 0.8, 0.5), 0.05)


def fireplace_and_art(c, M):
    """the carved marble fireplace on the west wall, the hotel's paintings around the room"""
    x = X0
    box("hearth", (x, 0.6, 0), (x + 0.9, 2.8, 0.08), c, M["marble"], bev=0.01)
    box("mantel_l", (x, 0.7, 0), (x + 0.55, 1.15, 1.45), c, M["marble"], bev=0.02)
    box("mantel_r", (x, 2.25, 0), (x + 0.55, 2.7, 1.45), c, M["marble"], bev=0.02)
    box("mantel_shelf", (x, 0.55, 1.45), (x + 0.7, 2.85, 1.6), c, M["marble"], bev=0.02)
    box("overmantel", (x, 0.8, 1.6), (x + 0.2, 2.6, 2.8), c, M["marble"], bev=0.02)
    box("firebox", (x, 1.15, 0.08), (x + 0.15, 2.25, 1.0), c, M["iron"], bev=0)
    kit.blob("fire", 0.32, (0.5, 1.5, 0.6), c, M["fire"]).location = (x + 0.3, 1.7, 0.3)
    light("firelight", (x + 1.0, 1.7, 0.5), 220, (1.0, 0.5, 0.2), 0.3)
    dressing.prop("mantel_clock_01", (x + 0.35, 1.7, 1.6), 90, c, 1.4)
    L.card("canvas0", "pf_painting_lake", c, (x + 0.215, 1.7, 2.2), 1.3, wall="w", emit=0.08)
    box("frame0", (x + 0.2, 0.95, 1.65), (x + 0.21, 2.45, 2.75), c, M["gilt"], bev=0.01)
    for k, (img, xx, z, w) in enumerate((("pf_painting_brewer", -2.5, 3.95, 0.75), ("pf_painting_cattle", 2.5, 3.95, 1.1))):
        box(f"frame{k + 1}", (xx - w / 2 - 0.1, Y1 - 0.1, z - 0.55), (xx + w / 2 + 0.1, Y1 - 0.04, z + 0.55), c, M["gilt"], bev=0.02)
        L.card(f"canvas{k + 1}", img, c, (xx, Y1 - 0.105, z), w, emit=0.08)


def furniture(c, M):
    def chair(name, x, y, rot, sofa=False, tip=False):
        w = 1.7 if sofa else 0.8
        parts = [((-w / 2, -0.4, 0.12), (w / 2, 0.4, 0.48)), ((-w / 2, 0.25, 0.48), (w / 2, 0.42, 1.15 if not sofa else 1.0)),
                 ((-w / 2 - 0.08, -0.4, 0.12), (-w / 2 + 0.06, 0.42, 0.72)), ((w / 2 - 0.06, -0.4, 0.12), (w / 2 + 0.08, 0.42, 0.72))]
        if not sofa:   # wings
            parts += [((-w / 2 - 0.08, 0.1, 0.72), (-w / 2 + 0.06, 0.42, 1.12)), ((w / 2 - 0.06, 0.1, 0.72), (w / 2 + 0.08, 0.42, 1.12))]
        objs = [box(f"{name}_{i}", lo, hi, c, M["velvet"], bev=0.05) for i, (lo, hi) in enumerate(parts)]
        for sx in (-w / 2 + 0.05, w / 2 - 0.05):
            for sy in (-0.35, 0.35):
                objs.append(box(f"{name}_leg{sx}{sy}", (sx - 0.03, sy - 0.03, 0), (sx + 0.03, sy + 0.03, 0.12), c, M["gilt"], bev=0))
        R = Matrix.Rotation(math.radians(rot), 4, "Z")
        if tip:
            R = R @ Matrix.Rotation(math.radians(-80), 4, "X")
        for o in objs:
            o.data.transform(R)
            o.location = (x, y, 0.42 if tip else 0)

    def table(name, x, y, w=1.1, d=0.6, h=0.5):
        box(name, (x - w / 2, y - d / 2, h - 0.05), (x + w / 2, y + d / 2, h), c, M["wood_dark"], bev=0.02)
        for sx in (-w / 2 + 0.06, w / 2 - 0.06):
            for sy in (-d / 2 + 0.06, d / 2 - 0.06):
                box(f"{name}_l{sx}{sy}", (x + sx - 0.03, y + sy - 0.03, 0), (x + sx + 0.03, y + sy + 0.03, h - 0.05), c, M["wood_dark"], bev=0)

    def rug(name, lo, hi, m):
        box(name, (*lo, 0.0), (*hi, 0.012), c, M[m], walk=True, bev=0)

    # by the fireplace (Morgan): sofa, wing chair, rug
    rug("rug_fire", (-5.4, -0.4), (-2.6, 2.6), "rug_a")
    chair("sofa_fire", -2.9, 1.2, -90, sofa=True)
    chair("wing_fire", -4.6, -0.1, 152)
    table("tbl_fire", -3.9, 1.2, 0.6, 0.9)
    # centre group, front: sofa and chairs round a table with the telephone
    rug("rug_mid", (-1.6, -4.0), (1.8, -1.6), "rug_b")
    chair("sofa_mid", 0.1, -3.5, 180, sofa=True)
    chair("wing_mid_a", -1.3, -2.3, 85)
    chair("wing_mid_b", 1.5, -2.1, -75)
    table("tbl_mid", 0.1, -2.5)
    box("telephone", (0.4, -2.6, 0.5), (0.6, -2.4, 0.72), c, M["iron"], bev=0.02)
    # Taft's group on the east: sofa, chairs, the certificate table, a chair knocked over
    rug("rug_taft", (2.3, -0.4), (5.2, 2.4), "rug_c")
    chair("sofa_taft", 3.8, 2.0, 0, sofa=True)
    chair("wing_taft_a", 2.75, 0.95, 92)
    chair("wing_taft_b", 4.6, -0.6, 160, tip=True)
    table("tbl_taft", 3.8, 1.0)
    table("tbl_cert", -2.9, -2.6, 0.7, 0.6)
    L.card("certificate", "pf_stock_certificate", c, (-2.9, -2.6, 0.51), 0.42, wall="top", rot=-0.2, emit=0.12)
    # side table with the banquet program and a lamp, by the stair
    table("tbl_side", 2.0, -0.6, 0.6, 0.6, 0.72)
    L.card("program", "pf_banquet_program", c, (2.0, -0.6, 0.725), 0.26, wall="top", rot=0.3, emit=0.12)
    for k, (x, y, z) in enumerate(((-3.9, 1.6, 0.5), (2.2, -0.45, 0.72), (5.3, 2.6, 0.0))):
        if z:
            kit.cylinder(f"tlamp{k}", 0.03, 0.4, c, M["gilt"], segments=8).location = (x, y, z)
            kit.cylinder(f"tlamp_sh{k}", 0.2, 0.22, c, M["glass_warm"], segments=16, radius_top=0.1).location = (x, y, z + 0.4)
            light(f"tlamp_l{k}", (x, y - 0.15, z + 0.45), 60, (1.0, 0.75, 0.45), 0.08)
    # the front desk (curved counter), pigeonholes and luggage at the front-left
    for k in range(6):
        a = math.radians(-90 + k * 18)
        box(f"desk{k}", (-4.7 + 1.4 * math.cos(a) - 0.3, -3.2 + 1.4 * math.sin(a) - 0.3, 0), (-4.7 + 1.4 * math.cos(a) + 0.3, -3.2 + 1.4 * math.sin(a) + 0.3, 1.05), c, M["panel"], bev=0.02)
    box("pigeon", (X0 + 0.02, -4.2, 0.0), (X0 + 0.5, -2.4, 2.2), c, M["wood_dark"], bev=0.02)
    for r in range(4):
        for k in range(5):
            box(f"pg{r}{k}", (X0 + 0.48, -4.1 + k * 0.33, 1.0 + r * 0.28), (X0 + 0.5, -3.85 + k * 0.33, 1.2 + r * 0.28), c, M["iron"], bev=0)
    for k, (x, y, z, s) in enumerate(((-6.3, -4.5, 0, 0.6), (-6.2, -4.5, 0.36, 0.55), (-6.25, -4.5, 0.68, 0.45))):
        box(f"trunk{k}", (x - s / 2, y - 0.25, z), (x + s / 2, y + 0.25, z + 0.34), c, M["leather"], bev=0.03)
    kit.cylinder("spittoon_stand", 0.04, 0.9, c, M["gilt"], segments=8).location = (-1.8, -4.4, 0)
    kit.blob("spittoon_bowl", 0.16, (1, 1, 0.5), c, M["gilt"]).location = (-1.8, -4.4, 0.95)
    dressing.prop("ClassicConsole_01", (0.0, Y1 - 0.34, 0), 0, c, 1.0) if False else None
    dressing.prop("potted_plant_02", (-1.95, 2.75, 0), 30, c, 2.2)
    dressing.prop("potted_plant_02", (1.95, 2.75, 0), -40, c, 2.2)


def atrium(c, M):
    """the set piece: fluted columns with square gilt abacus caps, a coffered cornice along the back wall, and a raised
    drum over the centre bay with a great round skylight of leaded glass (moonlight falling through it into the court)"""
    for k, (x, y) in enumerate(COLS):
        for j in range(14):   # flutes
            a = 2 * math.pi * j / 14
            kit.cylinder(f"flute{k}_{j}", 0.028, GZ - 0.85, c, M["marble"], segments=6).location = (x + 0.29 * math.cos(a), y + 0.29 * math.sin(a), 0.4)
        box(f"abacus{k}", (x - 0.5, y - 0.5, GZ - 0.04), (x + 0.5, y + 0.5, GZ - 0.005), c, M["gilt"], bev=0.01)
        box(f"plinth{k}", (x - 0.48, y - 0.48, 0), (x + 0.48, y + 0.48, 0.12), c, M["inlay"], bev=0.01)
    # coffered cornice along the top of the back wall
    box("cornice", (X0, Y1 - 0.4, HWALL + 0.55), (X1, Y1, HWALL + 0.8), c, M["gilt"], bev=0.02)
    for j in range(int((X1 - X0) / 0.7)):
        x = X0 + 0.35 + j * 0.7
        box(f"dentil{j}", (x - 0.12, Y1 - 0.48, HWALL + 0.42), (x + 0.12, Y1 - 0.38, HWALL + 0.55), c, M["marble"], bev=0.005)
    # the drum and the great skylight
    box("drum", (-3.1, Y1, HWALL + 0.8), (3.1, Y1 + 0.3, HWALL + 2.55), c, M["wallm"], bev=0)
    box("drum_cap", (-3.25, Y1 - 0.15, HWALL + 2.55), (3.25, Y1 + 0.35, HWALL + 2.72), c, M["gilt"], bev=0.02)
    for sx in (-1, 1):
        box(f"drum_pil{sx}", (sx * 2.9 - 0.18, Y1 - 0.12, HWALL + 0.8), (sx * 2.9 + 0.18, Y1, HWALL + 2.55), c, M["marble"], bev=0.01)
    cz, R_ = HWALL + 1.62, 0.84
    ring = kit.cylinder("sky_ring", R_ + 0.14, 0.1, c, M["gilt"], segments=40)
    ring.rotation_euler, ring.location = (math.radians(90), 0, 0), (0, Y1 - 0.02, cz)
    glass = kit.cylinder("sky_glass", R_, 0.04, c, kit.emission_mat("PF_sky", (0.45, 0.7, 0.95), 2.2), segments=40)
    glass.rotation_euler, glass.location = (math.radians(90), 0, 0), (0, Y1 - 0.08, cz)
    hub = kit.cylinder("sky_hub", 0.25, 0.08, c, M["gilt"], segments=20)
    hub.rotation_euler, hub.location = (math.radians(90), 0, 0), (0, Y1 - 0.14, cz)
    for j in range(12):   # leading: spokes and a middle ring of amber panes
        a = math.pi * j / 6
        sp = kit.box(f"sky_spoke{j}", (0.05, 0.05, R_ * 2), c, M["gilt"])
        sp.location, sp.rotation_euler = (0, Y1 - 0.13, cz), (0, a, 0)
        pane = kit.cylinder(f"sky_amber{j}", 0.12, 0.03, c, kit.emission_mat("PF_amber", (1.0, 0.7, 0.35), 2.5), segments=12)
        pane.rotation_euler, pane.location = (math.radians(90), 0, 0), (0.5 * math.cos(a + math.pi / 12), Y1 - 0.11, cz + 0.5 * math.sin(a + math.pi / 12))
    sp = bpy.data.lights.new("sky_beam", "SPOT")
    sp.energy, sp.color, sp.spot_size, sp.spot_blend, sp.shadow_soft_size = 4000, (0.5, 0.72, 0.95), math.radians(22), 0.4, 0.3
    o = bpy.data.objects.new("sky_beam", sp)
    o.location, o.rotation_euler = (0, Y1 + 1.0, HWALL + 4.5), (math.radians(-38), 0, 0)
    bpy.context.scene.collection.objects.link(o)


def lighting(M):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("pfister_night")
    scene.world = world
    g = G(world)
    bg = g.node("ShaderNodeBackground")
    g.i(bg, "Color").default_value = (0.02, 0.04, 0.055, 1)
    g.i(bg, "Strength").default_value = 0.6
    g.link(g.o(bg, "Background"), g.i(g.node("ShaderNodeOutputWorld"), "Surface"))
    c = kit.get_collection("Pfister")
    # the great chandelier under the (cut-away) dome: the CC0 crystal fixture, big, with a second ring of lights
    dressing.prop("Chandelier_03", (0.0, -0.7, HWALL + 0.6), 0, c, 2.6)
    S.chandelier("chand_ring", (0.0, -0.7, HWALL + 0.6), c, M, e=900, arms=10, r=1.0, drop=1.6)
    for k, (loc, wall) in enumerate((((X0 + 0.06, -0.6, 2.0), "w"), ((X0 + 0.06, 3.2, 2.0), "w"), ((-2.4, Y1 - 0.12, 2.0), "n"),
                                      ((2.4, Y1 - 0.12, 2.0), "n"), ((-4.6, Y1 - 0.06, GZ + 1.1), "n"), ((4.6, Y1 - 0.06, GZ + 1.1), "n"))):
        S.sconce(f"sconce{k}", loc, c, M, e=70, wall=wall)
    for k, x in enumerate((-3.6, 3.6)):
        a = bpy.data.lights.new(f"moon{k}", "AREA")
        a.energy, a.color, a.size = 150, (0.35, 0.6, 0.85), 1.2
        o = bpy.data.objects.new(f"moon{k}", a)
        o.location, o.rotation_euler = (x, Y1 + 0.8, 2.0), (math.radians(-70), 0, 0)
        scene.collection.objects.link(o)
    light("front_warm", (0.0, -2.8, 3.2), 700, (1.0, 0.78, 0.5), 3.0)
    light("front_left", (-4.6, -3.0, 2.4), 250, (1.0, 0.8, 0.55), 1.0)
    light("front_right", (4.2, -1.6, 2.4), 220, (1.0, 0.8, 0.55), 1.0)
    S.light("front_teal", (0.0, Y0 - 3.0, 2.0), 400, (0.35, 0.6, 0.85), 5.0)
    fx = kit.get_collection("FX")
    fog = kit.box_minmax("haze", (X0 - 1, Y0 - 1, 0), (X1 + 2, Y1 + 1, 5.5), fx, kit.volume_mat("PF_haze", (0.9, 0.8, 0.65), 0.02, 0.5))
    fog["is_fog"] = True
    kit.safe_set(fog, "visible_shadow", False)


def grow(arch):
    S.grow_room(GROW, arch)


def build():
    kit.reset_scene()
    M = mats()
    c = kit.get_collection("Pfister")
    room(c, M)
    gallery(c, M)
    atrium(c, M)
    grand_stair(c, M)
    fireplace_and_art(c, M)
    arch = set(bpy.data.objects)
    furniture(c, M)
    lighting(M)
    grow(arch)
    S.exit_door("street_door", (X1 * GROW, -2.6 * GROW), c, M, w=1.9, h=2.6, double=True, low_mat="marble", span=((-2.6 - Y1) * GROW, (-2.6 - Y0) * GROW - 0.4))
    import room_finish
    room_finish.finish("pfister_hotel", c, M, GROW)
    cam = S.big_cam(L.CAM, 25.0, H=1280, rot_z=20, target=(0.0, 1.3, 2.3))
    kit.setup_render(64)
    street.grade()
    bpy.context.scene.view_settings.exposure = 0.75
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
    L.nav_floor(cam, "pfister_hotel", S.grow_points(POINTS, GROW))
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = a.samples
    scene.render.resolution_percentage = a.scale
    out = os.path.join(ROOT, "renders", "pfister_hotel")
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
        L.export_game(out, cam, "pfister_hotel", S.grow_points(POINTS, GROW))
    print(f"[done] {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
