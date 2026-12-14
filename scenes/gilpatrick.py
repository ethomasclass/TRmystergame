"""Hotel Gilpatrick street corner, Milwaukee, night, 1912 -- isometric blockout.

Run headless:
  blender -b -P BullMooseCase/scenes/gilpatrick.py -- [options]

Options (after the "--"):
  --out DIR          output folder (default BullMooseCase/renders/gilpatrick)
  --passes LIST      comma list of beauty,depth,walkmask (default: all three)
  --samples N        Eevee samples for the beauty pass (default 64)
  --res WxH          resolution (default 1920x1080)
  --save-blend PATH  also save the built scene as a .blend

Everything about the place lives in LOCATION below; the builders are in
blockout_kit.py, so a new location is a new data file plus the same calls.
"""

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blockout_kit as kit  # noqa: E402

ROOT = os.path.dirname(HERE)  # BullMooseCase/

# --------------------------------------------------------------------------
# Layout (metres).  The hotel block is the quadrant x < 0, y > 0.
# Street A runs along X (south of the hotel), street B along Y (east of it);
# they cross at x 3.5..15.5, y -15.5..-3.5.  Camera looks toward -X/+Y, so the
# hotel's -Y face (entrance) and +X face (side street) face the lens.
# --------------------------------------------------------------------------

