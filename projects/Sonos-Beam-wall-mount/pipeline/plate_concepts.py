#!/usr/bin/env python3
"""Round 2 concept models for the options page, in the use frame, into build/.

  plate-flat-model.stl         concept A: one piece on Sonos's layout (plate under the speaker, two upturned wall
                               flanges, an open cable notch between them, two raised bosses), printed lying FLAT
  plate-flat-gap30-model.stl   concept A with 30 mm behind the speaker instead of 50
  plate-standing-model.stl     concept B: the same idea shaped so it can print STANDING on one end without support

CONCEPT models for the page's pictures (Brian 2026-12-11: the HTML design comes before the model): nothing here is
sliced and no print file is written. Brian picked concept A on the page the same day, so plate_flat() and check_flat()
are also the geometry and the checks of the print model, ../beam_plate.py. Brian's direction: "device should be a single piece" and, of Sonos's own mount, "Use this design and
recreate it ... this is metal, so adjust accordingly for stregth". Sonos's plate is 638 mm long and the printer is
256 x 256 x 260 mm, so one piece is a shortened copy with the flanges moved in beside the bolts.

Frame (the same as scenes.py): X along the wall, Y out from the wall, Z up, Z = 0 the plane of the speaker's socket
rims. The speaker's feet plane is ZT = -bm.FOOT_STANDOFF; the plate's TOP face is that plane and the bosses rise to 0.
The speaker's numbers come from beam_mount.py; this file's own are named below.

Run from the vault root:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/plate_concepts.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from build123d import Axis, Box, Cone, Plane, Polygon, Pos, SlotOverall, Vector, chamfer, export_stl, extrude, fillet, loft

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beam_mount as bm  # noqa: E402
import concepts as cx  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
BUILD = PROJECT / "build"

PRINTER = {"bed_mm": 256.0, "height_mm": 260.0}           # Bambu X2D, main nozzle (CLAUDE.md)
SONOS = {"length_mm": 638.0, "depth_mm": 121.0, "height_mm": 31.0}   # Sonos's own Beam wall mount (brief.md)
SKIRT_MARGIN = 6.0                                        # bed left free on every side of a flat part, for the 2-loop skirt
ALONG, ACROSS = 2.0, 1.5                                  # MPa, sustained: knowledge/sustained-load-materials-x2d.md
E_NEW, CREEP = 2000.0, 3.0                                # MPa for PETG when new; long-term droop taken as 3 times (an estimate)
G = 9.80665
ZT = -bm.FOOT_STANDOFF                                    # plate top = the speaker's feet plane
FRONT_SETBACK = 4.0                                       # plate front edge back from the speaker's front face

# ---- both concepts: the speaker bolts and their bosses
BOSS_TOP = 18.0
BOLT_HOLE, BOLT_SLOT = 5.5, 2.5                           # slot width; each way along the wall for the spacing doubt
CSK_D = 10.4                                              # M5 flat head, 90 degrees, flush in the underside
BOLT_LEN = 20.0
SCREW_D, WASHER_D = 4.2, 11.1                             # #8 wall screw, 7/16 in washer
PLUG_T = 10.0                                             # HDMI plug thickness (scenes.py)

# ---- concept A, flat
A_HALF, A_T = 120.0, 10.0
A_R_FRONT = 30.0
A_CH_UNDER, A_CH_TOP = 3.0, 1.0
NOTCH_HALF, NOTCH_STRAIGHT, NOTCH_R = 62.0, 6.0, 5.0      # half-width at the wall; straight until this far past the rear face
FLANGE_T, FLANGE_UP, FLANGE_R = 8.0, 50.0, 8.0
GUSSET_X = ((88.0, 93.0), (115.0, 120.0))                 # each side of centre: clear of the plugs, the outer one an end cheek
GUSSET_BACK, GUSSET_UP = 4.0, 46.0                        # tip this far short of the speaker's rear face; height on the flange
A_SLOT_X, A_SLOT_UP, A_SLOT_L, SLOT_H = (74.0, 104.0), 34.0, 11.0, 5.5
A_BOSS_BASE = 24.0

# ---- concept B, standing on end
B_HALF = 125.0
B_T_WALL, B_T_FRONT, B_FLAT = 14.0, 5.0, 20.0             # underside: this deep to B_FLAT from the wall, then tapering to the front
B_FLANGE_UP, B_FILLET = 44.0, 16.0
B_EAR_START = 54.0                                        # where each ear starts to rise at 45 degrees
B_END_CHAMFER = 24.0
B_BOSS_BASE = BOSS_TOP + 2 * bm.FOOT_STANDOFF             # 45 degree sides
B_SLOT_X, B_SLOT_UP, B_SLOT_L = 108.0, 26.0, 14.0
OVERHANG_LIMIT = 47.0                                     # degrees from vertical: the 45 degree rule plus 2 for the mesh


def front(gap):
    return gap + bm.BEAM_D - FRONT_SETBACK


def y_hole(gap):
    return gap + bm.HOLE_FROM_REAR


def neck(gap):
    """Where the notch ends: under the front wall of the speaker's connector recess, as on Sonos's plate."""
    return gap + bm.RECESS_DEPTH


def round_at(sk, pts, r):
    return fillet([sk.vertices().sort_by_distance(Vector(x, y, 0))[0] for x, y in pts], r)


def bolt_cuts(part, gap, under_z, top_z):
    """Both speaker-bolt slots, each with a countersink in the underside."""
    depth = (CSK_D - BOLT_HOLE) / 2                       # 90 degree countersink
    for sx in (-1, 1):
        x, y = sx * bm.HOLE_SPACING / 2, y_hole(gap)
        part -= extrude(Pos(x, y, under_z - 1) * SlotOverall(BOLT_HOLE + 2 * BOLT_SLOT, BOLT_HOLE), amount=top_z - under_z + 2, dir=(0, 0, 1))
        low = Pos(x, y, under_z - 0.5) * SlotOverall(CSK_D + 1.0 + 2 * BOLT_SLOT, CSK_D + 1.0)       # the cone carried 0.5 below the face
        high = Pos(x, y, under_z + depth) * SlotOverall(BOLT_HOLE + 2 * BOLT_SLOT, BOLT_HOLE)
        part -= loft([low, high])
    return part


def wall_slot(x, z, length):
    plane = Plane(origin=(x, -1, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(plane * SlotOverall(length, SLOT_H), amount=B_T_WALL + 2, dir=(0, 1, 0))


# ------------------------------------------------------------------ concept A
def plate_flat(gap=bm.GAP):
    f, nk, ns = front(gap), neck(gap), gap + NOTCH_STRAIGHT
    nn = NOTCH_HALF - (nk - ns)                           # notch half-width at the neck line, after the 45 degree sides
    sk = Polygon((-A_HALF, 0), (-NOTCH_HALF, 0), (-NOTCH_HALF, ns), (-nn, nk), (nn, nk), (NOTCH_HALF, ns), (NOTCH_HALF, 0),
                 (A_HALF, 0), (A_HALF, f), (-A_HALF, f))
    sk = round_at(sk, [(A_HALF, f), (-A_HALF, f)], A_R_FRONT)
    sk = round_at(sk, [(NOTCH_HALF, ns), (-NOTCH_HALF, ns), (nn, nk), (-nn, nk)], NOTCH_R)
    part = Pos(0, 0, ZT - A_T) * extrude(sk, amount=A_T, dir=(0, 0, 1))
    for sx in (-1, 1):
        fl = Box(A_HALF - NOTCH_HALF, FLANGE_T, A_T + FLANGE_UP)
        fl = fillet(fl.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], FLANGE_R)
        part += Pos(sx * (A_HALF + NOTCH_HALF) / 2, FLANGE_T / 2, ZT - A_T + (A_T + FLANGE_UP) / 2) * fl

    def level(z):
        return [(e, e.bounding_box()) for e in part.edges() if abs(e.bounding_box().min.Z - z) < 1e-4 and abs(e.bounding_box().max.Z - z) < 1e-4]

    def in_notch(bb):
        return bb.max.X <= NOTCH_HALF + 1e-3 and bb.min.X >= -NOTCH_HALF - 1e-3 and bb.max.Y <= nk + 1e-3

    under = [e for e, bb in level(ZT - A_T) if bb.max.Y > 1e-3 and not in_notch(bb)]          # the ends, the corner arcs, the front
    assert len(under) == 5, f"underside chamfer chain has {len(under)} edges, expected 5"
    part = chamfer(under, A_CH_UNDER)
    top = [e for e, bb in level(ZT) if not in_notch(bb) and not (abs(bb.min.Y - FLANGE_T) < 1e-3 and abs(bb.max.Y - FLANGE_T) < 1e-3)]
    assert len(top) == 5, f"top chamfer chain has {len(top)} edges, expected 5"
    part = chamfer(top, A_CH_TOP)

    tip = gap - GUSSET_BACK
    tri = Polygon((FLANGE_T - 1, ZT - 1), (tip, ZT - 1), (tip, ZT), (FLANGE_T, ZT + GUSSET_UP), (FLANGE_T - 1, ZT + GUSSET_UP))
    for sx in (-1, 1):
        for a, b in GUSSET_X:
            plane = Plane(origin=(a if sx > 0 else -b, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))   # local x = Y, local y = Z
            part += extrude(plane * tri, amount=b - a, dir=(1, 0, 0))
        part += Pos(sx * bm.HOLE_SPACING / 2, y_hole(gap), ZT + bm.FOOT_STANDOFF / 2) * Cone(A_BOSS_BASE / 2, BOSS_TOP / 2, bm.FOOT_STANDOFF)
    part = bolt_cuts(part, gap, ZT - A_T, 0.0)
    for sx in (-1, 1):
        for x in A_SLOT_X:
            part -= wall_slot(sx * x, ZT + A_SLOT_UP, A_SLOT_L)
    return part


# ------------------------------------------------------------------ concept B
def b_thickness(y, gap=bm.GAP):
    """Plate thickness of the standing concept at y from the wall."""
    if y <= B_FLAT:
        return B_T_WALL
    return B_T_WALL - (B_T_WALL - B_T_FRONT) * (y - B_FLAT) / (front(gap) - B_FLAT)


def plate_standing(gap=bm.GAP):
    f = front(gap)
    yz = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))                                 # local x = Y, local y = Z
    wedge = Polygon((0, ZT - B_T_WALL), (B_FLAT, ZT - B_T_WALL), (f, ZT - B_T_FRONT), (f, ZT), (0, ZT))
    ell = Polygon((0, ZT - B_T_WALL), (B_FLAT, ZT - B_T_WALL), (f, ZT - B_T_FRONT), (f, ZT), (FLANGE_T, ZT),
                  (FLANGE_T, ZT + B_FLANGE_UP), (0, ZT + B_FLANGE_UP))
    ell = round_at(ell, [(FLANGE_T, ZT)], B_FILLET)
    part = Pos(-B_EAR_START, 0, 0) * extrude(yz * wedge, amount=2 * B_EAR_START, dir=(1, 0, 0))    # the middle: plate only
    xz = Plane(origin=(0, f + 1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))                            # local x = X, local y = Z
    for sx in (-1, 1):
        end = extrude(yz * ell, amount=B_HALF - B_EAR_START, dir=(1, 0, 0))                        # X 0 to 71, moved below
        end = Pos(B_EAR_START if sx > 0 else -B_HALF, 0, 0) * end
        # the ear: everything above the 45 degree plane through (X = +-B_EAR_START, Z = ZT) goes
        above = Polygon((sx * (B_EAR_START - 20), ZT - 20), (sx * (B_EAR_START + 100), ZT + 100), (sx * (B_EAR_START - 20), ZT + 100))
        end -= extrude(xz * above, amount=f + 2, dir=(0, -1, 0))
        part += end
    # the notch: a V open to the wall, its ends 45 degree planes so the upper half can start on the lower one
    part -= Pos(0, 0, ZT - 30) * extrude(Polygon((-(NOTCH_HALF + 1), -1), (NOTCH_HALF + 1, -1), (NOTCH_HALF - gap, gap), (-(NOTCH_HALF - gap), gap)),
                                         amount=120, dir=(0, 0, 1))
    for sx in (-1, 1):                                    # the front corners: a rounded end cannot start on the bed
        c = B_END_CHAMFER
        part -= Pos(0, 0, ZT - 30) * extrude(Polygon((sx * (B_HALF - c - 1), f + 1), (sx * (B_HALF + 1), f - c - 1), (sx * (B_HALF + 1), f + 1)),
                                             amount=120, dir=(0, 0, 1))
        part += Pos(sx * bm.HOLE_SPACING / 2, y_hole(gap), ZT + bm.FOOT_STANDOFF / 2) * Cone(B_BOSS_BASE / 2, BOSS_TOP / 2, bm.FOOT_STANDOFF)
    part = bolt_cuts(part, gap, ZT - b_thickness(y_hole(gap), gap), 0.0)
    for sx in (-1, 1):
        part -= wall_slot(sx * B_SLOT_X, ZT + B_SLOT_UP, B_SLOT_L)
    return part


# ------------------------------------------------------------------ checks and figures
def export(shape, stem):
    """Write build/<stem>.stl and prove it is one watertight solid."""
    valid = shape.is_valid() if callable(shape.is_valid) else shape.is_valid
    assert valid and len(shape.solids()) == 1, f"{stem} is not one valid solid ({len(shape.solids())} solids)"
    path = BUILD / f"{stem}.stl"
    export_stl(shape, str(path), tolerance=0.01, angular_tolerance=0.1)
    m = trimesh.load(path)
    assert m.is_watertight and m.is_winding_consistent and m.body_count == 1, f"{stem}.stl is not one watertight solid"
    assert abs(m.volume - shape.volume) < 50.0, f"{stem}.stl volume {m.volume:.0f} against {shape.volume:.0f}"
    return m


def bend_room(gap, plug_len, cable_d, bend_r):
    return gap - (plug_len - bm.RECESS_DEPTH) - (bend_r + cable_d / 2)


def plugs(shape, gap, plug_len=bm.PLUG_LEN):
    """Smallest distance from the HDMI plug, and the mirrored power plug, to the solid: the part of each out in the gap."""
    out = plug_len - bm.RECESS_DEPTH
    return min(shape.distance_to(Pos(sx * bm.HDMI_X, gap - out / 2, ZT + bm.PORT_Z) * Box(bm.PLUG_W, out, PLUG_T)) for sx in (-1, 1))


def feet_points(gap, z):
    ys = (gap + bm.FOOT_Y, gap + bm.BEAM_D - bm.FOOT_Y)                  # rear strip, front strip
    return [(sx * x, y, z) for sx in (-1, 1) for x in (bm.FOOT_X0 + 1.5, 85.0, 100.0) for y in ys]


def stress_flat(gap):
    w, yh, tip = bm.BEAM_KG * G, y_hole(gap), gap - GUSSET_BACK
    b = 2 * (A_HALF - NOTCH_HALF)                                        # both flange zones
    pull = w * yh / (A_T + A_SLOT_UP)                                    # all wall screws; the pivot is the plate underside at the wall
    plate = 6 * w * (yh - tip) / (b * A_T ** 2)                          # in plane, at the gusset tips
    m_i = w * yh - pull * A_T                                            # on the plane of the plate top, ACROSS the layers
    gus_w = sum(b_ - a_ for a_, b_ in GUSSET_X) * 2                      # all four gussets, along the wall
    a1, y1 = b * FLANGE_T, FLANGE_T / 2
    a2, y2 = gus_w * (tip - FLANGE_T), (FLANGE_T + tip) / 2
    yc = (a1 * y1 + a2 * y2) / (a1 + a2)
    inertia = b * FLANGE_T ** 3 / 12 + a1 * (yc - y1) ** 2 + gus_w * (tip - FLANGE_T) ** 3 / 12 + a2 * (y2 - yc) ** 2
    root = m_i * (tip - yc) / inertia + w / (a1 + a2)                    # tension at the gusset tips
    bare = 6 * m_i / (b * FLANGE_T ** 2) + w / a1                        # the same corner with no gussets
    i_plate, arm = b * A_T ** 3 / 12, yh - tip
    droop = w * arm ** 3 / (3 * E_NEW * i_plate) + w * arm ** 2 / (2 * E_NEW * i_plate) * (front(gap) - yh)
    return {"plate_in_plane_mpa": round(plate, 2), "flange_root_across_layers_mpa": round(root, 2),
            "flange_root_across_layers_no_gussets_mpa": round(bare, 2), "limit_along_mpa": ALONG, "limit_across_mpa": ACROSS}, \
        round(pull / (2 * len(A_SLOT_X)), 1), {"front_edge_new_mm": round(droop, 2), "front_edge_creep_mm": round(droop * CREEP, 2)}


def stress_standing(gap):
    w, yh = bm.BEAM_KG * G, y_hole(gap)
    pull = w * yh / (B_T_WALL + B_SLOT_UP)
    y_f = FLANGE_T + B_FILLET                                            # where the fillet meets the plate top
    b_plate = 2 * (B_HALF - (NOTCH_HALF - y_f))
    plate = 6 * w * (yh - y_f) / (b_plate * b_thickness(y_f, gap) ** 2)
    b_ear = 2 * (B_HALF - (B_EAR_START + B_FILLET))
    ear = 6 * pull * (B_SLOT_UP - B_FILLET) / (b_ear * FLANGE_T ** 2)
    return {"plate_along_layers_mpa": round(plate, 2), "ear_along_layers_mpa": round(ear, 2), "limit_along_mpa": ALONG}, round(pull / 2, 1)


def overhangs(m, masks):
    """In the standing print (+X up): the worst downward-facing facet, as degrees from vertical, outside the bed face and the masks."""
    n, c, area = m.face_normals, m.triangles_center, m.area_faces
    down = -n[:, 0]
    bed = np.all(np.abs(m.triangles[:, :, 0] + B_HALF) < 1e-6, axis=1)
    masked = np.zeros(len(n), dtype=bool)
    for lo, hi in masks:
        masked |= np.all((c >= np.array(lo)) & (c <= np.array(hi)), axis=1)
    ok = ~bed & ~masked & (down > 1e-9)
    worst = float(np.degrees(np.arcsin(np.clip(down[ok].max(), -1, 1)))) if ok.any() else 0.0   # 90 = a flat ceiling, 45 = the rule
    return worst, float(area[masked & (down > math.sin(math.radians(OVERHANG_LIMIT)))].sum())


def check_flat(shape, m, gap, key, stem):
    """Every check of the flat concept on its solid and its use-frame mesh, and its entry for the report. key "A" is
    the design at an ordinary plug's gap, "A30" the slim-gap variant with its slim plug. ../beam_plate.py, the print
    model, runs these same checks on what it releases."""
    half = bm.HOLE_SPACING / 2
    engage = BOLT_LEN - (A_T + bm.FOOT_STANDOFF)
    assert 6.0 <= engage <= bm.THREAD_MAX - 1.0, f"an M5 x {BOLT_LEN:g} gives {engage:g} mm of thread in the socket"
    f, tip = front(gap), gap - GUSSET_BACK
    size = m.extents
    assert np.allclose(size, (2 * A_HALF, f, A_T + FLANGE_UP), atol=1e-3), f"{stem} is {size}"
    assert abs(m.bounds[0][2] - (ZT - A_T)) < 1e-3 and abs(m.bounds[1][2] - (ZT + FLANGE_UP)) < 1e-3
    margin = (PRINTER["bed_mm"] - max(size[0], size[1])) / 2
    assert margin >= SKIRT_MARGIN and size[2] <= PRINTER["height_mm"], f"{stem} does not fit the bed flat with the skirt"
    # the plugs and the cables
    plug_gap = plugs(shape, gap) if key == "A" else plugs(shape, gap, cx.SLIM_PLUG_LEN)
    sideways = GUSSET_X[0][0] - (bm.HDMI_X + bm.PLUG_W / 2)
    assert plug_gap >= 5.0 and sideways >= 15.0, f"{stem}: plug {plug_gap:.1f} mm from the solid, {sideways:.1f} mm from a gusset"
    reach = bm.HDMI_X + bm.CABLE_D / 2 + 3.0
    drop = [(x, 5.0, z) for x in (-reach, -bm.HDMI_X, 0.0, bm.HDMI_X, reach) for z in (ZT - A_T + 0.5, ZT - 0.5, ZT + 20.0)]
    assert not m.contains(drop).any(), f"{stem}: the notch is not open where the cables drop"
    room = bend_room(gap, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)
    slim_room = bend_room(gap, cx.SLIM_PLUG_LEN, cx.SLIM_CABLE_D, cx.SLIM_BEND_R)
    assert (room >= 0.0) if key == "A" else (room < 0.0 <= slim_room), f"{stem}: bend room {room:g}, slim {slim_room:g}"
    # the speaker on it
    assert m.contains(feet_points(gap, ZT - 0.6)).all(), f"{stem}: a foot strip is not over the plate"
    assert not m.contains(feet_points(gap, ZT + 0.6)).any(), f"{stem}: something stands where a foot strip sits"
    assert gap - tip >= 3.0, f"{stem}: gusset tips {gap - tip:g} mm from the speaker's rear face"
    body = Pos(0, gap + bm.BEAM_D / 2, bm.BEAM_H / 2) * Box(bm.BEAM_W, bm.BEAM_D, bm.BEAM_H)       # the speaker above the socket plane
    touch = shape.distance_to(body)
    assert touch < 1e-6 and (shape & Pos(0, 0, 0.05) * body).volume < 1e-6, f"{stem}: the bosses do not just touch the speaker"
    boss = [(sx * half + dx, y_hole(gap) + dy, -0.3) for sx in (-1, 1) for dx, dy in ((0.0, 6.0), (0.0, -6.0), (BOSS_TOP / 2 - 0.8, 0.0))]
    hole = [(sx * half + dx, y_hole(gap), z) for sx in (-1, 1) for dx in (-BOLT_SLOT, 0.0, BOLT_SLOT) for z in (-0.3, ZT - A_T / 2, ZT - A_T + 0.3)]
    assert m.contains(boss).all() and not m.contains(hole).any(), f"{stem}: a boss or its bolt slot is not where it should be"
    # the wall screws
    travel = (A_SLOT_L - SCREW_D) / 2
    for x in A_SLOT_X:
        lo, hi = x - travel - WASHER_D / 2, x + travel + WASHER_D / 2
        assert lo >= NOTCH_HALF + 1.5 and hi <= A_HALF - 1.5, f"{stem}: a washer at {x:g} leaves the flange"
        for a, b in GUSSET_X:
            assert hi <= a - 1.5 or lo >= b + 1.5, f"{stem}: a washer at {x:g} is within 1.5 mm of the gusset at {a:g}"
    slots = [(sx * x + dx, y, ZT + A_SLOT_UP) for sx in (-1, 1) for x in A_SLOT_X for dx in (-travel, 0.0, travel) for y in (0.5, FLANGE_T - 0.5)]
    assert not m.contains(slots).any(), f"{stem}: a wall-screw slot is blocked"
    stress, pull, droop = stress_flat(gap)
    assert stress["plate_in_plane_mpa"] <= ALONG / 2 and stress["flange_root_across_layers_mpa"] <= (0.5 if key == "A" else ACROSS / 2)
    return {
        "concept": "flat", "gap_mm": gap, "speaker_front_from_wall_mm": gap + bm.BEAM_D,
        "length_mm": round(float(size[0]), 2), "depth_mm": round(float(size[1]), 2), "height_mm": round(float(size[2]), 2),
        "plate_t_mm": A_T, "flange_t_mm": FLANGE_T, "flange_above_plate_mm": FLANGE_UP, "wall_screws": 2 * len(A_SLOT_X),
        "volume_cm3": round(m.volume / 1000, 1),
        "print": {"orientation": "flat, plate underside on the bed", "footprint_mm": [round(float(size[0]), 1), round(float(size[1]), 1)],
                  "height_mm": round(float(size[2]), 1), "bed_margin_mm": round(float(margin), 1)},
        "stress": stress, "screw_pull_each_n": pull, "droop": droop,
        "hdmi": {"plug_to_solid_mm": round(plug_gap, 1), "plug_to_gusset_sideways_mm": sideways, "bend_room_mm": round(room, 2),
                 "slim_plug_bend_room_mm": round(slim_room, 2), "gusset_tip_to_rear_face_mm": gap - tip},
        "bolt": {"length_mm": BOLT_LEN, "engagement_mm": engage, "slot_each_way_mm": BOLT_SLOT},
    }


def main():
    BUILD.mkdir(exist_ok=True)
    report = {"printer": dict(PRINTER, diagonal_mm=round(math.sqrt(2 * PRINTER["bed_mm"] ** 2 + PRINTER["height_mm"] ** 2), 1)), "sonos": SONOS}
    half = bm.HOLE_SPACING / 2
    slim = cx.SLIM_GAP

    # ---- concept A at both gaps
    for key, stem, gap in (("A", "plate-flat-model", bm.GAP), ("A30", "plate-flat-gap30-model", slim)):
        shape = plate_flat(gap)
        report[key] = check_flat(shape, export(shape, stem), gap, key, stem)

    # ---- concept B
    gap = bm.GAP
    shape = plate_standing(gap)
    m = export(shape, "plate-standing-model")
    f, size = front(gap), m.extents
    assert np.allclose(size, (2 * B_HALF, f, B_T_WALL + B_FLANGE_UP), atol=1e-3), f"plate-standing-model is {size}"
    assert size[0] <= PRINTER["height_mm"] - 5.0 and max(size[1], size[2]) <= PRINTER["bed_mm"] - 2 * SKIRT_MARGIN, "the standing concept does not fit"
    yh, zu = y_hole(gap), ZT - b_thickness(y_hole(gap), gap)
    masks = [((sx * half - 9, yh - 7, zu - 2), (sx * half + 9, yh + 7, 0.5)) for sx in (-1, 1)]          # bolt slots and countersinks
    masks += [((sx * B_SLOT_X - B_SLOT_L / 2 - 1, -1, ZT + B_SLOT_UP - SLOT_H), (sx * B_SLOT_X + B_SLOT_L / 2 + 1, FLANGE_T + 1, ZT + B_SLOT_UP + SLOT_H)) for sx in (-1, 1)]
    worst, masked_area = overhangs(m, masks)
    assert worst <= OVERHANG_LIMIT, f"the standing concept has a {worst:.1f} degree overhang"
    plug_gap = plugs(shape, gap)
    assert plug_gap >= 5.0, f"standing: plug {plug_gap:.1f} mm from the solid"
    reach = bm.HDMI_X + bm.CABLE_D / 2 + 3.0
    y_drop = (bm.PLUG_LEN - bm.RECESS_DEPTH)                                # the cable's bend, going down, meets the plate plane here:
    turn = math.acos(1 - (bm.PORT_Z - bm.CABLE_D / 2) / bm.BEND_R)          # the angle turned when its underside reaches the plate top
    y_drop = gap - y_drop - bm.BEND_R * math.sin(turn)
    drop = [(x, y_drop, z) for x in (-reach, -bm.HDMI_X, 0.0, bm.HDMI_X, reach) for z in (ZT - 12.0, ZT - 0.5, ZT + 20.0)]
    assert not m.contains(drop).any(), f"standing: the V notch is not open where the cables drop (y = {y_drop:.1f})"
    assert m.contains(feet_points(gap, ZT - 0.6)).all() and not m.contains(feet_points(gap, ZT + 0.6)).any(), "standing: the feet are not on the plate"
    body = Pos(0, gap + bm.BEAM_D / 2, bm.BEAM_H / 2) * Box(bm.BEAM_W, bm.BEAM_D, bm.BEAM_H)
    assert shape.distance_to(body) < 1e-6 and (shape & Pos(0, 0, 0.05) * body).volume < 1e-6, "standing: the bosses do not just touch the speaker"
    travel = (B_SLOT_L - SCREW_D) / 2
    ear_edge = B_EAR_START + (B_SLOT_UP + WASHER_D / 2 + (SLOT_H - SCREW_D) / 2)     # where the ear is as tall as the washer's top
    assert B_SLOT_X - travel - WASHER_D / 2 >= ear_edge + 1.5, "standing: a washer hangs over the ear's sloped edge"
    slots = [(sx * B_SLOT_X + dx, y, ZT + B_SLOT_UP) for sx in (-1, 1) for dx in (-travel, 0.0, travel) for y in (0.5, FLANGE_T - 0.5)]
    assert not m.contains(slots).any(), "standing: a wall-screw slot is blocked"
    stress, pull = stress_standing(gap)
    assert max(stress["plate_along_layers_mpa"], stress["ear_along_layers_mpa"]) <= ALONG / 2
    engage_b = BOLT_LEN - (b_thickness(yh, gap) + bm.FOOT_STANDOFF)
    assert 6.0 <= engage_b <= bm.THREAD_MAX - 1.0
    report["B"] = {
        "concept": "standing", "gap_mm": gap, "speaker_front_from_wall_mm": gap + bm.BEAM_D,
        "length_mm": round(float(size[0]), 2), "depth_mm": round(float(size[1]), 2), "height_mm": round(float(size[2]), 2),
        "plate_t_wall_mm": B_T_WALL, "plate_t_front_mm": B_T_FRONT, "flange_t_mm": FLANGE_T, "flange_above_plate_mm": B_FLANGE_UP, "wall_screws": 2,
        "volume_cm3": round(m.volume / 1000, 1),
        "print": {"orientation": "standing on one end, X vertical", "footprint_mm": [round(float(size[1]), 1), round(float(size[2]), 1)],
                  "height_mm": round(float(size[0]), 1), "height_to_spare_mm": round(PRINTER["height_mm"] - float(size[0]), 1),
                  "worst_overhang_deg_from_vertical": round(worst, 1), "masked_hole_arch_area_mm2": round(masked_area, 1)},
        "stress": stress, "screw_pull_each_n": pull,
        "hdmi": {"plug_to_solid_mm": round(plug_gap, 1), "bend_room_mm": round(bend_room(gap, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R), 2),
                 "cable_meets_plate_plane_at_y_mm": round(y_drop, 1), "notch_half_width_there_mm": round(NOTCH_HALF - y_drop, 1)},
        "bolt": {"length_mm": BOLT_LEN, "engagement_mm": round(engage_b, 1), "slot_each_way_mm": BOLT_SLOT},
    }
    (BUILD / "plate-concepts.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
