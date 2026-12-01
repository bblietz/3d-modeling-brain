"""Portable kicker ramp for kids (Option B, Brian 2026-11-30).

Deck: Brian's 2 ft x 4 ft sheet of 11/32 in plywood, one layer, bent along
its length to an 8 ft radius. X runs along the ramp (0 = where the curve
meets the ground), Y across, Z up. Modeled in mm; constants in inches.

Run:  .venv/bin/python projects/MTB-ramp/ramp.py
      EXPORT=0 skips the cut list and STEP; TMP_STL=<path> writes a render STL.
"""
import math
import os
import sys
from pathlib import Path

from build123d import (Align, Box, Compound, Edge, Face, Pos, Solid, Vector, Wire, export_step,
                       export_stl)

sys.path.insert(0, "/home/brian/ClaudeProjects/3d-modeling-brain/scripts")
from cutlist import write_cut_list  # noqa: E402

IN = 25.4
HERE = Path(__file__).resolve().parent

# ---- stock (actual sizes; measure before cutting) ----
DECK_T = 0.322          # 11/32 handy panel, actual
DECK_W = 23.75          # actual panel width
DECK_L = 47.75          # actual panel length, runs along the curve
SIDE_T = 0.75           # 3/4 ply
TWO_BY_T, TWO_BY_W = 1.5, 3.5

# ---- shape ----
R = 96.0                # radius of the deck underside (= top edge of the sides)
LIP_X = 45.75           # run from the tangent point to the lip
NOSE_X = 12.0           # sides start here, where the curve is 3/4 in up
SIDE_END_X = 47.5       # back edge of the sides (raked from the lip to here)
RUNNER_X0, RUNNER_L = 30.0, 27.0   # anti-tip runners outside the sides

# ---- ribs: (name, center measured along the curve back from the lip, width
# along the curve, depth square to the curve) ----
RIBS = [
    ("rib_lip", 0.75, TWO_BY_T, TWO_BY_W),
    ("rib_2", 5.875, TWO_BY_T, TWO_BY_W),
    ("rib_3", 11.0, TWO_BY_T, TWO_BY_W),
    ("rib_4", 16.125, TWO_BY_T, TWO_BY_W),
    ("rib_5", 21.25, TWO_BY_T, TWO_BY_W),
    ("rib_flat", 27.875, TWO_BY_W, TWO_BY_T),
    ("nose_cleat", 34.75, 1.5, SIDE_T),
]

LIP_A = math.asin(LIP_X / R)            # takeoff angle, rad
LIP_S = R * LIP_A                       # curve length, tangent point to lip
LIP_H = R * (1 - math.cos(LIP_A))       # top of the sides at the lip
RIB_L = DECK_W - 2 * SIDE_T


def curve(a, r=R):
    """Point (x, z) at angle a from the bottom of a circle of radius r whose
    center sits R above the ground."""
    return r * math.sin(a), R - r * math.cos(a)


def prism(pts_xz, y0, y1):
    """Extrude an XZ outline (inches) from y0 to y1 (inches)."""
    wire = Wire.make_polygon([Vector(x * IN, y0 * IN, z * IN) for x, z in pts_xz],
                             close=True)
    return Solid.extrude(Face(wire), Vector(0, (y1 - y0) * IN, 0))


def arc_prism(arcs_and_lines, y0, y1):
    """Like prism(), but the outline is a closed chain of true arcs and lines
    so curved faces come out smooth: each item is ("arc", r, a0, a1) on the
    ramp circle or ("pt", x, z); consecutive items are joined by lines."""
    def v(x, z):
        return Vector(x * IN, y0 * IN, z * IN)
    edges, ends = [], []
    for item in arcs_and_lines:
        if item[0] == "arc":
            _, rad, a0, a1 = item
            e = Edge.make_three_point_arc(v(*curve(a0, rad)), v(*curve((a0 + a1) / 2, rad)),
                                          v(*curve(a1, rad)))
            edges.append(e)
            ends.append((curve(a0, rad), curve(a1, rad)))
        else:
            ends.append(((item[1], item[2]), (item[1], item[2])))
    for (_, a), (b, _) in zip(ends, ends[1:] + ends[:1]):
        if math.dist(a, b) > 1e-9:
            edges.append(Edge.make_line(v(*a), v(*b)))
    return Solid.extrude(Face(Wire(edges)), Vector(0, (y1 - y0) * IN, 0))


