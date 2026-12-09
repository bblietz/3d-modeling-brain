"""Santa Cruz City crest tag - build123d, Bambu X2D, 0.4 mm nozzle, 3 colours.

Option A (Brian 2026-12-08, "A, 3 in tall"): the tag is the die-cut crest,
3.00 in tall, with a round eyelet on top so the hang hole stays out of the
artwork. Built like the Sharks tag: white base, light blue raised one tier,
navy raised two, name / number / years inlaid flush in the back.

Every crest shape is the traced outline of the artwork (pipeline/trace.py,
traced.json, source px, 1:1). Nothing is rebuilt from primitives. The only
parametric geometry is the eyelet, the hang hole and the back text.

Run from the vault root:
    .venv/bin/python projects/Santa-Cruz-City-tag/santa-cruz-city-tag.py
    EXPORT=1 ...   writes the three per-colour STLs beside this file
    SHOW=reset ... / SHOW=1 ...   pushes to the OCP viewer
    KID_NAME=MAX KID_NUMBER=18 TEAM_YEARS=2015-2016   back text
"""
import json
import math
import os
import pathlib

import numpy as np
from scipy.ndimage import gaussian_filter1d
from shapely import affinity
from shapely import geometry as sg
from shapely.ops import unary_union

from build123d import (Compound, Face, FontStyle, Plane, Pos, Text, Vector, Wire,
                       export_stl, extrude, mirror, scale)

HERE = pathlib.Path(__file__).resolve().parent
SCRATCH = pathlib.Path(os.environ.get("SCRATCH", "/tmp"))
NAME = "santa-cruz-city-tag"

# ------------------------------------------------------------------ dimensions
IN = 25.4
CREST_H = 3.0 * IN            # the pick: crest 3 in tall

FIRST_LAYER, LAYER = 0.20, 0.12          # 0.12mm High Quality on the 0.4 nozzle
BASE_T = FIRST_LAYER + 26 * LAYER        # 3.32 white base (Sharks: 3.36)
BLUE_T = 5 * LAYER                       # 0.60 light blue tier
NAVY_T = 10 * LAYER                      # 1.20 navy tier (border, letters, wave, ball)
INLAY_T = FIRST_LAYER + 3 * LAYER        # 0.56 back text, first four layers
Z_BLUE, Z_NAVY = BASE_T + BLUE_T, BASE_T + NAVY_T

HOLE_D = 5.2                  # 5 mm + shrinkage (Sharks)
LOBE_R = 6.5                  # eyelet lobe: 3.9 mm of wall around the hole
LOBE_SINK = 2.2               # how far the lobe circle dips into the crest's top edge
LOBE_BLEND = 3.0              # fillet where the lobe meets the top edge

KID_NAME = os.environ.get("KID_NAME", "MAX")
KID_NUMBER = os.environ.get("KID_NUMBER", "18")
TEAM_YEARS = os.environ.get("TEAM_YEARS", "2015-2016")
BACK_MARGIN = 2.5             # least distance from back text to the tag edge

COLOURS = {"white": "#f2f2f2", "navy": "#0b2545", "blue": "#4aa3df"}

# ------------------------------------------------- outline cleanup (source px)
STEP_PX = 0.5                 # resampling pitch along a ring
CORNER_DEG = 30.0             # turn over +-CORNER_SPAN_PX that counts as a corner
CORNER_SPAN_PX = 3.0
LINE_TOL_PX = 0.5             # a run between corners this straight becomes a line
SMALL_RING_PX = 30.0          # rings shorter than this (wing tips, seam slits) get a light pass only
SIMPLIFY_PX = 0.04            # drops collinear samples; 0.008 mm at tag scale