LOCATION = {
    "name": "Gilpatrick",
    "seed": 1912,
    "beauty_view": "AgX",
    "palette": {
        # linear RGB.  kind "flat" = plain colour; brick / boards / cobbles /
        # flagstones / stone / wood = procedural painted materials
        "brick":       {"kind": "brick", "c1": (0.30, 0.07, 0.04), "c2": (0.22, 0.05, 0.03),
                        "mortar": (0.20, 0.17, 0.14)},
        "brick_dark":  {"kind": "brick", "c1": (0.16, 0.05, 0.035), "c2": (0.12, 0.04, 0.03),
                        "mortar": (0.14, 0.12, 0.10)},
        "clapboard":   {"kind": "boards", "c1": (0.20, 0.24, 0.20), "c2": (0.17, 0.21, 0.18)},
        "stone":       {"kind": "stone", "c1": (0.36, 0.34, 0.30), "c2": (0.31, 0.29, 0.26)},
        "sidewalk":    {"kind": "flagstones", "c1": (0.22, 0.21, 0.19), "c2": (0.16, 0.155, 0.145)},
        "curb":        {"kind": "stone", "c1": (0.30, 0.29, 0.27), "c2": (0.25, 0.24, 0.23)},
        "cobble":      {"kind": "cobbles", "c1": (0.045, 0.045, 0.05), "c2": (0.11, 0.10, 0.095),
                        "rough": 0.6},
        "lot":         {"rgb": (0.05, 0.045, 0.035)},
        "wood":        {"kind": "wood", "c1": (0.24, 0.13, 0.06), "c2": (0.19, 0.10, 0.045)},
        "wood_dark":   {"kind": "wood", "c1": (0.11, 0.06, 0.03), "c2": (0.08, 0.045, 0.025)},
        "wood_paint":  {"kind": "boards", "c1": (0.05, 0.12, 0.08), "c2": (0.045, 0.10, 0.07),
                        "w": 2.0, "h": 0.12},
        "window_lit":  {"rgb": (0.2, 0.12, 0.05), "emit": (1.0, 0.42, 0.1), "emit_strength": 1.6},
        "window_dark": {"rgb": (0.01, 0.014, 0.03), "rough": 0.15},
        "door":        {"rgb": (0.1, 0.05, 0.02), "emit": (1.0, 0.42, 0.1), "emit_strength": 1.2},
        "door_shut":   {"rgb": (0.06, 0.03, 0.015)},
        "awning_a":    {"rgb": (0.32, 0.02, 0.02)},
        "awning_b":    {"rgb": (0.62, 0.55, 0.40)},
        "sign":        {"rgb": (0.012, 0.03, 0.02)},
        "sign_text":   {"rgb": (0.6, 0.4, 0.1), "emit": (1.0, 0.62, 0.2), "emit_strength": 2.5,
                        "rough": 0.3},
        "iron":        {"rgb": (0.015, 0.015, 0.016), "rough": 0.5},
        "iron_light":  {"rgb": (0.045, 0.045, 0.05), "rough": 0.6},
        "lantern":     {"kind": "emit", "rgb": (1.0, 0.5, 0.16), "strength": 4.0},
        "car_body":    {"rgb": (0.015, 0.035, 0.02), "rough": 0.35},
        "car_trim":    {"rgb": (0.55, 0.37, 0.08), "rough": 0.35},
        "car_seat":    {"rgb": (0.06, 0.018, 0.01), "rough": 0.55},
        "car_glass":   {"rgb": (0.08, 0.1, 0.13), "rough": 0.05},
        "tyre":        {"rgb": (0.02, 0.02, 0.02), "rough": 0.9},
        "burlap":      {"rgb": (0.33, 0.25, 0.14), "rough": 0.95},
        "paper":       {"rgb": (0.55, 0.53, 0.46)},
        "poster":      {"rgb": (0.50, 0.33, 0.13)},
        "leather":     {"rgb": (0.20, 0.08, 0.03), "rough": 0.5},
        "leather_dark": {"rgb": (0.05, 0.025, 0.012), "rough": 0.5},
        "bush":        {"rgb": (0.025, 0.07, 0.025)},
        "board":       {"rgb": (0.02, 0.025, 0.02)},
        "water":       {"rgb": (0.025, 0.027, 0.035), "rough": 0.06},
        "hydrant":     {"rgb": (0.22, 0.03, 0.02), "rough": 0.5},
        "steel":       {"rgb": (0.45, 0.46, 0.48), "rough": 0.25},
        "fog":         {"kind": "volume", "rgb": (0.75, 0.8, 1.0), "density": 0.14, "anisotropy": 0.35},
    },
    "ground": {
        "street_extent": ((-45, -45), (45, 45)),
        "curb_h": 0.18,
        "sidewalks": [
            # hotel block (NW)
            {"rect": ((-45, -3.5), (3.5, 0.0)), "curbs": ["-Y", "+X"]},
            {"rect": ((0.0, 0.0), (3.5, 45)), "curbs": ["+X"]},
            # SW block
            {"rect": ((-45, -19.0), (3.5, -15.5)), "curbs": ["+Y", "+X"]},
            {"rect": ((0.0, -45), (3.5, -19.0)), "curbs": ["+X"]},
            # SE block
            {"rect": ((15.5, -19.0), (45, -15.5)), "curbs": ["+Y", "-X"]},
            {"rect": ((15.5, -45), (19.0, -19.0)), "curbs": ["-X"]},
            # NE block
            {"rect": ((15.5, -3.5), (45, 0.0)), "curbs": ["-Y", "-X"]},
            {"rect": ((15.5, 0.0), (19.0, 45)), "curbs": ["-X"]},
        ],
        "blocks": [
            ((-45, 0.0), (0.0, 45)),
            ((-45, -45), (0.0, -19.0)),
            ((19.0, -45), (45, -19.0)),
            ((19.0, 0.0), (45, 45)),
        ],
    },
    "buildings": [
        {
            "name": "HotelGilpatrick",
            "origin": (-18.0, 0.0), "size": (18.0, 14.0, 19.5),
            "floors": 5, "wall": "brick", "trim": "stone",
            "windows": {
                "-Y": {"cols": 6, "margin": 1.5, "w": 1.1, "h": 1.9, "h0": 2.4,
                       "sill": 1.0, "lit": 0.4, "skip": [(0, 2), (0, 3)]},
                "+X": {"cols": 5, "margin": 1.5, "w": 1.1, "h": 1.9, "h0": 2.4,
                       "sill": 1.0, "lit": 0.4},
            },
            "doors": [{"face": "-Y", "u": 9.0, "w": 2.4, "h": 3.2, "mat": "door"}],
            "awnings": [{"face": "-Y", "u": 9.0, "w": 3.6, "z": 3.75, "proj": 2.1,
                         "slope": 22, "stripes": 9}],
            "sign": {"face": "-Y", "u": 9.0, "z": 4.3, "w": 5.0, "h": 0.6,
                     "text": "HOTEL GILPATRICK", "text_size": 0.4},
            "pilasters": [{"face": "-Y", "u": 7.45, "h": 3.3}, {"face": "-Y", "u": 10.55, "h": 3.3}],
            "sconces": [{"face": "-Y", "u": 6.7, "z": 2.6, "power": 45}, {"face": "-Y", "u": 11.3, "z": 2.6, "power": 45}],
            "cornice": {"overhang": 0.7, "height": 0.8},
        },
        {
            "name": "Rowhouse_W",
            "origin": (-30.0, 0.0), "size": (11.6, 12.0, 11.0),
            "floors": 3, "wall": "brick_dark", "trim": "stone",
            "windows": {"-Y": {"cols": 3, "margin": 2.0, "w": 1.2, "h": 1.8, "lit": 0.3}},
            "doors": [{"face": "-Y", "u": 5.8, "w": 1.4, "h": 2.6, "arched": False,
                       "mat": "door_shut", "depth": 0.4}],
            "cornice": {"overhang": 0.45, "height": 0.5},
        },
        {
            "name": "Store_N",
            "origin": (-12.0, 14.5), "size": (12.0, 10.0, 9.0),
            "floors": 2, "wall": "brick_dark", "trim": "stone",
            "windows": {"+X": {"cols": 3, "margin": 1.8, "w": 1.6, "h": 2.0, "h0": 2.6,
                               "arched": False, "lit": 0.3}},
            "cornice": {"overhang": 0.4, "height": 0.45},
        },
        {
            "name": "Saloon_E",
            "origin": (19.2, 1.0), "size": (12.0, 12.0, 8.0),
            "floors": 2, "wall": "clapboard", "trim": "stone", "bands": False,
            "windows": {"-Y": {"cols": 3, "margin": 2.0, "w": 1.3, "h": 1.8, "arched": False,
                               "lit": 0.5}},
            "cornice": {"overhang": 0.35, "height": 0.4},
        },
    ],
    "lamp": {"height": 3.6, "power": 260.0, "kelvin": 2700, "base_z": 0.18},
    "lamps": [(-14.0, -3.0), (-3.0, -3.0), (3.0, -3.0), (3.0, 10.0), (16.0, -16.0), (-25.0, -3.0)],
    "cars": [{"pos": (-5.0, -5.0), "heading": 180}],
    "props": [
        # story: the steel spectacle case on the sidewalk by the car
        {"kind": "spectacle_case", "pos": (-4.6, -2.7), "rot": 30},
        # hotel entrance: planters, luggage just unloaded from the car
        {"kind": "planter", "pos": (-11.3, -0.55), "rot": 0},
        {"kind": "planter", "pos": (-6.7, -0.55), "rot": 0},
        {"kind": "trunk", "pos": (-6.0, -1.5), "rot": 12},
        {"kind": "trunk", "pos": (-5.9, -1.45), "z": 0.68, "rot": 5, "dims": (0.7, 0.42, 0.35)},
        {"kind": "trunk", "pos": (-5.2, -0.8), "rot": -30, "dims": (0.5, 0.25, 0.4), "mat": "leather_dark"},
        {"kind": "sandwich_board", "pos": (-12.6, -2.6), "rot": 15},
        # west of the entrance: bench, bin, crates and sacks by the side door
        {"kind": "bench", "pos": (-14.8, -0.45), "rot": 0},
        {"kind": "trash_can", "pos": (-13.2, -3.0)},
        {"kind": "crate", "pos": (-17.0, -0.8)},
        {"kind": "crate", "pos": (-16.1, -0.9), "rot": 8},
        {"kind": "crate", "pos": (-16.6, -0.85), "z": 0.88, "size": 0.6},
        {"kind": "sack", "pos": (-17.4, -1.7)},
        {"kind": "sack", "pos": (-16.9, -1.9), "rot": 70},
        {"kind": "barrel", "pos": (-18.0, -1.0)},
        {"kind": "trough", "pos": (-20.5, -3.0), "rot": 0},
        {"kind": "hitching_post", "pos": (-11.0, -3.0)},
        {"kind": "hitching_post", "pos": (-18.6, -3.1)},
        {"kind": "pole", "pos": (-22.0, -3.2), "rot": 0, "h": 9.5},
        # east, towards the corner
        {"kind": "newsstand", "pos": (-1.6, -0.9), "rot": 0},
        {"kind": "column", "pos": (1.7, 1.6), "rot": 0},
        {"kind": "hydrant", "pos": (2.9, -2.2)},
        {"kind": "barrel", "pos": (1.0, 4.0)},
        {"kind": "barrel", "pos": (1.1, 4.8)},
        {"kind": "barrel", "pos": (0.9, 6.8)},
        # street
        {"kind": "handcart", "pos": (-14.5, -5.2), "z": 0.0, "rot": 160},
        {"kind": "puddle", "pos": (-9.5, -8.0), "z": 0.002, "size": 2.2},
        {"kind": "puddle", "pos": (-2.5, -9.5), "z": 0.002, "size": 1.6},
        {"kind": "puddle", "pos": (-15.0, -10.5), "z": 0.002, "size": 2.6},
        {"kind": "puddle", "pos": (6.0, -6.5), "z": 0.002, "size": 1.8},
        {"kind": "manhole", "pos": (-7.5, -10.0), "z": 0.0},
        {"kind": "crate", "pos": (17.5, -17.6)},
        {"kind": "barrel", "pos": (18.4, -17.2)},
    ],
    # named world points other tools need in screen space (game prototype)
    "story_points": {
        "detective_start": (-9.0, -2.4, 0.18),
        "clue_case": (-4.6, -2.7, 0.2),
        "clue_newsstand": (-1.6, -1.45, 1.1),
        "npc_bystander": (-13.4, -1.9, 0.18),
        "door": (-9.0, 0.0, 1.5),
    },
    "scatter": [
        {"kind": "paper", "rect": ((-22, -3.2), (3.0, -0.4)), "count": 14, "z": 0.181},
        {"kind": "paper", "rect": ((-22, -12), (8.0, -3.8)), "count": 10, "z": 0.003},
    ],
    "lighting": {
        "world_rgb": (0.006, 0.008, 0.02), "world_strength": 1.0,
        "moon_rgb": (0.55, 0.6, 1.0), "moon_strength": 0.6,
        "moon_rot": (55, 0, -60), "moon_angle": 1.5,
    },
    "fog": {"extent": ((-45, -45), (45, 45)), "height": 1.6},
    # "close" is the game view (about Stone of Madness scale); "wide" is the
    # whole corner, as in the first blockout.  Pick with --camera.
    "cameras": {
        "close": {"target": (-8.0, -2.5, 2.2), "rot_x": 60, "rot_z": 45,
                  "ortho_scale": 22.0, "distance": 80.0, "resolution": (1920, 1080)},
        "wide": {"target": (-4.0, -2.0, 8.0), "rot_x": 60, "rot_z": 45,
                 "ortho_scale": 56.0, "distance": 80.0, "resolution": (1920, 1080)},
    },
    "camera": None,  # filled from "cameras" at run time
    # leave None to measure from the scene; set to lock the depth range
    "depth_near": None,
    "depth_far": None,
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--passes", default="beauty,depth,walkmask")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", default=None)
    ap.add_argument("--save-blend", default=None)
    ap.add_argument("--camera", default="close", choices=sorted(LOCATION["cameras"]))
    ap.add_argument("--look", default="plain", choices=["plain", "npr", "npr3"],
                    help="npr = painted look (npr_look.py); renders beauty into .../npr/")
    return ap.parse_args(argv)


