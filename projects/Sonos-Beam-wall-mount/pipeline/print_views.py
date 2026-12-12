#!/usr/bin/env python3
"""Check pictures of the print model, from beam-mount-plate.stl itself (the print frame), into images/.

  plate-print-views.png      OpenSCAD renders: from the front, from the wall side, from above, from below
  plate-print-sections.png   six cuts through the mesh with the hardware drawn in: an M5 flat-head screw in its
                             countersink and boss, a #8 wall screw and washer in its slot, the speaker's socket rim

Run from the vault root after beam_plate.py:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/print_views.py
"""
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import trimesh  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "pipeline"))
import beam_mount as bm  # noqa: E402
import beam_plate as bp  # noqa: E402
import plate_concepts as pc  # noqa: E402

OPENSCAD = Path.home() / ".local/bin/openscad"
M5_HEAD_D, M5_D = 10.0, 5.0      # DIN 7991 / ISO 10642 flat head, 90 degrees
BRASS, STEEL, RED = "#b8860b", "#5a6b7a", "#c0392b"
VIEWS = (("From the front", -30, 30), ("From the wall side", 150, 24), ("From above, the wall at the top", 0, 89.9),
         ("From below: the face on the bed", -30, -42))
TILE = (1100, 760)


def shaded(stl, out):
    """Four OpenSCAD renders of the STL on one sheet. Azimuth 0 looks from the front of the bed toward the wall side."""
    centre = (0.0, pc.front(bm.GAP) / 2, (pc.A_T + pc.FLANGE_UP) / 2)
    sheet = Image.new("RGB", (2 * TILE[0], 2 * TILE[1]), "white")
    label = ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"), 34)
    with tempfile.TemporaryDirectory() as d:
        scad = Path(d) / "part.scad"
        scad.write_text(f'color([0.30, 0.40, 0.62]) import("{stl}", convexity=10);\n')
        for i, (title, az, el) in enumerate(VIEWS):
            a, e = math.radians(az), math.radians(el)
            eye = (centre[0] + 560 * math.sin(a) * math.cos(e), centre[1] - 560 * math.cos(a) * math.cos(e), centre[2] + 560 * math.sin(e))
            png = Path(d) / f"v{i}.png"
            cmd = [str(OPENSCAD), "--backend=Manifold", "--preview", "--colorscheme=Tomorrow", "--projection=o", "--viewall",
                   "--camera=" + ",".join(f"{v:.3f}" for v in (*eye, *centre)), f"--imgsize={TILE[0]},{TILE[1]}", "-o", str(png), str(scad)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            assert r.returncode == 0 and png.exists(), r.stderr[-2000:]
            tile = Image.open(png).convert("RGB")
            ImageDraw.Draw(tile).text((24, 18), title, fill=(30, 36, 48), font=label)
            sheet.paste(tile, ((i % 2) * TILE[0], (i // 2) * TILE[1]))
    sheet.save(out)


def cut(m, origin, normal, a, b):
    return trimesh.intersections.mesh_plane(m, plane_normal=normal, plane_origin=origin)[:, :, [a, b]]


def panel(ax, segs, title, xl, yl, box=None):
    ax.add_collection(LineCollection(segs, colors="k", linewidths=1.1))
    ax.set_aspect("equal")
    if box:
        ax.set_xlim(box[0], box[1])
        ax.set_ylim(box[2], box[3])
    else:
        ax.autoscale()
        ax.margins(0.06)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    ax.grid(True, lw=0.3)


def m5(ax, u, ghost=False):
    """An M5 x BOLT_LEN flat-head screw seated in the countersink, in the cut plane at u (the bolt's axis)."""
    sink = (pc.CSK_D - M5_HEAD_D) / 2                     # the head's face sits this far below the underside
    k = (M5_HEAD_D - M5_D) / 2
    pts = [(u - M5_HEAD_D / 2, sink), (u + M5_HEAD_D / 2, sink), (u + M5_D / 2, sink + k), (u + M5_D / 2, sink + pc.BOLT_LEN),
           (u - M5_D / 2, sink + pc.BOLT_LEN), (u - M5_D / 2, sink + k)]
    ax.add_patch(Polygon(pts, closed=True, fc="none" if ghost else BRASS, ec=BRASS if ghost else "k", lw=0.9, ls="--" if ghost else "-", alpha=0.8))
    return sink + pc.BOLT_LEN


def main():
    stl = PROJECT / bp.STL
    images = PROJECT / "images"
    views = images / "plate-print-views.png"
    shaded(stl, views)

    m = trimesh.load(stl)
    f = pc.front(bm.GAP)
    yb = f - pc.y_hole(bm.GAP)                            # the bolt line in the print frame
    xb = bm.HOLE_SPACING / 2
    zs = pc.A_T + pc.A_SLOT_UP                            # the wall-screw slots' centre height
    rim = pc.A_T + bm.FOOT_STANDOFF
    fig, axs = plt.subplots(2, 3, figsize=(20, 12))

    ax = axs[0, 0]
    panel(ax, cut(m, (xb, 0, 0), (1, 0, 0), 1, 2), f"cut at x = {xb:g}, across a bolt slot: boss, slot, countersink", "y on the bed (front 0, wall 146)", "z",
          (yb - 22, yb + 22, -3, 25))
    tip = m5(ax, yb)
    ax.plot([yb - 20, yb + 20], [rim, rim], color=RED, lw=1.3)
    ax.annotate(f"speaker's socket rim, z {rim:g}", (yb - 20, rim), xytext=(yb - 21, rim + 1.2), fontsize=8, color=RED)
    ax.annotate(f"M5 x {pc.BOLT_LEN:g} flat head: {tip - rim:.1f} mm of thread in the socket", (yb, tip), xytext=(yb - 21, tip + 1.5), fontsize=8)

    ax = axs[0, 1]
    panel(ax, cut(m, (0, yb, 0), (0, 1, 0), 0, 2), "cut along the bolt line: the slot runs along the wall", "x", "z", (xb - 22, xb + 22, -3, 25))
    m5(ax, xb)
    m5(ax, xb + pc.BOLT_SLOT, ghost=True)
    ax.plot([xb - 20, xb + 20], [rim, rim], color=RED, lw=1.3)
    ax.annotate(f"dashed: the screw at the slot's end,\nsocket spacing {bm.HOLE_SPACING + 2 * pc.BOLT_SLOT:g} instead of {bm.HOLE_SPACING:g}",
                (xb + pc.BOLT_SLOT, 18), xytext=(xb - 21, 21), fontsize=8)

    gx = sum(pc.GUSSET_X[0]) / 2
    panel(axs[0, 2], cut(m, (gx, 0, 0), (1, 0, 0), 1, 2), f"cut at x = {gx:g}: the inner gusset, flange and plate, one section", "y on the bed", "z")

    ax = axs[1, 0]
    panel(ax, cut(m, (0, 0, zs), (0, 0, 1), 0, 1), f"plan cut at z = {zs:g}: one flange, its gussets and wall-screw slots", "x", "y on the bed",
          (pc.NOTCH_HALF - 8, pc.A_HALF + 6, f - 62, f + 5))
    for x in pc.A_SLOT_X:
        ax.add_patch(Rectangle((x - pc.WASHER_D / 2, f - pc.FLANGE_T - 1.6), pc.WASHER_D, 1.6, fc=STEEL, ec="k", lw=0.5, alpha=0.8))
        ax.add_patch(Rectangle((x - pc.SCREW_D / 2, f - pc.FLANGE_T - 1.6), pc.SCREW_D, pc.FLANGE_T + 1.6, fc=BRASS, ec="k", lw=0.5, alpha=0.6))
        ax.add_patch(Rectangle((x - bp.BIT_R, f - pc.FLANGE_T - 52), 2 * bp.BIT_R, 49, fc="none", ec=STEEL, lw=0.9, ls="--"))
    ax.annotate(f"dashed: a {2 * bp.BIT_R:g} mm bit holder\nreaching each #8 screw and washer", (pc.A_SLOT_X[0] + bp.BIT_R, f - 50), xytext=(pc.NOTCH_HALF - 6, f - 60), fontsize=8)

    panel(axs[1, 1], cut(m, (0, 0, pc.A_T / 2), (0, 0, 1), 0, 1), f"plan cut at z = {pc.A_T / 2:g}, mid plate: the cable notch and the two bolt slots", "x", "y on the bed")

    ax = axs[1, 2]
    panel(ax, cut(m, (0, f - pc.FLANGE_T / 2, 0), (0, 1, 0), 0, 2), "cut through the middle of the flanges, seen from the front of the bed", "x", "z")
    for sx in (-1, 1):
        for x in pc.A_SLOT_X:
            ax.add_patch(Circle((sx * x, zs), pc.WASHER_D / 2, fc="none", ec=STEEL, lw=0.9))
            ax.add_patch(Circle((sx * x, zs), pc.SCREW_D / 2, fc=BRASS, ec="k", lw=0.5, alpha=0.7))

    fig.suptitle(f"{bp.STL}: the print frame, mm. Layers {bp.LAYER:g} mm: plate top {pc.A_T:g}, boss tops {rim:g} and flange tops "
                 f"{pc.A_T + pc.FLANGE_UP:g} are whole layers.", fontsize=12)
    fig.tight_layout()
    out = images / "plate-print-sections.png"
    fig.savefig(out, dpi=72)
    print("wrote", views)
    print("wrote", out)


if __name__ == "__main__":
    main()
