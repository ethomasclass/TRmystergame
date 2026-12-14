"""Measure the street's real floors (kerbs, steps, pavements) for the game, without re-rendering the pictures.
  blender -b -P street_nav.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gilpatrick5 as g
import nav_export
g.CROWD = False
cam = g.build("map")
A = os.path.join(g.ROOT, "prototype", "assets")
n = nav_export.export(cam, [g.LOC["story_points"]["detective_start"]], os.path.join(A, "gilpatrick5_map_night"), "gilpatrick5")
for f in ("gilpatrick5_map_night", "gilpatrick5_map_day"):
    p = os.path.join(A, f, "scene.json")
    if os.path.exists(p):
        d = json.load(open(p)); d["nav"] = n
        json.dump(d, open(p, "w"), indent=1)
        if f.endswith("day"):
            import shutil; shutil.copyfile(os.path.join(A, "gilpatrick5_map_night", "nav.png"), os.path.join(A, f, "nav.png"))