# ---- side ----
N = 48
a_nose = math.asin(NOSE_X / R)
side_pts = [curve(a_nose + (LIP_A - a_nose) * i / N) for i in range(N + 1)]
rake_drop = (SIDE_END_X - LIP_X) / math.tan(LIP_A)     # raked square to the curve
side_pts += [(SIDE_END_X, LIP_H - rake_drop), (SIDE_END_X, 0.0), (NOSE_X, 0.0)]
side_chain = [("arc", R, a_nose, LIP_A), ("pt", SIDE_END_X, LIP_H - rake_drop),
              ("pt", SIDE_END_X, 0.0), ("pt", NOSE_X, 0.0)]
side_l = arc_prism(side_chain, 0.0, SIDE_T)
side_r = arc_prism(side_chain, DECK_W - SIDE_T, DECK_W)

# ---- deck: starts at the tangent point, its back edge lands on the lip ----
deck_a1 = DECK_L / R
deck_pts = [curve(deck_a1 * i / N) for i in range(N + 1)]
deck_pts += [curve(deck_a1 * i / N, R - DECK_T) for i in range(N, -1, -1)]
deck = arc_prism([("arc", R, 0.0, deck_a1), ("arc", R - DECK_T, deck_a1, 0.0)], 0.0, DECK_W)


# ---- ribs ----
def rib_outline(from_lip, width, depth):
    a = (LIP_S - from_lip) / R
    px, pz = curve(a)
    tx, tz = math.cos(a), math.sin(a)          # along the curve, uphill
    nx, nz = math.sin(a), -math.cos(a)         # square to the curve, downward
    h = width / 2
    return [(px - h * tx, pz - h * tz), (px + h * tx, pz + h * tz),
            (px + h * tx + depth * nx, pz + h * tz + depth * nz),
            (px - h * tx + depth * nx, pz - h * tz + depth * nz)]


rib_solids = {}
rib_outlines = {}
for name, from_lip, width, depth in RIBS:
    rib_outlines[name] = rib_outline(from_lip, width, depth)
    rib_solids[name] = prism(rib_outlines[name], SIDE_T, DECK_W - SIDE_T)

# ---- anti-tip runners, flat on the ground outside each side ----
runner_l = Pos(RUNNER_X0 * IN, -TWO_BY_W * IN, 0) * Box(
    RUNNER_L * IN, TWO_BY_W * IN, TWO_BY_T * IN, align=(Align.MIN, Align.MIN, Align.MIN))
runner_r = Pos(RUNNER_X0 * IN, DECK_W * IN, 0) * Box(
    RUNNER_L * IN, TWO_BY_W * IN, TWO_BY_T * IN, align=(Align.MIN, Align.MIN, Align.MIN))

# ---- registry ----
PLY_DECK = "11/32 ply (your 2 ft x 4 ft sheet)"
PLY_SIDE = "3/4 ply"
PARTS = [
    {"name": "deck", "solid": deck, "qty": 1, "material": PLY_DECK,
     "dims": (11 / 32 * IN, DECK_W * IN, DECK_L * IN),
     "notes": "no cuts: the whole sheet, bent along its length"},
    {"name": "side", "solid": side_l, "qty": 2, "material": PLY_SIDE,
     "notes": "blank size; top edge cut to the 8 ft curve, back corner raked "
              "(see the side drawing). Cut both from one stacked pair"},
    {"name": "nose_cleat", "solid": rib_solids["nose_cleat"], "qty": 1,
     "material": PLY_SIDE, "dims": (SIDE_T * IN, 1.5 * IN, RIB_L * IN),
     "notes": "from the side offcut; length = deck width less two sides, measure"},
    {"name": "rib", "solid": rib_solids["rib_lip"], "qty": 6, "material": "2x4",
     "dims": (TWO_BY_T * IN, TWO_BY_W * IN, RIB_L * IN),
     "notes": "five on edge, one on the flat; length = deck width less two "
              "sides, measure"},
    {"name": "runner", "solid": runner_l, "qty": 2, "material": "2x4",
     "notes": "flat on the ground outside each side, 9-1/2 in past the back"},
]

INSTANCES = [("deck", deck), ("side_l", side_l), ("side_r", side_r),
             ("runner_l", runner_l), ("runner_r", runner_r)]
INSTANCES += [(n, s) for n, s in rib_solids.items()]
assembly = Compound(children=[s for _, s in INSTANCES])

# ---- checks ----
for p in PARTS:
    assert len(p["solid"].solids()) == 1, p["name"]
assert abs(deck.volume / IN**3 - DECK_T * DECK_W * DECK_L) < 2.0, "deck is the whole sheet"
assert DECK_L >= LIP_S and DECK_L - LIP_S < 0.25, "deck ends at the lip"

