"""Trash can gap cover: option A (spring-fin cap), flat cap, two halves.

Brian 2026-11-30: "A, ramp", then "just make it the flat cap", then "make the
device in as few parts as possible, create a way to snap or fasten them
together". Section coordinates: x across the gap (door back face at x=0, shelf
edge at x=GAP), z up (shelf top at z=0). The gap is longer than the bed, so two
halves is the minimum; a dovetail tab in the cap joins them (press together
from above). The brackets sit in the gap near each end, so the cap runs the
full width and only the fins are inset (Brian: "make the gap filler the width
of the horizontal surface and put the clips inset from the edge to avoid the
bracket"). Each half prints cap-down, fins up, no supports.
"""
import os
from pathlib import Path

import numpy as np
import trimesh
from build123d import Axis, Box, Plane, Polygon, Pos, export_stl, extrude, fillet
from shapely.geometry import LineString, Polygon as SPoly
from shapely.ops import unary_union

HERE = Path(__file__).parent
IN = 25.4

# ---- site measurements (Brian 2026-11-30: gap .25 in, shelf .75 in) ----
GAP = 0.25 * IN           # door back to shelf edge, measured
LENGTH = 17.625 * IN      # shelf width along the gap, read from the tape photo
SHELF_T = 0.75 * IN       # shelf thickness, measured
# Two brackets in the gap, one near each end (Brian); exact position not given.
# IMG_1821 shows one about 4 to 5-1/2 in from the end, so no fins out to here.
CLIP_INSET = 6.25 * IN

# ---- design ----
DOOR_CLEAR = 0.2          # cap edge stands off the door
CAP_T = 1.6               # cap thickness
EDGE_R = 0.5              # very slight roundover on the cap's top outer edges (Brian 2026-11-30)
CAP_REACH = 15.0          # how far the cap runs onto the shelf
FIN_T = 1.24              # 2 perimeters, 0.6 nozzle
FIN_PRELOAD = 0.6         # each fin is squeezed this much by the nominal gap
FIN_ROOT_INSET = 1.2      # fin outer face at the root, from each gap wall
FIN_KNEE = 12.0           # depth of the widest point
FIN_TIP = 15.0            # depth of the lead-in tip
FIN_TIP_INSET = 1.2       # tip outer face from each gap wall

TAB_LEN = 7.0             # dovetail tab on half 1, in the cap over the shelf
TAB_NECK = 5.0
TAB_HEAD = 9.0
TAB_CLEAR = 0.15          # per side; half 2's socket is this much bigger

W = GAP + CAP_REACH
SEAM = LENGTH / 2
TAB_X = GAP + CAP_REACH / 2


def profile():
    cap = SPoly([(DOOR_CLEAR, 0), (DOOR_CLEAR, CAP_T), (W, CAP_T), (W, 0)])
    flat = SPoly([(DOOR_CLEAR, 0), (DOOR_CLEAR, CAP_T - EDGE_R), (W, CAP_T - EDGE_R), (W, 0)])
    square = SPoly([(DOOR_CLEAR, 0), (DOOR_CLEAR, CAP_T), (W - EDGE_R, CAP_T), (W - EDGE_R, 0)])
    # round the can-side top corner only; the edge against the door stays square (Brian 2026-11-30)
    cap = unary_union([flat, square, cap.buffer(-EDGE_R).buffer(EDGE_R, quad_segs=6)])
    h = FIN_T / 2
    left = LineString([(FIN_ROOT_INSET + h, 0.6), (-FIN_PRELOAD + h, -FIN_KNEE),
                       (FIN_TIP_INSET + h, -FIN_TIP)])
    right = LineString([(GAP - x, z) for x, z in left.coords])
    fins = [f.buffer(h, cap_style=1, join_style=1, quad_segs=12) for f in (left, right)]
    return unary_union([cap] + fins)