def main():
    import bpy

    args = parse_args()
    LOCATION["camera"] = dict(LOCATION["cameras"][args.camera])
    if args.res:
        w, h = (int(v) for v in args.res.lower().split("x"))
        LOCATION["camera"]["resolution"] = (w, h)
    t0 = time.time()
    cam = kit.build_location(LOCATION)
    if args.look in ("npr", "npr3"):
        import npr_look
        npr_look.apply(LOCATION, preset="v3" if args.look == "npr3" else "v2")
    print(f"[build] {LOCATION['name']}  {time.time() - t0:.1f}s  engine={kit.pick_engine()}")
    if args.save_blend:
        os.makedirs(os.path.dirname(os.path.abspath(args.save_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
    out = args.out or os.path.join(ROOT, "renders", "gilpatrick",
                                   "" if args.camera == "close" else args.camera,
                                   args.look if args.look != "plain" else "")
    if args.look != "plain" and args.passes == "beauty,depth,walkmask":
        args.passes = "beauty"  # depth / walkmask are the same as the plain look's
    times = kit.render_passes(LOCATION, cam, os.path.abspath(out),
                              passes=args.passes.split(","), samples=args.samples)
    print("[done] " + "  ".join(f"{k}={v:.1f}s" for k, v in times.items()))


if __name__ == "__main__":
    main()
