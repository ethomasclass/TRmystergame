"""Fit a Flow painting made over a paint template back onto the template, ready for the 1:1 projection.

  python fit_painting.py <templates_dir> <char> [painting]   (default painting: <char>_painted.png|jpg)

1. uniform scale to the template sheet width (Flow returns 1376x768, not exactly 16:9), centred vertically;
2. per panel (front / side / back): find the painted figure's silhouette and the template's, and fit the painted one
   onto the template by an axis-aligned affine (scale x, scale y, shift) from their robust extents;
3. inside the template silhouette, any pixel the painting does not cover takes the nearest painted pixel;
   outside it, flat mid-grey.
Writes <templates_dir>/fit/<char>/painted.png + template.json (what painted_sprites.py BMC_TPL=<that folder> reads)
and <templates_dir>/fit/<char>_check.jpg (painting fitted, with the template outline over it).
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

GREY = np.array([128, 128, 128], np.float32)
DERIM = os.environ.get("BMC_DERIM", "1") == "1"


def silhouette(a, bg, tol):
    d = np.abs(a.astype(np.float32) - bg).max(axis=2)
    m = d > tol
    m = ndi.binary_opening(ndi.binary_closing(m, iterations=3), iterations=2)
    lab, n = ndi.label(m)
    if n == 0:
        return m
    sizes = ndi.sum(m, lab, range(1, n + 1))
    keep = np.zeros(n + 1, bool); keep[1:] = sizes > sizes.max() * 0.08   # the figure, plus big detached bits (a hand)
    return ndi.binary_fill_holes(keep[lab])


def extent(m):
    ys, xs = np.nonzero(m)
    # rows: true top and bottom; columns: 1st-99th percentile so a stray hand or brush mark doesn't set the width
    return np.percentile(xs, 1), np.percentile(xs, 99), ys.min(), ys.max()


def main():
    args = sys.argv[1:]
    remap = None
    if "--remap" in args:   # the painting was made on an older template of this character (old camera json given): move it into the new frame exactly
        k = args.index("--remap"); remap = json.load(open(args[k + 1])); del args[k:k + 2]
    sys.argv = [sys.argv[0]] + args
    tdir, char = sys.argv[1], sys.argv[2]
    src = sys.argv[3] if len(sys.argv) > 3 else next(os.path.join(tdir, f"{char}_painted.{e}") for e in ("png", "jpg")
                                                       if os.path.exists(os.path.join(tdir, f"{char}_painted.{e}")))
    meta = json.load(open(os.path.join(tdir, f"{char}_template.json")))
    SW, SH = meta["sheet"]; PW = meta["panel"][0]
    tpl = np.asarray(Image.open(os.path.join(tdir, f"{char}_template.png")).convert("RGB"))
    im = Image.open(src).convert("RGB")
    nh = round(im.height * SW / im.width)
    im = np.asarray(im.resize((SW, nh), Image.LANCZOS)).astype(np.float32)
    # the painting's own background: median of its border
    border = np.concatenate([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)])
    pbg = np.median(border, axis=0)
    sheet = np.zeros((SH, SW, 3), np.float32); sheet[:] = pbg
    y0 = (SH - nh) // 2
    sheet[max(0, y0):max(0, y0) + min(nh, SH)] = im[max(0, -y0):max(0, -y0) + min(nh, SH)]
    if remap:   # old sheet pixel -> world -> new sheet pixel, per panel (same camera axes, new scale and centre)
        new = np.zeros_like(sheet); new[:] = pbg
        for view, V in meta["views"].items():
            O = remap["views"][view]; x = V["panel_x"]
            vv, uu = np.mgrid[0:SH, 0:PW].astype(np.float32)
            hpos = V["h_centre"] + (uu - PW / 2) * meta["m_per_px"]; z = meta["z_centre"] - (vv - SH / 2) * meta["m_per_px"]
            ou = O["panel_x"] + PW / 2 + (hpos - O["h_centre"]) / remap["m_per_px"]; ov = SH / 2 - (z - remap["z_centre"]) / remap["m_per_px"]
            new[:, x:x + PW] = np.stack([ndi.map_coordinates(sheet[..., c], [ov, ou], order=1, mode="constant", cval=float(pbg[c])) for c in range(3)], axis=2)
        sheet = new
    out = np.zeros((SH, SW, 3), np.float32); out[:] = GREY
    report = {}
    for view, V in meta["views"].items():
        x = V["panel_x"]
        tp, pp = tpl[:, x:x + PW], sheet[:, x:x + PW]
        tm = silhouette(tp, GREY, 18)
        pm = silhouette(pp, pbg, 28)
        tx0, tx1, ty0, ty1 = extent(tm)
        px0, px1, py0, py1 = extent(pm)
        sx, sy = (tx1 - tx0) / max(px1 - px0, 1), (ty1 - ty0) / max(py1 - py0, 1)
        if remap:
            sx = sy = 1.0; tx0 = px0 = ty0 = py0 = 0.0
        # template pixel (u, v) takes painted pixel ((u - tx0) / sx + px0, (v - ty0) / sy + py0)
        vv, uu = np.mgrid[0:SH, 0:PW].astype(np.float32)
        su, sv = (uu - tx0) / sx + px0, (vv - ty0) / sy + py0
        warped = np.stack([ndi.map_coordinates(pp[..., c], [sv, su], order=1, mode="nearest") for c in range(3)], axis=2)
        wm = ndi.map_coordinates(pm.astype(np.float32), [sv, su], order=0, mode="constant") > 0.5
        cover = wm & tm
        # template area the painting misses: nearest painted pixel inside the figure
        core = ndi.binary_erosion(cover, iterations=5)   # sample fill from well inside the paint, never its anti-aliased edge
        _, (iy, ix) = ndi.distance_transform_edt(~(core if core.any() else cover), return_indices=True)
        fill = warped[iy, ix]
        panel = np.where(tm[..., None], np.where(cover[..., None], warped, fill), GREY)
        if DERIM:   # tan rim light along the edges of dark clothing: pull it back to the local cloth colour
            band = tm & ~ndi.binary_erosion(tm, iterations=26)
            mf = ndi.uniform_filter(tm.astype(np.float32), 41) + 1e-4   # local mean of the figure only, not the grey around it
            loc = np.stack([ndi.uniform_filter(panel[..., c] * tm, 41) / mf for c in range(3)], axis=2)
            lum = panel.mean(axis=2); llum = loc.mean(axis=2)
            warm = panel[..., 0] - panel[..., 2]
            cand = band & (llum < 90) & (lum < 140) & (warm > 14) & (lum > llum + 8)
            k = cand   # bright skin (hands, faces) stays out through the lum cap
            w = np.clip((lum - llum - 4) / 10, 0, 1) * np.clip((warm - 10) / 12, 0, 1)
            loc = (loc * 0.5 + loc.mean(axis=2, keepdims=True) * 0.5) * 0.9   # the cloth's own tone, less warm, a touch darker
            w = ndi.gaussian_filter(np.where(k, w, 0), 1.2)[..., None]
            panel = panel * (1 - w) + loc * w
            report.setdefault("derim_px", {})[view] = int((w[..., 0] > 0.3).sum())
        out[:, x:x + PW] = panel
        report[view] = {"scale_x": round(sx, 3), "scale_y": round(sy, 3), "shift": [round(tx0 - px0 * sx, 1), round(ty0 - py0 * sy, 1)],
                        "filled_pct": round(100 * (tm & ~cover).sum() / max(tm.sum(), 1), 1)}
    od = os.path.join(tdir, "fit", char); os.makedirs(od, exist_ok=True)
    Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(os.path.join(od, "painted.png"))
    json.dump(meta, open(os.path.join(od, "template.json"), "w"), indent=1)
    # check image: fitted painting with the template's outline in cyan
    edge = np.zeros((SH, SW), bool)
    for view, V in meta["views"].items():
        x = V["panel_x"]; tm = silhouette(tpl[:, x:x + PW], GREY, 18)
        edge[:, x:x + PW] = tm ^ ndi.binary_erosion(tm, iterations=2)
    chk = out.copy(); chk[edge] = (40, 230, 240)
    Image.fromarray(chk.clip(0, 255).astype(np.uint8)).resize((SW // 2, SH // 2)).save(os.path.join(tdir, "fit", f"{char}_check.jpg"), quality=85)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
