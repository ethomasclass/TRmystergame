"""Painted 2D sheets -> game sprite sheet.  python slice_sheets2d.py <templates_dir> <char> <out_dir> [--template]
Per cell: template silhouette = matte; the painted figure is fitted to it (scale + shift), keyed, put in the
208 px game frame, mirrored for E / NE / SE. --template slices the unpainted templates (a self-test).
Uses every painted sheet that exists for the character; a pose with no painting falls back to idle (reported at the end).
Colours: each sheet is matched to the character's own idle sheet, region by region. Layout matches the sheets game.js already reads."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
T, char, out = sys.argv[1:4]; SELF = "--template" in sys.argv
MIR = {4: 0, 3: 1, 5: 7}


def sil(a, thr):
    m = np.abs(a.astype(int) - 128).max(axis=2) > thr
    m = ndi.binary_fill_holes(ndi.binary_closing(np.pad(m, 8), iterations=3))[8:-8, 8:-8]
    m = ndi.binary_opening(m, iterations=2)
    lab, n = ndi.label(m)
    return m if n < 2 else lab == 1 + np.argmax(ndi.sum(m, lab, range(1, n + 1)))


def ext(m):
    y, x = np.nonzero(m); return np.percentile(x, 1), np.percentile(x, 99), y.min(), y.max()


def relayout(p, tpl, J, W, H):
    """A painted sheet that came back in another shape (Flow returns squares): find each painted figure, read them in rows
    left to right, and paste each one into its template cell at the template figure's height, standing on its feet."""
    a = np.asarray(p).astype(int)
    bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)]), axis=0)
    m = np.abs(a - bg).max(axis=2) > 26
    m = ndi.binary_opening(m, iterations=2)
    cells = J["cells"]; rows = sorted({c["box"][1] for c in cells}); want = len(cells); per = want // len(rows)
    out = Image.new("RGB", (W, H), tuple(int(v) for v in bg))
    # rows of figures: bands of painted rows split at the emptiest line between them
    rp = m.sum(1).astype(float); nb = len(rows)
    cuts = [0] + [int(np.argmin(rp[int(a.shape[0] * (r + .5) / nb):int(a.shape[0] * (r + 1.5) / nb)]) + a.shape[0] * (r + .5) / nb) for r in range(nb - 1)] + [a.shape[0]]
    banded = []
    for r in range(nb):
        y0b, y1b = cuts[r], cuts[r + 1]; cp = ndi.uniform_filter1d(m[y0b:y1b].sum(0).astype(float), 9)
        xs_ = np.nonzero(cp > 0)[0]; L, R = xs_.min(), xs_.max()
        # split points: the emptiest columns near the even divisions between L and R
        sp = [L]
        for j in range(1, per):
            g = L + (R - L) * j / per; w0, w1 = int(g - (R - L) / per * .35), int(g + (R - L) / per * .35)
            sp.append(w0 + int(np.argmin(cp[w0:w1])))
        sp.append(R + 1)
        band = []
        for j in range(per):
            sub = m[y0b:y1b, sp[j]:sp[j + 1]]; yy_, xx_ = np.nonzero(sub)
            band.append(((slice(y0b + yy_.min(), y0b + yy_.max() + 1), slice(sp[j] + xx_.min(), sp[j] + xx_.max() + 1)), sub.sum()))
        banded.append(band)
    by_cell = sorted(cells, key=lambda c: (c["box"][1], c["box"][0]))
    for c, f in zip(by_cell, [f for band in banded for f in band]):
        x0, y0, x1, y1 = c["box"]; t = sil(tpl[y0:y1, x0:x1], 12); ty, tx = np.nonzero(t)
        ys, xs = f[0]; crop = p.crop((xs.start, ys.start, xs.stop, ys.stop))
        fm = m[ys, xs]; fy, fx = np.nonzero(fm)
        cm = Image.fromarray((fm * 255).astype(np.uint8)); bgc = Image.new("RGB", crop.size, tuple(int(v) for v in bg)); crop = Image.composite(crop, bgc, cm)
        k = (ty.max() - ty.min()) / max(1, fy.max() - fy.min())
        crop = crop.resize((max(1, round(crop.width * k)), max(1, round(crop.height * k))), Image.LANCZOS)
        # feet on the template's feet, centre over the template's centre
        px = x0 + (tx.min() + tx.max()) / 2 - (fx.min() + fx.max()) / 2 * k
        py = y0 + ty.max() - fy.max() * k
        cm2 = cm.resize(crop.size, Image.LANCZOS); out.paste(crop, (round(px), round(py)), cm2)
    return out