prof = profile()
assert prof.geom_type == "Polygon" and not prof.interiors
fin_zone = prof.intersection(SPoly([(-5, -0.01), (GAP + 5, -0.01), (GAP + 5, -30), (-5, -30)]))
fx0, fz0, fx1, fz1 = fin_zone.bounds
assert abs((fx1 - fx0) - (GAP + 2 * FIN_PRELOAD)) < 0.02, (fx0, fx1)
assert -fz0 < SHELF_T, "fins must stay within the shelf thickness"
strain = 1.5 * FIN_T * FIN_PRELOAD / FIN_KNEE ** 2
assert strain < 0.01, strain          # fins bend across the layers in this orientation
assert SEAM <= 250

face = Polygon(*list(prof.exterior.coords)[:-1], align=None)   # XY: x across, y = section z
solid = extrude(face, LENGTH, dir=(0, 0, 1))                    # Z = along the gap
ends = [e for e in solid.edges().filter_by(Axis.X)
        if abs(e.center().Y - CAP_T) < 1e-6 and min(abs(e.center().Z), abs(e.center().Z - LENGTH)) < 1e-6]
assert len(ends) == 2, len(ends)
solid = fillet(ends, EDGE_R)                                    # the two outer ends; the seam stays square
for lo, hi in [(0, CLIP_INSET), (LENGTH - CLIP_INSET, LENGTH)]:  # no fins near the brackets
    solid -= Pos(W / 2, -15, (lo + hi) / 2) * Box(W + 20, 30, hi - lo)
assert len(solid.solids()) == 1


def tab(grow):
    """Dovetail prism through the cap thickness, reaching from the seam into half 2."""
    t = SPoly([(TAB_X - TAB_NECK / 2, -1), (TAB_X - TAB_NECK / 2, 0), (TAB_X - TAB_HEAD / 2, TAB_LEN),
               (TAB_X + TAB_HEAD / 2, TAB_LEN), (TAB_X + TAB_NECK / 2, 0), (TAB_X + TAB_NECK / 2, -1)])
    if grow:
        t = t.buffer(grow, join_style=2)
    sk = Plane.XZ * Polygon(*list(t.exterior.coords)[:-1], align=None)
    return Pos(0, 0, SEAM) * extrude(sk, CAP_T, dir=(0, 1, 0))


assert TAB_X + TAB_HEAD / 2 + TAB_CLEAR < W - 2 and TAB_X - TAB_HEAD / 2 - TAB_CLEAR > GAP + 1
below = Pos(W / 2, 0, SEAM / 2) * Box(100, 100, SEAM)
above = Pos(W / 2, 0, SEAM + SEAM / 2) * Box(100, 100, SEAM)
raw = {"half1": (solid & below) + tab(0), "half2": (solid & above) - tab(TAB_CLEAR)}
assert abs((raw["half1"] & raw["half2"]).volume) < 1e-6, "halves must not interfere"
slack = tab(TAB_CLEAR).volume - tab(0).volume
assert 0 < slack < 8, slack

parts = {}
for name, r in raw.items():
    part = Pos(0, 0, CAP_T) * r.rotate(Axis.X, -90)             # cap top on the bed, fins up, length along Y
    part = Pos(0, -part.bounding_box().min.Y, 0) * part
    assert len(part.solids()) == 1
    parts[name] = part
    out = HERE / f"gap-cover-{name}.stl"
    export_stl(part, str(out))
    m = trimesh.load(out)
    assert m.is_watertight, out
    assert abs(m.bounds[0][2]) < 1e-6 and abs(m.extents[2] - (CAP_T - fz0)) < 0.01, m.bounds
    assert m.extents[1] <= 250, m.extents
    nz, zc = m.face_normals[:, 2], m.triangles_center[:, 2]
    over = float(m.area_faces[(nz < -np.cos(np.radians(43))) & (zc > EDGE_R + 0.05)].sum())
    assert over < 0.01, f"overhang past 47 degrees: {over} mm2"
    print(out.name, [round(float(v), 2) for v in m.extents], f"{m.volume / 1000:.1f} cm3")

print(f"gap {GAP} mm, fins relaxed {fx1 - fx0:.2f} mm, fin depth {-fz0:.1f} mm, "
      f"bending strain {strain * 100:.2f} %")

if os.environ.get("SHOW"):
    from ocp_vscode import Camera, show
    show(*parts.values(), names=list(parts),
         reset_camera=Camera.RESET if os.environ["SHOW"] == "reset" else Camera.KEEP)