def _resample(pts, step):
    p = np.asarray(pts, float)
    closed = np.vstack([p, p[:1]])
    seg = np.hypot(*np.diff(closed, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    n = max(8, int(round(s[-1] / step)))
    t = np.linspace(0.0, s[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, s, closed[:, 0]), np.interp(t, s, closed[:, 1])]), s[-1]


def _pinned_smooth(seg, sigma):
    """Gaussian smoothing of an open run that leaves both end points where they are."""
    n = len(seg)
    u = np.linspace(0.0, 1.0, n)[:, None]
    chord = seg[0] + u * (seg[-1] - seg[0])
    r = seg - chord
    pad = np.vstack([-r[::-1], r, -r[::-1]])          # odd reflection keeps the ends at zero
    return chord + gaussian_filter1d(pad, sigma, axis=0, mode="nearest")[n:2 * n]


def refit_ring(pts):
    """Traced ring -> clean ring: corners kept, straight runs made straight, curves
    smoothed in proportion to their length (kills the JPEG's 8 px block wobble)."""
    P, perim = _resample(pts, STEP_PX)
    n = len(P)
    if perim < SMALL_RING_PX:
        return gaussian_filter1d(P, 0.6 / STEP_PX, axis=0, mode="wrap")
    Q = gaussian_filter1d(P, 1.0 / STEP_PX, axis=0, mode="wrap")
    k = int(round(CORNER_SPAN_PX / STEP_PX))
    a = Q - np.roll(Q, k, axis=0)
    b = np.roll(Q, -k, axis=0) - Q
    turn = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(axis=1))))
    corners = [i for i in range(n) if turn[i] > CORNER_DEG
               and turn[i] == max(turn[(i + j) % n] for j in range(-k, k + 1))]
    corners = [c for j, c in enumerate(corners) if j == 0 or c - corners[j - 1] > 1]
    if len(corners) < 2:
        return gaussian_filter1d(P, float(np.clip(perim / 40.0, 0.8, 3.0)) / STEP_PX, axis=0, mode="wrap")
    out = []
    for j, i0 in enumerate(corners):
        i1 = corners[(j + 1) % len(corners)]
        idx = np.arange(i0, i1 + 1) if i1 > i0 else np.arange(i0, i1 + n + 1) % n
        seg = P[idx]
        d = seg[-1] - seg[0]
        L = math.hypot(*d) or 1e-9
        sag = np.abs((seg[:, 0] - seg[0, 0]) * d[1] - (seg[:, 1] - seg[0, 1]) * d[0]).max() / L
        if len(seg) <= 3 or sag < LINE_TOL_PX:
            out.append(seg[:1])
        else:
            run_px = (len(seg) - 1) * STEP_PX
            out.append(_pinned_smooth(seg, float(np.clip(run_px / 12.0, 0.7, 4.0)) / STEP_PX)[:-1])
    return np.vstack(out)


def refit_poly(d):
    p = sg.Polygon(refit_ring(d["outer"]), [refit_ring(h) for h in d["holes"]]).buffer(0)
    return p.simplify(SIMPLIFY_PX)


def parts(g):
    return [p for p in getattr(g, "geoms", [g]) if not p.is_empty and p.area > 0]


# ------------------------------------------------------------------ 2D artwork
TRACE = json.loads((HERE / "traced.json").read_text())
raw_navy = unary_union([sg.Polygon(d["outer"], d["holes"]).buffer(0) for d in TRACE["navy"]])

shield_px = sg.Polygon(refit_ring(TRACE["shield"][0]["outer"])).buffer(0).simplify(SIMPLIFY_PX)
navy_px = unary_union([refit_poly(d) for d in TRACE["navy"]]).intersection(shield_px)
blue_px = unary_union([refit_poly(d) for d in TRACE["blue_under"]]).intersection(shield_px).difference(navy_px)
blue_px = unary_union([p for p in parts(blue_px.buffer(-0.3).buffer(0.3).difference(navy_px)) if p.area > 4.0])

# the cleanup must not move ink: areas stay within 1.5% of the raw trace
for _lbl, _raw, _new in (("navy", raw_navy, navy_px),):
    assert abs(_new.area - _raw.area) / _raw.area < 0.015, f"{_lbl} cleanup moved {(_new.area - _raw.area) / _raw.area:+.2%}"
assert len(parts(blue_px)) == 5, f"blue: {len(parts(blue_px))} shapes, expected sky + C I T Y"

_x0, _y0, _x1, _y1 = shield_px.bounds
K = CREST_H / (_y1 - _y0)                 # mm per source px, 1:1 for every shape
_cx, _cy = (_x0 + _x1) / 2, (_y0 + _y1) / 2


def to_mm(g):
    return affinity.affine_transform(g, [K, 0, 0, -K, -_cx * K, _cy * K])


shield = to_mm(shield_px)
navy = to_mm(navy_px)
blue = to_mm(blue_px)
white_field = shield.difference(navy).difference(blue)