# every rib clears the ground and is fully covered by the side at its ends
for name, pts in rib_outlines.items():
    for x, z in pts:
        assert z >= 0.0, f"{name} goes below the ground ({z:.2f})"
        assert x <= SIDE_END_X + 1e-6, f"{name} sticks out behind the side"
        if x <= LIP_X:
            assert z <= R - math.sqrt(R * R - x * x) + 0.03, f"{name} above the curve"

# clear span of the deck between supports, measured along the curve
edges = sorted((LIP_S - c - w / 2, LIP_S - c + w / 2) for _, c, w, _ in RIBS)
spans = [b[0] - a[1] for a, b in zip(edges, edges[1:])]
assert max(spans) <= 4.75, f"deck span {max(spans):.2f} in is too wide"
assert min(spans) > 0

# two sides and the cleat come out of one 2 ft x 4 ft panel of 3/4 ply
side_len, side_ht = SIDE_END_X - NOSE_X, LIP_H
side_blank_h = math.ceil(side_ht * 8) / 8
assert 2 * side_blank_h + 0.125 <= 23.75 and side_len + 0.125 + 1.5 <= 47.75
for v in (side_len, side_blank_h, RUNNER_L, NOSE_X, LIP_X, SIDE_END_X):
    assert abs(v * 8 - round(v * 8)) < 1e-9, f"{v} is not on the 1/8 in"

# anti-tip: with a wheel on the lip, the push on the deck is square to it.
# That line must reach the ground inside the footprint or the ramp flips back.
deck_top_lip = LIP_H + DECK_T * math.cos(LIP_A)
push_x = LIP_X + deck_top_lip * math.tan(LIP_A)
footprint_end = RUNNER_X0 + RUNNER_L
TIP_MARGIN = footprint_end - push_x
assert TIP_MARGIN >= 1.5, f"tips back: push lands {push_x:.1f}, footprint ends {footprint_end}"
assert push_x > SIDE_END_X, "runners are what stop the tip (documented reason they exist)"

# weight (plywood about 34 lb/ft3, 2x4 about 28 lb/ft3)
DENS = {PLY_DECK: 34.0, PLY_SIDE: 34.0, "2x4": 28.0}
WEIGHT = sum(p["solid"].volume / IN**3 / 1728 * DENS[p["material"]] * p["qty"] for p in PARTS)

bb = assembly.bounding_box()
SUMMARY = {
    "lip height, top of deck (in)": round(deck_top_lip, 2),
    "takeoff angle (deg)": round(math.degrees(LIP_A), 1),
    "overall L x W x H (in)": tuple(round(v / IN, 2) for v in (bb.size.X, bb.size.Y, bb.size.Z)),
    "max deck span (in)": round(max(spans), 2),
    "tip margin (in)": round(TIP_MARGIN, 2),
    "weight (lb)": round(WEIGHT, 1),
    "side blank (in)": (side_len, side_blank_h),
}

if __name__ == "__main__":
    for k, v in SUMMARY.items():
        print(f"{k}: {v}")
    if os.environ.get("TMP_STL"):
        export_stl(assembly, os.environ["TMP_STL"])
    if os.environ.get("EXPORT", "1") != "0":
        # the side's blank is its bounding box rounded up to the 1/8 in
        cut_parts = [dict(p) for p in PARTS]
        for p in cut_parts:
            if p["name"] == "side":
                p["dims"] = (SIDE_T * IN, side_blank_h * IN, side_len * IN)
        write_cut_list(
            cut_parts, str(HERE / "cutlist.md"), csv_path=str(HERE / "cutlist.csv"),
            title="MTB kicker ramp", units="in", denom=32,  # 32 only so the 11/32 deck prints
            extra_lines=[
                {"part": "deck screws, #8 x 1-5/8 in exterior", "qty": 60, "unit": "ea",
                 "material": "hardware", "notes": "deck to ribs and sides, countersunk"},
                {"part": "deck screws, #8 x 1 in exterior", "qty": 6, "unit": "ea",
                 "material": "hardware", "notes": "deck to the nose cleat"},
                {"part": "screws, #8 x 2-1/2 in exterior", "qty": 40, "unit": "ea",
                 "material": "hardware",
                 "notes": "sides into rib ends (two per end), sides into runners"},
                {"part": "exterior wood glue", "qty": 1, "unit": "bottle",
                 "material": "hardware", "notes": "rib ends and runners"},
                {"part": "rubber strip (old inner tube)", "qty": 1, "unit": "ea",
                 "material": "hardware", "notes": "glued under runners and sides so it cannot slide"},
                {"part": "exterior paint or sealer", "qty": 1, "unit": "qt",
                 "material": "finish", "notes": "all faces and edges; grit in the deck coat"},
            ])
        export_step(assembly, str(HERE / "mtb-ramp.step"))
        print("wrote cutlist.md, cutlist.csv, mtb-ramp.step")
