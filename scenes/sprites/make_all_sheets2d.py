"""Render and lay out every 2D paint-over sheet the game needs (detective is done separately).
  python make_all_sheets2d.py <work_dir> <templates_dir> [char ...]"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BL = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
T, W2 = ["idle", "talk"], ["idle", "walk_a", "walk_b", "talk"]
NEEDS = {"schrank": ["idle"], "morgan": T, "baer": T, "armour": T, "taft": T, "sergeant": T, "editor": T, "operator": T, "clerk": T, "otto": T,
         "police": ["idle", "walk_a", "walk_b"], "worker": W2, "gent": W2, "woman": W2}
if __name__ == "__main__":
    work, tpl = sys.argv[1:3]
    for ch in sys.argv[3:] or NEEDS:
        for an in sorted({s.split("_")[0] for s in NEEDS[ch]}):
            r = subprocess.run([BL, "-b", "-P", os.path.join(HERE, "sprite_template.py"), "--", "--out", os.path.join(work, ch), "--anim", an, "--scale", "6" if an == "idle" else "4"],
                               env=dict(os.environ, BMC_STYLE="ink", BMC_CHAR=ch), capture_output=True, text=True, errors="replace")
            if "Traceback" in r.stdout + r.stderr: print(ch, an, "FAILED", (r.stdout + r.stderr)[-600:], flush=True)
        print(subprocess.run([sys.executable, os.path.join(HERE, "compose_sheets2d.py"), os.path.join(work, ch), tpl, ch, ",".join(NEEDS[ch])], capture_output=True, text=True).stdout.strip(), flush=True)
