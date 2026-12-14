"""Pose frames for a hand-painted 2D sprite sheet: the 3D character as flat clay with ink outline,
in the game's own camera, so Flow can paint over real poses at the real angle.
  BMC_STYLE=ink BMC_CHAR=detective blender -b -P sprite_template.py -- --out <dir> --anim walk --scale 3
Facings (game numbering): 6 S, 5 SW, 4 W, 3 NW, 2 N. E, NE and SE are mirrors of W, NW and SW."""
import argparse, math, os, sys
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import template_sheet as ts  # noqa: E402
import paint_template as pt  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[argv.index("--out") + 1]; os.makedirs(out, exist_ok=True)
anim = argv[argv.index("--anim") + 1]; SC = int(argv[argv.index("--scale") + 1])
DIRS = [int(v) for v in os.environ.get("BMC_DIRS", "6,5,4,3,2").split(",")]
body, rig, nb = ts.setup(SC, painted=pt.clay)
sc = bpy.context.scene
# a notebook big enough to read at game size, lying open on the palm (try other offsets with BMC_NB="x,y,z")
nb.scale = (1.7, 1.45, 1.4)
nb.location = tuple(float(v) for v in os.environ.get("BMC_NB", "-0.085,-0.02,0").split(","))
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 0.47 * SC
fs = bpy.context.view_layer.freestyle_settings
fs.crease_angle = math.radians(128)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new("guides")
ls.select_silhouette, ls.select_border, ls.select_crease = False, True, True
ls.linestyle.color = (0.011, 0.010, 0.018); ls.linestyle.thickness = 0.47 * SC
# roomier frame than the game's 208 so no foot is cropped: game_px = px / SC - (16, 12)
ts.FRAME = 240
_cam = ts.cs.setup_sprite_camera
ts.cs.setup_sprite_camera = lambda v, fp, an: _cam(v, fp, (an[0], an[1] - 20 * SC))
for d in DIRS:
    ts.run(argparse.Namespace(scale=SC, out=out, anims=anim, dirs=f"{d}-{d}", turnaround=False), rig, nb)