# the two words, picked out of the trace for the print file's lettering modifiers
SANTA_CRUZ = sorted((p for p in parts(navy) if 15 < p.area < 45 and p.bounds[3] - p.bounds[1] > 11),
                    key=lambda p: p.centroid.x)
CITY = sorted(parts(blue), key=lambda p: p.area)[:-1]            # everything blue but the sky
CITY.sort(key=lambda p: p.centroid.x)
assert len(SANTA_CRUZ) == 9 and len(CITY) == 4, (len(SANTA_CRUZ), len(CITY))

# ---------------------------------------------------------- body, eyelet, hole
HOLE_Y = shield.bounds[3] + LOBE_R - LOBE_SINK
body = unary_union([shield, sg.Point(0, HOLE_Y).buffer(LOBE_R, 96)])
body = body.buffer(LOBE_BLEND, 48).buffer(-LOBE_BLEND, 48)        # fillets the lobe's two inside corners only
# the blend may not touch the crest outline anywhere but beside the lobe
_moved = body.difference(shield).difference(sg.Point(0, HOLE_Y).buffer(LOBE_R + LOBE_BLEND * 2.5))
assert _moved.area < 0.05, f"eyelet blend changed the crest outline: {_moved.area:.3f} mm2"
hole = sg.Point(0, HOLE_Y).buffer(HOLE_D / 2, 96)
base_2d = body.difference(hole)


# ------------------------------------------------------------------- 3D solids
def face_of(p):
    def wire(ring):
        return Wire.make_polygon([Vector(x, y, 0) for x, y in ring.coords[:-1]], close=True)
    f = Face(wire(p.exterior), [wire(r) for r in p.interiors])
    assert abs(f.area - p.area) < 1e-3 * max(p.area, 1.0), f"face area {f.area:.4f} != {p.area:.4f}"
    return f


def prisms(g, z0, h):
    return [Pos(0, 0, z0) * extrude(face_of(p), h, dir=(0, 0, 1)) for p in parts(g)]   # dir: clockwise rings would extrude down


def fitted_text(s, cap_h, max_w, y):
    t = Text(s, font_size=10, font="DejaVu Sans", font_style=FontStyle.BOLD)
    tb = t.bounding_box()
    k = min(cap_h / tb.size.Y, max_w / tb.size.X)
    return Pos(0, y) * scale(t, (k, k, 1))


# back (Sharks layout): number in the wide part of the shield, name above, years below
NUM_CAP, NAME_CAP, YEARS_CAP, BACK_GAP = 24.0, 9.0, 6.0, 3.0
NUM_Y = 3.0
_rows = [(KID_NAME.upper(), NAME_CAP, 46.0, NUM_Y + NUM_CAP / 2 + BACK_GAP + NAME_CAP / 2),
         (KID_NUMBER, NUM_CAP, 40.0, NUM_Y),
         (TEAM_YEARS, YEARS_CAP, 36.0, NUM_Y - NUM_CAP / 2 - BACK_GAP - YEARS_CAP / 2)]
back_2d = None
for _s, _cap, _w, _y in _rows:
    if not _s:
        continue
    _t = fitted_text(_s, _cap, _w, _y)
    _bb = _t.bounding_box()
    assert shield.buffer(-BACK_MARGIN).contains(sg.box(_bb.min.X, _bb.min.Y, _bb.max.X, _bb.max.Y)), \
        f"back text {_s!r} within {BACK_MARGIN} mm of the tag edge"
    back_2d = _t if back_2d is None else back_2d + _t
back_inlay = extrude(mirror(back_2d, Plane.YZ), INLAY_T, dir=(0, 0, 1))          # mirrored: reads from the back

white_body = extrude(face_of(base_2d), BASE_T, dir=(0, 0, 1)) - back_inlay
navy_art = prisms(navy, BASE_T, NAVY_T)
blue_art = prisms(blue, BASE_T, BLUE_T)
navy_body = Compound(navy_art + list(back_inlay.solids()))
blue_body = Compound(blue_art)

# ---------------------------------------------------------------------- checks
assert len(white_body.solids()) == 1, f"white body: {len(white_body.solids())} solids"
_bb = Compound([white_body, navy_body, blue_body]).bounding_box()
assert abs((shield.bounds[3] - shield.bounds[1]) - CREST_H) < 1e-6
assert abs(_bb.size.Z - Z_NAVY) < 1e-6 and abs(_bb.min.Z) < 1e-6
for _z, _lbl in ((BASE_T, "base"), (Z_BLUE, "blue top"), (Z_NAVY, "navy top"), (INLAY_T, "inlay")):
    _n = (_z - FIRST_LAYER) / LAYER
    assert abs(_n - round(_n)) < 1e-6, f"{_lbl} at {_z} is off the layer grid"
