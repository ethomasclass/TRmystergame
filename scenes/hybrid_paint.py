"""Hybrid painted look: a Google Flow paint-over of our v3 render, warped back
onto our exact geometry, with our ink lines on top.

Blender stays the source of truth for geometry, depth and the walk mask; Flow
only contributes paint and light.  Steps:
  1. resize the Flow image to our frame,
  2. global affine fit (ECC) then dense optical flow (DIS) from our render to
     the Flow image, and warp the Flow image onto our pixels,
  3. keep a little of our own fine detail at edges, then lay our Line Art ink
     pass (npr_lines.py) on top,
  4. put back regions Flow must not change (the hotel sign: Flow misspells it).
Also writes an alignment check (our lines in cyan over the warped paint).

  python BullMooseCase/scenes/hybrid_paint.py [--flow flow/in/hybrid_paint_v1.jpg]
"""
import argparse
import os

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "renders", "gilpatrick")

# regions (our pixel coords) that always come from our render
KEEP_OURS = [
    [(886, 172), (1210, 318), (1206, 378), (884, 232)],   # HOTEL GILPATRICK sign board
]


def load(p, flags=cv2.IMREAD_COLOR):
    im = cv2.imread(p, flags)
    if im is None:
        raise SystemExit("missing " + p)
    return im


def gray_edges(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(g, (0, 0), 1.5)
    return cv2.equalizeHist(g)


def sign_text(img, paint, text="HOTEL GILPATRICK"):
    """Board in the paint's own green, gold lettering sheared onto the sign face."""
    from PIL import Image, ImageDraw, ImageFont
    tl, tr, br, bl = [np.array(p, np.float32) for p in KEEP_OURS[0]]
    m = np.zeros(img.shape[:2], np.uint8)
    inset = np.array([tl + (bl - tl) * 0.12, tr + (br - tr) * 0.12, br + (tr - br) * 0.12, bl + (tl - bl) * 0.12])
    cv2.fillPoly(m, [inset.astype(np.int32)], 255)
    board = np.median(paint[m > 0], axis=0)
    img = img.copy()
    img[m > 0] = (board * 0.85).astype(np.uint8)
    tw, th = 1400, 140
    canvas = Image.new("L", (tw, th), 0)
    try:
        font = ImageFont.truetype("georgiab.ttf", 112)
    except OSError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(canvas)
    box = d.textbbox((0, 0), text, font=font)
    d.text(((tw - box[2]) / 2, (th - box[3]) / 2 - box[1] / 2), text, fill=255, font=font)
    src = np.float32([[0, 0], [tw, 0], [0, th]])
    dst = np.float32([inset[0], inset[1], inset[3]])
    A = cv2.getAffineTransform(src, dst)
    alpha = cv2.warpAffine(np.asarray(canvas), A, (img.shape[1], img.shape[0])).astype(np.float32)[..., None] / 255
    gold = np.array((70, 175, 225), np.float32)   # BGR
    return (img * (1 - alpha) + gold * alpha).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ours", default=os.path.join(R, "npr3", "beauty.png"))
    ap.add_argument("--lines", default=os.path.join(R, "npr3", "lines.png"))
    ap.add_argument("--flow", default=os.path.join(ROOT, "flow", "in", "hybrid_paint_v1.jpg"))
    ap.add_argument("--out", default=os.path.join(R, "hybrid"))
    ap.add_argument("--detail", type=float, default=0.3, help="how much of our fine detail to keep")
    ap.add_argument("--ink", type=float, default=0.8, help="opacity of our ink pass")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    ours = load(a.ours)
    H, W = ours.shape[:2]
    flow = cv2.resize(load(a.flow), (W, H), interpolation=cv2.INTER_AREA)
    lines = load(a.lines, cv2.IMREAD_UNCHANGED)

    # 1. global affine (Flow -> ours)
    go, gf = gray_edges(ours), gray_edges(flow)
    warp = np.eye(2, 3, dtype=np.float32)
    small = 0.5
    try:
        _, warp = cv2.findTransformECC(cv2.resize(go, None, fx=small, fy=small),
                                       cv2.resize(gf, None, fx=small, fy=small), warp,
                                       cv2.MOTION_AFFINE,
                                       (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
        warp[:, 2] /= small
    except cv2.error as e:
        print("[hybrid] ECC failed, identity:", e)
    flow_a = cv2.warpAffine(flow, warp, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                            borderMode=cv2.BORDER_REFLECT)
    print("[hybrid] affine", np.round(warp, 4).tolist())

    # 2. dense flow, smoothed so it only fixes drift (no smearing of brushwork)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    f = dis.calc(go, gray_edges(flow_a), None)
    # on open ground nothing needs to line up for occlusion, so smooth the warp
    # hard there (no swirls in the cobbles); on walls and props keep it tighter
    wm = cv2.imread(os.path.join(R, "walkmask.png"), cv2.IMREAD_GRAYSCALE)
    ground = cv2.GaussianBlur((wm > 128).astype(np.float32), (0, 0), 8)[..., None] if wm is not None else 0
    f = cv2.GaussianBlur(f, (0, 0), 10) * (1 - ground) + cv2.GaussianBlur(f, (0, 0), 30) * ground
    mag = np.linalg.norm(f, axis=2)
    f *= np.minimum(1.0, 40.0 / np.maximum(mag, 1e-6))[..., None]   # cap at 40 px
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    flow_w = cv2.remap(flow_a, gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REFLECT)
    print(f"[hybrid] dense flow: mean {mag.mean():.1f}px  p95 {np.percentile(mag, 95):.1f}px")

    # 3. a little of our own fine detail, then our ink on top
    o = ours.astype(np.float32)
    detail = o - cv2.GaussianBlur(o, (0, 0), 2.5)
    out = flow_w.astype(np.float32) + a.detail * detail
    al = lines[..., 3:4].astype(np.float32) / 255 * a.ink
    out = out * (1 - al) + lines[..., :3].astype(np.float32) * al

    # 4. the sign: Flow misspells it, so paint our own lettering on its board
    out = np.clip(out, 0, 255).astype(np.uint8)
    out = sign_text(out, flow_w)
    cv2.imwrite(os.path.join(a.out, "beauty.png"), out)

    # alignment check: our lines in cyan over the warped paint, and over the raw paint
    def check(img, name):
        c = img.copy()
        mask = lines[..., 3] > 100
        c[mask] = (255, 230, 0)
        cv2.imwrite(os.path.join(a.out, name), c)
    check(flow_w, "check_aligned.jpg")
    check(flow, "check_raw.jpg")
    print("[hybrid] wrote", a.out)


if __name__ == "__main__":
    main()
