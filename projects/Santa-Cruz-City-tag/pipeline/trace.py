"""Trace the Santa Cruz City crest 1:1 into navy / blue / shield polygons.

Edges are located on the JPEG's luminance, which is stored at full
resolution; its colour planes are subsampled and blocky, so colour is used
only to say WHICH inks meet at an edge (unmixing each pixel into navy,
light blue and white), never where the edge is. The 50% iso-contour of each
ink's luminance fraction is the subpixel boundary.
Coordinates are source pixels, y down. Nothing is redrawn: every shape is
the contour of the artwork.

Run from the vault root:
    .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/trace.py
Writes traced.json and images/trace-check.png.
"""
import json
import os
import pathlib

import numpy as np
from contourpy import FillType, contour_generator
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
SRC = PROJ / "images" / os.environ.get("LOGO", "logo-source-desktop.jpeg")
OUT = PROJ / "traced.json"
CHECK = PROJ / "images" / "trace-check.png"

# crest window inside the screenshot (between its black bars), with margin
ROWS = (100, 496)
BLUR_PX = 0.45         # tames JPEG ringing; the thinnest strokes are ~2 px
USM_AMOUNT, USM_SIGMA_PX = 2.0, 1.5
NAVY_EVIDENCE = 0.18   # least navy fraction, by colour, for a sharpened pixel to count as navy
SPECK_AREA_PX, SPECK_EVIDENCE = 40.0, 0.6
MIN_AREA_PX = 4.0      # JPEG specks; the smallest real shape (ball seam web) is far larger
BG_WHITE = 225         # luminance above which a border-connected pixel is page background


def load():
    im = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
    return im[ROWS[0]:ROWS[1]]


def endmembers(im):
    lum = im.mean(axis=2)
    chroma = im[..., 2] - im[..., 0]
    navy = np.median(im[lum < 40], axis=0)
    blue = np.median(im[(chroma > 110) & (lum > 120)], axis=0)
    white = np.median(im[(lum > 240) & (abs(chroma) < 12)], axis=0)
    return navy, blue, white


def unmix(im, ends):
    """Least-squares fractions of (navy, blue, white), summing to 1."""
    n, b, w = ends
    A = np.stack([n - w, b - w], axis=1)              # 3 x 2
    pinv = np.linalg.pinv(A)                          # 2 x 3
    f = (im - w) @ pinv.T                             # (..., 2): navy, blue
    return f[..., 0], f[..., 1]


def polys_at(z, level=0.5):
    z = np.pad(z, 2, constant_values=0.0)
    gen = contour_generator(z=z, fill_type=FillType.OuterOffset)
    pts_list, offs_list = gen.filled(level, 10.0)
    out = []
    for pts, offs in zip(pts_list, offs_list):
        rings = [pts[offs[i]:offs[i + 1]] - 2.0 for i in range(len(offs) - 1)]
        p = Polygon(rings[0], rings[1:]).buffer(0)
        out.extend(getattr(p, "geoms", [p]))
    return [p for p in out if p.area >= MIN_AREA_PX]


def luma(rgb):
    return rgb @ np.array([0.299, 0.587, 0.114])