assert navy.intersection(blue).area < 1e-6, "navy and blue overlap"
assert abs(navy.area + blue.area + white_field.area - shield.area) < 1e-6, "inks do not tile the crest"
assert navy.difference(shield.buffer(1e-6)).area < 1e-6 and blue.difference(shield.buffer(1e-6)).area < 1e-6
assert sg.Point(0, HOLE_Y).buffer(HOLE_D / 2 + 1.0).intersection(shield).area < 1e-6, "hang hole crowds the crest"
assert LOBE_R - HOLE_D / 2 >= 3.0, "eyelet wall under 3 mm"

# what the nozzle will and will not hold: navy area narrower than each width (report only;
# source fidelity outranks printability, Brian 2026-08-07)
AUDIT = {w: navy.area - navy.buffer(-w / 2).buffer(w / 2).area for w in (0.30, 0.45, 0.60, 0.90)}

import trimesh  # noqa: E402

STEMS = {"white": white_body, "navy": navy_body, "blue": blue_body}
EXPECT = {"white": base_2d.area * BASE_T - back_inlay.volume,
          "navy": navy.area * NAVY_T + back_inlay.volume,
          "blue": blue.area * BLUE_T}
out_dir = HERE if os.environ.get("EXPORT") else SCRATCH
for _stem, _shape in STEMS.items():
    _path = out_dir / f"{NAME}-{_stem}.stl"
    export_stl(_shape, str(_path), tolerance=0.005, angular_tolerance=0.1)
    _m = trimesh.load_mesh(_path)
    assert _m.is_watertight, f"{_stem} STL not watertight"
    assert abs(_m.volume - EXPECT[_stem]) / EXPECT[_stem] < 0.005, \
        f"{_stem} volume {_m.volume:.1f} vs {EXPECT[_stem]:.1f} mm3"

def _d(g):
    return [{"outer": list(map(list, p.exterior.coords)), "holes": [list(map(list, r.coords)) for r in p.interiors]}
            for p in (parts(g) if not isinstance(g, list) else g)]


# 2D outlines in tag mm, beside the STLs: the print-file builder cuts its modifiers from these
(out_dir / f"{NAME}-2d.json").write_text(json.dumps({
    "k_mm_per_px": K, "hole": [0.0, HOLE_Y, HOLE_D], "layer": [FIRST_LAYER, LAYER],
    "z": {"base": BASE_T, "blue": Z_BLUE, "navy": Z_NAVY, "inlay": INLAY_T},
    "body": _d(body), "shield": _d(shield), "navy": _d(navy), "blue": _d(blue),
    "santa_cruz": _d(SANTA_CRUZ), "city": _d(CITY)}))

_b = body.bounds
print(f"{KID_NAME} {KID_NUMBER} {TEAM_YEARS}: tag {_b[2] - _b[0]:.2f} x {_b[3] - _b[1]:.2f} x {Z_NAVY:.2f} mm "
      f"({(_b[2] - _b[0]) / IN:.2f} x {(_b[3] - _b[1]) / IN:.2f} in), crest {shield.bounds[2] - shield.bounds[0]:.2f} x {CREST_H:.2f}, "
      f"{K:.4f} mm/px")
print(f"navy {len(parts(navy))} shapes {navy.area:.0f} mm2, blue {len(parts(blue))} shapes {blue.area:.0f} mm2, "
      f"white field {white_field.area:.0f} mm2; volumes " + ", ".join(f"{k} {v / 1000:.2f} cm3" for k, v in EXPECT.items()))
print("navy narrower than: " + ", ".join(f"{w:.2f} mm: {a:.2f} mm2" for w, a in AUDIT.items()))
print(f"all checks passed; STLs in {out_dir}")

if os.environ.get("SHOW"):
    from ocp_vscode import Camera, show
    show(white_body, navy_body, blue_body, names=["white", "navy", "blue"],
         colors=[COLOURS["white"], COLOURS["navy"], COLOURS["blue"]],
         reset_camera=Camera.RESET if os.environ["SHOW"] == "reset" else Camera.KEEP)