frames, report = {}, []
ANCHOR = json.load(open(os.path.join(os.path.dirname(out.rstrip("/\\")), "ink", char + ".json")))["anchor"]
SHEETS = [s for s in ("idle", "walk_a", "walk_b", "walk_c", "walk_d", "examine", "talk", "notes")
          if os.path.exists(os.path.join(T, f"{char}_sheet_{s}_{'template.png' if SELF else 'painted.jpg'}"))]
assert "idle" in SHEETS, "no idle sheet for " + char
sheet_of = {}
for sheet in SHEETS:
    base = os.path.join(T, f"{char}_sheet_{sheet}")
    J = json.load(open(base + "_template.json")); W, H = J["size"]; k = J["k"]
    tpl = np.asarray(Image.open(base + "_template.png").convert("RGB"))
    if SELF: pa = tpl
    else:
        p = Image.open(base + "_painted.jpg").convert("RGB")
        if abs(p.width / p.height - W / H) > 0.1: p = relayout(p, tpl, J, W, H)   # Flow sometimes repacks the sheet into a square: put each figure back in its cell
        p2 = p.resize((W, round(p.height * W / p.width)), Image.LANCZOS)
        c = Image.new("RGB", (W, H), (128, 128, 128)); c.paste(p2, (0, (H - p2.height) // 2)); pa = np.asarray(c)
    for c in J["cells"]:
        x0, y0, x1, y1 = c["box"]
        tc = tpl[y0:y1, x0:x1]; t = sil(tc, 12); q = pa[y0:y1, x0:x1]
        gap = t & ndi.binary_opening(np.abs(tc.astype(int) - 128).max(axis=2) <= 12, iterations=2)   # daylight between the legs or under an arm
        # background colour from the cell's own rim, so an off-grey Flow background still keys
        bg = np.median(np.concatenate([q[:6].reshape(-1, 3), q[:, :6].reshape(-1, 3), q[:, -6:].reshape(-1, 3)]), axis=0)
        qc = q.astype(float); q = np.clip(qc - bg + 128, 0, 255)      # q: for finding the figure; qc: its real colours
        s = sil(q, 24)
        a, b = ext(t), ext(s)
        sx, sy = (b[1] - b[0]) / (a[1] - a[0]), (b[3] - b[2]) / (a[3] - a[2])
        yy, xx = np.mgrid[0:t.shape[0], 0:t.shape[1]].astype(float)
        # v = scale x, scale y, shift x, shift y about the feet. Start from matching the outlines' extents, then nudge toward the best
        # overlap: hair or a hat painted taller than the model must not squash and slide the whole figure
        def lap(v, st=4):
            m = ndi.map_coordinates(s.astype(np.float32), [a[3] + v[3] + (yy[::st, ::st] - a[3]) * v[1], a[0] + v[2] + (xx[::st, ::st] - a[0]) * v[0]], order=1) > .5
            u = t[::st, ::st]; return (m & u).sum() / (m | u).sum()
        v = [sx, sy, b[0] - a[0], b[3] - a[3]]; best = lap(v)
        for q0 in ([1.0, 1.0, 0.0, 0.0],):
            if lap(q0) > best: v, best = list(q0), lap(q0)
        for step in (4, 2, 1):
            go = True
            while go:
                go = False
                for i, d in ((2, step), (3, step), (0, .004 * step), (1, .004 * step)):
                    for sg in (1, -1):
                        n = list(v); n[i] += sg * d; l = lap(n)
                        if l > best + 1e-5: v, best, go = n, l, True
        sx, sy = v[0], v[1]
        co = [a[3] + v[3] + (yy - a[3]) * sy, a[0] + v[2] + (xx - a[0]) * sx]
        w = np.stack([ndi.map_coordinates(qc[..., i], co, order=1, cval=128) for i in range(3)], axis=2)
        sw = ndi.map_coordinates(s.astype(float), co, order=1) > 0.5
        core = ndi.binary_erosion(sw, iterations=3) & ~ndi.binary_dilation(gap, iterations=3)
        if (t & sw).sum() / (t | sw).sum() < .975: t = sw & ndi.binary_dilation(t, iterations=16)     # the painter changed the outline: keep theirs
        t = t & ~gap
        hole = t & ~core                                    # painted short of the outline: nearest paint
        idx = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
        w[hole] = w[idx[0], idx[1]][hole]
        fill = float((t & ~sw).sum() / t.sum()); iou = float((t & sw).sum() / (t | sw).sum())
        report.append((c["anim"], c["frame"], c["facing"], round(sx, 3), round(sy, 3), round(fill * 100, 1), round(iou, 3)))
        al = np.clip(ndi.gaussian_filter(t.astype(float), 1.0) * 1.0, 0, 1)
        rgba = np.dstack([w * al[..., None], al * 255]).astype(np.float32)     # premultiplied for clean scaling
        ox, oy = c["origin"][0] - x0, c["origin"][1] - y0
        M = 4; gy, gx = np.mgrid[0:208 * M, 0:208 * M].astype(float)
        low, ay = (np.nonzero(t)[0].max() - oy) / k + 1, ANCHOR[1]          # shoe tips below the 208 px frame: squeeze only the part below the ankle line
        fy = (gy + .5) / M
        if low > 207: fy = np.where(fy > ay, ay + (fy - ay) * (low - ay) / (207 - ay), fy)
        co = [oy + fy * k - .5, ox + (gx + .5) / M * k - .5]
        hi = np.stack([ndi.map_coordinates(rgba[..., i], co, order=1, cval=0) for i in range(4)], axis=2)
        lo = hi.reshape(208, M, 208, M, 4).mean(axis=(1, 3))
        al = lo[..., 3:] / 255; lo[..., :3] = lo[..., :3] / np.maximum(al, 1e-3)
        im = Image.fromarray(np.clip(lo, 0, 255).astype(np.uint8), "RGBA")
        frames[c["anim"], c["dir"], c["frame"]] = im; sheet_of[c["anim"], c["dir"], c["frame"]] = sheet
# The sheets are separate paintings, so the same cloth comes back in different shades. region_frames.py gives the body part of every
# pixel from the 3D model; each part (coat, trousers, shoes, hands, face, hat) is moved onto the colour the character's sheets agree on,
# first per sheet, then per frame so nothing flashes as he walks or stops. Ink lines are left alone.
def to_lab(rgb):
    c = rgb / 255.; c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.9505, 1., 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def to_rgb(l):
    y = (l[..., 0] + 16) / 116; f = np.stack([y + l[..., 1] / 500, y, y - l[..., 2] / 200], -1)
    x = np.where(f > .2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([.9505, 1., 1.089])
    c = np.clip(x @ np.array([[3.2406, -.9689, .0557], [-1.5372, 1.8758, -.2040], [-.4986, .0415, 1.0570]]), 0, 1)
    return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, 12.92 * c) * 255


KEY = {(1, 0, 0): 0, (0, 1, 0): 1, (0, 0, 1): 2, (1, 1, 0): 3, (1, 0, 1): 4, (0, 1, 1): 5, (1, 1, 1): 6}
PART = ["shoes", "legs", "coat", "hands", "face", "hat", "shirt"]


def regions(k):
    """body part (0-6) of every pixel of the 208 px frame, -1 off the figure; the ink gaps take the nearest part"""
    f = os.path.join(T, "regions", char, f"{k[0]}_{k[1]}_{k[2]}.png")
    a = np.asarray(Image.open(f).convert("RGB"))[24:440, 32:448] > 127; r = np.full(a.shape[:2], -1)
    for c, i in KEY.items(): r[(a == np.array(c, bool)).all(2)] = i
    ix = ndi.distance_transform_edt(r < 0, return_distances=False, return_indices=True)
    return r[ix[0], ix[1]][::2, ::2]


drift = {}
import sys as _s; DARK = 'gent' in _s.argv      # near-black trousers: do not mistake them for ink when matching color
if not SELF:
    info = {}
    for k, im in frames.items():
        a = np.asarray(im).astype(float); info[k] = [a, to_lab(a[..., :3]), regions(k)]

    def med(keys, i):
        v = np.concatenate([info[k][1][(info[k][2] == i) & (info[k][0][..., 3] > 220) & (info[k][1][..., 0] > (4.5 if DARK and i == 1 else 9))] for k in keys])
        if len(v) < 25 * len(keys): return None
        for _ in range(3):                                # the part's main colour: median, then only what is close to it (skips folds, buttons, tie)
            m = np.median(v, axis=0); w = v[((v - m) ** 2).sum(1) < 18 ** 2]
            v = w if len(w) > 30 else v
        return np.median(v, axis=0)
    # the thighs of the 3D model can poke through a long coat, where Flow rightly painted coat: those pixels count as coat
    def unpoke(keys):
        L, Ct = med([k for k in keys], 1), med([k for k in keys], 2)
        if L is None or Ct is None: return
        for k in keys:
            _, l, r = info[k]; nearer = ((l - Ct) ** 2).sum(2) < ((l - L) ** 2).sum(2)
            r[ndi.binary_opening((r == 1) & nearer, iterations=1)] = 2
    for g in SHEETS: unpoke([k for k in info if sheet_of[k] == g])
    # goal = the shade most of the character's sheets agree on (with one or two sheets that is the idle sheet); faces are too small
    # and too full of features for this, so they stay as painted
    def agreed(i):
        v = [m for m in (med([k for k in info if sheet_of[k] == g], i) for g in SHEETS) if m is not None]
        if i == 4 or not v: return None
        return v[0] if len(v) < 3 else v[int(np.argmin([sum(np.linalg.norm(a - b) for b in v) for a in v]))]
    goal = [agreed(i) for i in range(7)]
    for step in ("sheet", "frame"):
        group = {}
        for k in info: group.setdefault(sheet_of[k] if step == "sheet" else k, []).append(k)
        for g, keys in group.items():
            for i in range(7):
                mu = med(keys, i)
                if mu is None or goal[i] is None: continue
                if i == 3 and char == 'taft': continue              # his idle hands read too dark to be a target; the painted skin already agrees
                sh = np.clip(goal[i] - mu, -28, 28) * (1 if step == "sheet" else 0.7)
                if step == "sheet": drift[f"{g} {PART[i]}"] = round(float(np.linalg.norm(goal[i] - mu)), 1)
                for k in keys:
                    a, l, r = info[k]
                    w = ndi.gaussian_filter((r == i).astype(float), 0.7) * np.clip((l[..., 0] - .45 * mu[0]) / (.25 * mu[0]), 0, 1)     # not the ink
                    d = np.sqrt(((l - mu) ** 2).sum(2)); w *= np.clip((48 - d) / 18, 0, 1)
                    info[k][1] = l + sh * w[..., None]
    # some sheets come back with flat cloth and some with deep folds: even out the average lightness too, per action and facing
    for i in (1, 2):
        avg = {k: v[1][(v[2] == i) & (v[1][..., 0] > 13), 0].mean() for k, v in info.items() if ((v[2] == i) & (v[1][..., 0] > 13)).sum() > 150}
        for k in avg:
            same = [avg[q] for q in avg if q[0] == k[0] and q[1] == k[1]]
            _, l, r = info[k]; w = ndi.gaussian_filter((r == i).astype(float), .7) * np.clip((l[..., 0] - 12) / 8, 0, 1)
            l[..., 0] += np.clip(np.mean(same) - avg[k], -6, 6) * w
    if DARK:                                              # one walk sheet has navy highlights on black trousers: bring every sheet down to the darkest one
        m = {g: np.concatenate([info[k][1][(info[k][2] == 1) & (info[k][0][..., 3] > 220)] for k in info if sheet_of[k] == g]) for g in SHEETS}
        lo = min(v[:, 0].mean() for v in m.values())
        for k, (a, l, r) in info.items():
            v = m[sheet_of[k]]; w = ndi.gaussian_filter((r == 1).astype(float), .7)[..., None]; f = min(1, lo / v[:, 0].mean())
            l[...] = l * (1 - w) + (l * np.array([f, f * .6, f * .6])) * w
    for k, (a, l, r) in info.items():
        a = a.copy(); a[..., :3] = to_rgb(l); frames[k] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
# characters whose talk sheet was painted with different hair: the talk frames wear the head from the idle sheet
if char in {"taft"} and not SELF:
    def head(k):
        r = regions(k); al = np.asarray(frames[k])[..., 3] > 40
        return r, ((r == 4) | (r == 5)) & al
    for k in [k for k in frames if k[0] == "talk" and ("idle", k[1], 0) in frames]:
        q = ("idle", k[1], 0); rt, ht = head(k); ri, hi = head(q)
        A, B = np.asarray(frames[k]).astype(float), np.asarray(frames[q]).astype(float)
        c = lambda m: np.array([np.nonzero(m)[0].min(), np.nonzero(m)[1].mean()])      # crown and middle of the head
        dy, dx = np.round(c(ht) - c(hi)).astype(int); dy = int(np.clip(dy, -4, 4))
        Bs = np.roll(B, (dy, dx), (0, 1)); hs = np.roll(hi, (dy, dx), (0, 1))
        hand = ndi.binary_dilation(rt == 3, iterations=2) & (A[..., 3] > 40)            # a raised hand stays in front
        wipe = ht & ~hand; A[wipe & ~hs, 3] = np.where(ndi.binary_dilation(hs, iterations=1)[wipe & ~hs], A[wipe & ~hs, 3], 0)
        low = np.nonzero(hs)[0].max() - 1                                               # bits of the old pale moustache just outside the new face
        pale = ndi.binary_dilation(hs | ht, iterations=4) & ~hs & ~hand & (rt != 6) & (A[..., :3].min(2) > 95) & (A[..., 3] > 40); pale[low:] = False
        pale = ndi.binary_dilation(pale, iterations=1) & ~hs & ~hand; pale[low:] = False; A[pale] = Bs[pale]
        put = hs & ~hand; A[put] = Bs[put]
        frames[k] = Image.fromarray(A.astype(np.uint8), "RGBA"); report.append(["head from idle:", k, "shift", (int(dx), dy), int(put.sum()), "px"])
for k, im in list(frames.items()):
    if k[1] in MIR: frames[k[0], MIR[k[1]], k[2]] = im.transpose(Image.FLIP_LEFT_RIGHT)
ref = json.load(open(os.path.join(os.path.dirname(out.rstrip("/\\")), "ink", char + ".json")))
missing = set()


def pick(an, d, i):
    """the painted frame for this game frame, else the nearest one painted"""
    have = sorted(f for (a, q, f) in frames if a == an and q == d)
    if not have:
        missing.add(an); return frames["idle", d, 0]
    if an == "walk": return frames[an, d, i if i in have else (i // 2) * 2]
    if an == "talk": return frames[an, d, have[0] if i < 3 else have[-1]]
    return frames[an, d, have[0]]



F = ref["frame"]
if ref.get("townsfolk"):      # background townsfolk stand in place: one row of idle frames per facing they use, same size as their 3D sheet
    TOWN_DIR = {0: int(os.environ.get("BMC_TOWN0", 5)), 1: int(os.environ.get("BMC_TOWN1", 7))}   # their sheet's two facings are three-quarter views toward us
    D = ref["directions"]; S = Image.new("RGBA", (F * 8, F * len(D)), (0, 0, 0, 0))
    for r, d in enumerate(D):
        for i in range(8): S.paste(pick("idle", TOWN_DIR.get(d, d), i), (i * F, r * F))
else:
    S = Image.new("RGBA", (F * max(a["frames"] for a in ref["anims"].values()), F * (max(a["row"] for a in ref["anims"].values()) + 8)), (0, 0, 0, 0))
    for an, A in ref["anims"].items():
        for d in range(8):
            for i in range(A["frames"]):
                S.paste(pick(an, d, i), (i * F, (A["row"] + d) * F))
os.makedirs(out, exist_ok=True)
S.save(os.path.join(out, char + ".png")); json.dump(ref, open(os.path.join(out, char + ".json"), "w"))
for r in report: print(*r)
print("sheets:", SHEETS, "| using idle for:", sorted(missing) or "nothing", "| colour drift fixed (Lab, over 6):", {k: v for k, v in drift.items() if v > 6})
