"""Real floors for the game: find every place a person can stand, at every height, from the 3D room itself.

For each cell of the floor plan a ray goes straight down through the room. Every upward-facing surface with open air above it
and no solid thing inside a body's width is a place to stand, so floors, rugs, stair treads, platforms, galleries and catwalks all count
by what they ARE, not by a label. A flood fill from the door, climbing at most STEP metres at a time, then keeps what can be reached.

Cells are CX x CY pixels of the z = 0 floor plan as the camera sees it (about 0.1 x 0.1 m). One cell can hold several floors
(under a gallery and on it). nav.png stacks the layers: R * 256 + G = height in cm + 10000, 0 = nothing.

  blender -b -P nav_export.py -- --audit union_depot packing_house ...   (builds each room, no renders, prints the audit)
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

CX, CY = 8, 4
STEP = 0.31          # the tallest step a person takes
BODY = float(os.environ.get("NAV_BODY", 0.24))          # half a body's width
HEAD = 1.9           # head room
MAXL = 3


def _tris(zmax):
    """all visible meshes as one triangle soup, with the object each triangle came from"""
    dg = bpy.context.evaluated_depsgraph_get()
    V, T, O, names, base = [], [], [], [], 0
    for inst in dg.object_instances:
        o = inst.object
        if o.type != "MESH" or o.original.get("is_fog") or o.original.get("no_nav") or o.original.hide_render:
            continue
        me = o.data
        if not len(me.polygons):
            continue
        mw = np.array(inst.matrix_world)
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        if co[:, 2].min() > zmax:
            continue
        me.calc_loop_triangles()
        tr = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
        me.loop_triangles.foreach_get("vertices", tr)
        tr = tr.reshape(-1, 3)
        if np.linalg.det(mw[:3, :3]) < 0:
            tr = tr[:, ::-1]
        keep = co[tr][:, :, 2].min(axis=1) < zmax
        V.append(co)
        T.append(tr[keep] + base)
        O.append(np.full(int(keep.sum()), len(names)))
        names.append(o.original.name)
        base += len(co)
    return np.concatenate(V), np.concatenate(T), np.concatenate(O), names


def compute(cam, starts, W, H, ppm, zmax=7.0):
    t0 = time.time()
    V, T, O, names = _tris(zmax)
    bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)
    GW, GH = math.ceil(W / CX), math.ceil(H / CY)
    mw = cam.matrix_world
    fwd = (mw.to_3x3() @ Vector((0, 0, -1))).normalized()

    def ground(px, py):     # the point of the z = 0 plane under a pixel
        p = mw @ Vector(((px - W / 2) / ppm, (H / 2 - py) / ppm, 0))
        return p + fwd * (-p.z / fwd.z)
    lo, hi = V.min(axis=0), V.max(axis=0)
    down = Vector((0, 0, -1))
    up = Vector((0, 0, 1))
    Z = np.full((GH, GW, MAXL + 3), np.nan)        # standing heights
    why = {}
    for gy in range(GH):
        for gx in range(GW):
            g = ground((gx + 0.5) * CX, (gy + 0.5) * CY)
            if not (lo[0] < g.x < hi[0] and lo[1] < g.y < hi[1]):
                continue
            z, hits = zmax + 0.01, []
            for _ in range(80):
                p, n, i, d = bvh.ray_cast(Vector((g.x, g.y, z)), down)
                if p is None:
                    break
                hits.append((p.z, n.z, int(O[i]), i))
                z = p.z - 0.0005
            solid, open_ = [], {}
            for hz, nz, ob, _ in hits:
                if nz > 0:
                    open_.setdefault(ob, hz)
                elif nz < 0 and ob in open_:
                    solid.append((hz, open_.pop(ob)))
            k = 0
            last = 99
            for hz, nz, ob, _ in hits:
                if nz < 0.7 or last - hz < 0.02 or any(a + 0.004 < hz < b - 0.004 for a, b in solid):
                    continue
                q = Vector((g.x, g.y, hz + 0.03))
                p, _, i, d = bvh.ray_cast(q, up, HEAD)
                if p is not None and d > 0.02:
                    continue
                bad = None
                for s in (0.57, 0.9, 1.25, 1.58):     # the lowest probe clears one step
                    r = bvh.find_nearest(Vector((g.x, g.y, hz + s)), BODY)
                    if r[0] is not None:
                        bad = int(O[r[2]])
                        break
                if bad is not None:
                    why[(gy, gx, k)] = bad
                    continue
                Z[gy, gx, k] = hz
                last = hz
                k += 1
                if k >= Z.shape[2]:
                    break
    # climb from the door
    reach = np.zeros(Z.shape, dtype=bool)
    stack = []
    for s in starts:
        best = None
        for dy in range(-40, 41):
            for dx in range(-20, 21):
                c = cell_of(cam, W, H, ppm, s)
                y, x = c[1] + dy, c[0] + dx
                if 0 <= y < GH and 0 <= x < GW:
                    for k in range(Z.shape[2]):
                        if not math.isnan(Z[y, x, k]) and abs(Z[y, x, k] - s[2]) < 0.4:
                            dd = dx * dx + dy * dy
                            if best is None or dd < best[0]:
                                best = (dd, y, x, k)
        if best:
            reach[best[1:]] = True
            stack.append(best[1:])
    while stack:
        y, x, k = stack.pop()
        z = Z[y, x, k]
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < GH and 0 <= nx < GW:
                for j in range(Z.shape[2]):
                    if not reach[ny, nx, j] and abs(Z[ny, nx, j] - z) <= STEP:
                        reach[ny, nx, j] = True
                        stack.append((ny, nx, j))
    print(f"[nav] {GW}x{GH} cells, {len(T)} triangles, {time.time() - t0:.1f}s")
    return Z, reach, why, names


def cell_of(cam, W, H, ppm, p):
    """floor-plan cell of a world point"""
    q = cam.matrix_world.inverted() @ Vector((p[0], p[1], 0))
    return int((q.x * ppm + W / 2) // CX), int((H / 2 - q.y * ppm) // CY)


def export(cam, starts, dst, name):
    from export_scene_data import write_png_rgb
    bpy.context.view_layer.update()
    r = bpy.context.scene.render
    W, H = r.resolution_x, r.resolution_y
    ppm = W / cam.data.ortho_scale
    Z, reach, why, names = compute(cam, starts, W, H, ppm)
    GH, GW = Z.shape[:2]
    out = np.full((MAXL, GH, GW), np.nan)
    for y, x in zip(*np.nonzero(reach.any(axis=2))):
        zs = sorted(Z[y, x][reach[y, x]])[:MAXL]
        out[:len(zs), y, x] = zs
    L = max(1, int((~np.isnan(out)).any(axis=(1, 2)).sum()))
    v = np.where(np.isnan(out[:L]), 0, np.round(np.nan_to_num(out[:L]) * 100) + 10000).astype(np.int64).reshape(L * GH, GW)
    rgb = np.zeros((L * GH, GW, 3), dtype=np.uint8)
    rgb[..., 0], rgb[..., 1] = v >> 8, v & 255
    os.makedirs(dst, exist_ok=True)
    write_png_rgb(os.path.join(dst, "nav.png"), rgb)
    report(name, Z, reach, why, names, ppm)
    return {"cx": CX, "cy": CY, "layers": L, "step": STEP}


def report(name, Z, reach, why, names, ppm):
    a = CX / ppm * CY * 2 / ppm
    levels = {}
    for z in Z[reach]:
        levels[round(float(z) * 5) / 5] = levels.get(round(float(z) * 5) / 5, 0) + a
    print(f"[audit] {name}: walkable {reach.sum() * a:.0f} m2; by height " + ", ".join(f"{z:+.1f} m: {v:.1f}" for z, v in sorted(levels.items()) if v > 0.15))
    # places to stand that nobody can get to
    left = ~np.isnan(Z) & ~reach
    seen = np.zeros_like(left)
    for c in zip(*np.nonzero(left)):
        if seen[c]:
            continue
        st, cells = [c], []
        seen[c] = True
        while st:
            y, x, k = st.pop()
            cells.append((y, x, k))
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < Z.shape[0] and 0 <= nx < Z.shape[1]:
                    for j in range(Z.shape[2]):
                        if left[ny, nx, j] and not seen[ny, nx, j] and abs(Z[ny, nx, j] - Z[y, x, k]) <= STEP:
                            seen[ny, nx, j] = True
                            st.append((ny, nx, j))
        if len(cells) * a > 0.5:
            zs = [Z[i] for i in cells]
            my, mx = np.mean([i[0] for i in cells]), np.mean([i[1] for i in cells])
            print(f"[audit]   cut off: {len(cells) * a:.1f} m2 at {min(zs):.2f}..{max(zs):.2f} m, floor-plan px ({mx * CX:.0f}, {my * CY:.0f})")


if __name__ == "__main__":
    import importlib
    for r in sys.argv[sys.argv.index("--audit") + 1:]:
        m = importlib.import_module(r)
        if r == "gilpatrick5":
            m.CROWD = False
            cam = m.build("map")
            pts = m.LOC["story_points"]
        else:
            cam = m.build()
            pts = m.POINTS
            if hasattr(m, "GROW"):
                import set_kit
                pts = set_kit.grow_points(pts, m.GROW)
        st = [v for k, v in pts.items() if k in ("lobby_start", "detective_start")]
        export(cam, st, os.path.join(ROOT, "renders", r, "nav_audit"), r)
