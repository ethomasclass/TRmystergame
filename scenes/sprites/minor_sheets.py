"""Paint-over sheet templates for the minor figures (same layout as make_all_sheets2d.py; compose_minor.py keeps each row on one ground line).
  python minor_sheets.py <work_dir> <templates_dir> [char ...]"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BL = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
W = ["idle", "walk_a", "walk_b"]
NEEDS = {"newsboy": W, "patrolman": W, "bellhop": W, "pullman_porter": W, "typesetter": W, "packing_worker": W,
         "greycoat": W + ["talk"]}
if __name__ == "__main__":
    work, tpl = sys.argv[1:3]
    for ch in sys.argv[3:] or NEEDS:
        for an in sorted({s.split("_")[0] for s in NEEDS[ch]}):
            r = subprocess.run([BL, "-b", "-P", os.path.join(HERE, "minor_template.py"), "--", "--out", os.path.join(work, ch), "--anim", an,
                                "--scale", "6" if an == "idle" else "4"],
                               env=dict(os.environ, BMC_STYLE="ink", BMC_CHAR=ch), capture_output=True, text=True, errors="replace")
            open(os.path.join(work, f"{ch}_{an}.log"), "w", encoding="utf-8").write(r.stdout + r.stderr)
            if "Traceback" in r.stdout + r.stderr or r.returncode: print(ch, an, "FAILED", (r.stdout + r.stderr)[-1500:], flush=True)
        print(subprocess.run([sys.executable, os.path.join(HERE, "compose_minor.py"), os.path.join(work, ch), tpl, ch, ",".join(NEEDS[ch])],
                             capture_output=True, text=True).stdout.strip(), flush=True)