def trace():
    im = load()
    ends = endmembers(im)
    Ln, Lb, Lw = (luma(e) for e in ends)
    L_plain = ndi.gaussian_filter(luma(im), BLUR_PX)
    # unsharp mask: lifts the 1.5 to 2 px navy strokes (ball seams, wing tips) back
    # over the 50% level without moving straight edges, which it sharpens symmetrically
    L = luma(im)
    L = ndi.gaussian_filter(L + USM_AMOUNT * (L - ndi.gaussian_filter(L, USM_SIGMA_PX)), BLUR_PX)
    fn_c, fb_c = unmix(im, ends)                      # colour says which ink, coarsely

    # which light ink (blue or white) is next to each pixel
    blue_hard = (ndi.gaussian_filter(fb_c, 1.0) > 0.5) & (L_plain > (Ln + Lb) / 2)
    white_hard = L_plain > (Lb + Lw) / 2
    wb = ndi.gaussian_filter(blue_hard.astype(float), 2.0)
    ww = ndi.gaussian_filter(white_hard.astype(float), 2.0)
    bg_blue = wb / (wb + ww + 1e-9)
    bg_L = Lw - (Lw - Lb) * bg_blue
    fn = (bg_L - L) / (bg_L - Ln)                     # navy fraction against its own background
    # the sharpening undershoots on the blue side of a blue/white edge; only call it
    # navy where the colour itself shows dark ink
    fn = np.where(ndi.gaussian_filter(fn_c, 0.7) > NAVY_EVIDENCE, fn, 0.0)

    # blue against white: plain luminance edge (blue has no thin strokes), inside a
    # mask grown from the blue areas
    near_blue = ndi.binary_dilation(blue_hard, iterations=5)
    fb = np.where(near_blue, (Lw - L_plain) / (Lw - Lb), 0.0)

    navy = unary_union(polys_at(fn))
    outer = max(getattr(navy, "geoms", [navy]), key=lambda g: Polygon(g.exterior).area)
    shield = Polygon(outer.exterior)                  # the navy border's own outer edge
    navy = navy.intersection(shield)
    # sharpening specks at blue letter corners: small, and never solidly navy by colour
    ev = ndi.gaussian_filter(fn_c, 0.7)
    keep = []
    for g in getattr(navy, "geoms", [navy]):
        if g.area < SPECK_AREA_PX:
            x0, y0, x1, y1 = (int(v) for v in g.bounds)
            if ev[max(y0, 0):y1 + 2, max(x0, 0):x1 + 2].max() < SPECK_EVIDENCE:
                continue
        keep.append(g)
    navy = unary_union(keep)
    # blue_under runs on beneath the navy that borders it (birds, wave, water band), so
    # the model can cut it with the finished navy outline and leave no gap between inks
    blue_under = unary_union(polys_at(fb)).intersection(shield)
    blue_under = blue_under.buffer(-0.45).buffer(0.45)      # navy-on-white edge halo
    blue_under = unary_union([g for g in getattr(blue_under, "geoms", [blue_under])
                              if g.buffer(-1.5).difference(navy).area > MIN_AREA_PX])
    blue = blue_under.difference(navy)
    return im, ends, shield, navy, blue, blue_under


def dump(g):
    return [{"outer": [list(map(float, c)) for c in p.exterior.coords[:-1]],
             "holes": [[list(map(float, c)) for c in h.coords[:-1]] for h in p.interiors]}
            for p in getattr(g, "geoms", [g]) if p.area >= MIN_AREA_PX]


def check_image(im, shield, navy, blue, k=6):
    """Source at k x with the traced outlines drawn over it, beside the flat-colour trace."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    def patch(g, **kw):
        verts, codes = [], []
        for p in getattr(g, "geoms", [g]):
            for ring in [p.exterior, *p.interiors]:
                c = np.asarray(ring.coords)
                verts.extend(c)
                codes.extend([Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY])
        return PathPatch(Path(verts, codes), **kw)

    h, w = im.shape[:2]
    fig, axes = plt.subplots(1, 2, figsize=(2 * w * k / 100, h * k / 100), dpi=100)
    axes[0].imshow(im.astype(np.uint8), extent=(-0.5, w - 0.5, h - 0.5, -0.5), interpolation="nearest")
    axes[0].add_patch(patch(navy, fc="none", ec="#ff2d55", lw=0.8))
    axes[0].add_patch(patch(blue, fc="none", ec="#ffd60a", lw=0.8))
    axes[0].set_title("source with traced outlines (red navy, yellow blue)")
    axes[1].add_patch(patch(shield, fc="#ffffff", ec="none"))
    axes[1].add_patch(patch(blue, fc="#4aa3df", ec="none"))
    axes[1].add_patch(patch(navy, fc="#0b2545", ec="none"))
    axes[1].set_title("trace, flat colours")
    for ax in axes:
        ax.set_xlim(0, w)
        ax.set_ylim(h, 0)
        ax.set_aspect("equal")
        ax.axis("off")
    axes[1].set_facecolor("#cccccc")
    fig.patch.set_facecolor("#cccccc")
    fig.tight_layout()
    fig.savefig(CHECK)


if __name__ == "__main__":
    im, ends, shield, navy, blue, blue_under = trace()
    x0, y0, x1, y1 = shield.bounds
    data = {"source": SRC.name, "rows": ROWS,
            "inks_rgb": {k: [round(float(v)) for v in e] for k, e in zip(("navy", "blue", "white"), ends)},
            "bounds_px": [x0, y0, x1, y1],
            "shield": dump(shield), "navy": dump(navy), "blue": dump(blue),
            "blue_under": dump(blue_under)}
    OUT.write_text(json.dumps(data))
    check_image(im, shield, navy, blue)
    print("inks", data["inks_rgb"])
    print(f"shield {x1 - x0:.1f} x {y1 - y0:.1f} px, area {shield.area:.0f}")
    for name, g in (("navy", navy), ("blue", blue)):
        gs = [p for p in getattr(g, "geoms", [g]) if p.area >= MIN_AREA_PX]
        print(f"{name}: {len(gs)} shapes, {sum(len(p.interiors) for p in gs)} holes, area {sum(p.area for p in gs):.0f} px2")
    print("wrote", OUT.name, "and", CHECK.name)
