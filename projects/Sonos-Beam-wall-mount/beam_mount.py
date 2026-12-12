#!/usr/bin/env python3
"""Sonos Beam wall mount: two identical arms plus a drill guide.

Each arm is ONE profile (wall plate up behind the speaker, arm forward under it, a raised pad under
the speaker's threaded socket) extruded ARM_W wide and printed lying on its side, so every layer
holds the whole L and the load runs along the layers (knowledge/printer-x2d.md, layer lines are the
weak direction). The Beam's two bottom sockets bolt down onto the pads with M5 screws from below.
The wall plates stand in the gap behind the speaker, and that gap is sized for an HDMI plug plus
its cable bend (Brian 2026-12-11).

Frames
  use frame    X along the wall, 0 = the arm's centre plane (the speaker socket sits on it)
               Y out from the wall, 0 = the wall
               Z up, 0 = the pad top = the plane of the Beam's socket rims
  print frame  the profile lies on the bed: x = Y_use, y = Z_use, z = X_use + ARM_W / 2

Run from the vault root:
  .venv/bin/python projects/Sonos-Beam-wall-mount/beam_mount.py
  SHOW=reset .venv/bin/python projects/Sonos-Beam-wall-mount/beam_mount.py   # push to the OCP viewer
"""
import json
import os
from pathlib import Path

import trimesh
from build123d import (Axis, Box, Circle, Plane, Polygon, Pos, RectangleRounded, Rot, SlotOverall, Vector, chamfer,
                       export_stl, extrude, fillet)

PROJECT = Path(__file__).resolve().parent

# ---- The Beam (Gen 1 and Gen 2 share these), from the research in brief.md. None is published by Sonos
# except the envelope, the weight and the socket depth: confirm the rest on the unit before the long print.
BEAM_W, BEAM_D, BEAM_H = 651.0, 100.0, 68.0   # feet to top
BEAM_KG = 2.88
HOLE_SPACING = 152.0            # socket centre to centre; the sources span 150 to 153
HOLE_FROM_REAR = 50.0           # the sockets sit on the depth centreline
THREAD_MAX = 12.7               # Sonos: 1/2 in socket depth
FOOT_STANDOFF = 2.5             # socket rim plane above the feet plane: NOT KNOWN, 2 to 4 expected
FOOT_Y, FOOT_W, FOOT_X0 = 11.0, 6.8, 73.5   # rear foot strip: centre from the rear edge, width, inner end from the centreline
RECESS_HALF_W, RECESS_H, RECESS_DEPTH = 72.0, 41.0, 23.5   # rear connector recess, open to the rear and the bottom
PORT_Z, HDMI_X = 20.0, 49.0     # port centres above the feet plane; HDMI (and power, mirrored) from the centreline

# ---- HDMI allowance: an ordinary moulded plug and a 6 mm cable bent at 4 diameters
PLUG_LEN, PLUG_W, CABLE_D, BEND_R = 45.0, 21.0, 6.0, 24.0

# ---- Decisions
GAP = 50.0                      # wall to the Beam's rear-most surface
ARM_W = 32.0                    # along the wall = the print height
PLATE_T = 14.0                  # wall plate thickness
PLATE_TOP = 60.0                # hidden behind the speaker (its top is at BEAM_H - FOOT_STANDOFF)
PAD_H = 6.0                     # pad above the arm top: clears the rear foot strip that crosses the arm
PAD_HALF = 20.0                 # pad reach each side of the socket, front to back
NOSE = 6.0                      # arm tip past the pad flat (the bullnose radius)
UNDER_WALL, UNDER_TIP = -24.0, -14.0   # arm underside at the wall and at the tip: deeper where the moment is
R_INSIDE = 12.0                 # plate to arm fillet
EDGE_CHAMFER = 1.0              # both side faces; the bed-side one also hides elephant foot

# Speaker bolt: M5 x 16 (or 10-32 x 5/8) with a flat washer, head sunk in the underside
BOLT_LEN, WASHER_T, WASHER_OD_MAX = 16.0, 1.0, 15.0
STACK = 7.0                     # plastic between the washer and the Beam
BOLT_HOLE = 5.5
SLOT = 2.5                      # each way along the wall: takes up the spacing doubt and drilling error
CB_W = WASHER_OD_MAX + 1.0      # counterbore, front to back
CB_L = CB_W + 2 * SLOT          # counterbore, along the wall

# Wall screws: #8 pan or washer head with a flat washer, on a FLAT seat in a counterbore. Not the vault's usual
# countersink: a countersunk head centres the arm on the screw and leaves nothing to adjust, and two supports
# 152 mm apart turn 1 mm of height error between the arms into 4 mm across the speaker's 651 mm. The clearance
# hole lets each arm be nudged NUDGE up or down before tightening, with a level laid across the two pads.
SCREW_Z = (17.0 - FOOT_STANDOFF, 51.0 - FOOT_STANDOFF)   # 17 mm in from the speaker's bottom and top edges
SCREW_D = 4.2                   # #8
SCREW_HOLE = 6.0
NUDGE = (SCREW_HOLE - SCREW_D) / 2
SCREW_CB = 13.0                 # takes a 7/16 in (11.1 mm) washer with the nudge to spare
FIX_T = 6.5                     # plate left under the head: the 1-1/4 in screws that come with drywall anchors still reach

# Drill guide: the speaker's own height, so its long edges are the speaker's top and bottom lines
GUIDE_T, GUIDE_MARGIN, GUIDE_HOLE = 1.5, 14.0, 3.2   # five 0.3 mm layers; 3.2 takes a pencil, an awl or a 1/8 in bit
GUIDE_W, GUIDE_H = HOLE_SPACING + 2 * GUIDE_MARGIN, BEAM_H

G = 9.80665


def y_hole(gap=GAP):
    return gap + HOLE_FROM_REAR


def y_tip(gap=GAP):
    return y_hole(gap) + PAD_HALF + NOSE


def under(y, gap=GAP, under_wall=UNDER_WALL, under_tip=UNDER_TIP):
    """Arm underside height at y from the wall."""
    return under_wall + (under_tip - under_wall) * y / y_tip(gap)


def _round(sk, at, r):
    return fillet(sk.vertices().sort_by_distance(Vector(at[0], at[1], 0))[0], r)


def arm(gap=GAP, under_wall=UNDER_WALL, under_tip=UNDER_TIP):
    """One arm in the print frame, lying on its side on z = 0."""
    yh, yt = y_hole(gap), y_tip(gap)
    pad0 = yh - PAD_HALF
    sk = Polygon((0, PLATE_TOP), (PLATE_T, PLATE_TOP), (PLATE_T, -PAD_H), (pad0, -PAD_H), (pad0, 0),
                 (yt, 0), (yt, under_tip), (0, under_wall), align=None)
    sk = _round(sk, (PLATE_T, -PAD_H), R_INSIDE)       # plate to arm
    sk = _round(sk, (pad0, -PAD_H), 2.0)               # foot of the pad step
    sk = _round(sk, (pad0, 0), 2.5)                    # every convex radius stays above EDGE_CHAMFER or the chamfer fails
    sk = _round(sk, (yt, 0), NOSE)                     # bullnose
    sk = _round(sk, (yt, under_tip), NOSE)
    sk = _round(sk, (0, under_wall), 2.5)
    sk = _round(sk, (0, PLATE_TOP), 2.0)
    sk = _round(sk, (PLATE_T, PLATE_TOP), 4.0)
    part = extrude(sk, amount=ARM_W, dir=(0, 0, 1))    # the outline runs clockwise, so name the direction
    part = chamfer(part.edges().group_by(Axis.Z)[0], EDGE_CHAMFER)
    part = chamfer(part.edges().group_by(Axis.Z)[-1], EDGE_CHAMFER)

    mid = ARM_W / 2
    # speaker bolt: a slot along the wall, right through, and a washer counterbore from the underside
    up = Plane(origin=(yh, 0, mid), x_dir=(0, 0, 1), z_dir=(0, 1, 0))
    part -= extrude(up * SlotOverall(BOLT_HOLE + 2 * SLOT, BOLT_HOLE), amount=60, both=True)
    down = Plane(origin=(yh, -STACK, mid), x_dir=(0, 0, 1), z_dir=(0, -1, 0))
    part -= extrude(down * SlotOverall(CB_L, CB_W), amount=60)
    # wall screws: clearance hole, then a flat-seat counterbore out to the room side
    for z in SCREW_Z:
        part -= extrude(Plane(origin=(-1, z, mid), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * Circle(SCREW_HOLE / 2), amount=PLATE_T + 2)
        part -= extrude(Plane(origin=(FIX_T, z, mid), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * Circle(SCREW_CB / 2), amount=PLATE_T)
    return part


def to_use(part):
    """Print frame to use frame: x -> Y, y -> Z, z -> X, the arm's centre plane on X = 0."""
    return Pos(-ARM_W / 2, 0, 0) * Rot(0, 0, 90) * Rot(90, 0, 0) * part


def guide():
    """Drill guide, flat on the bed: x along the wall, y up the wall, centred. Symmetric both ways, so it
    cannot go on upside down: its long edges are the speaker's top and bottom, the four holes are the
    wall screws, the notches are the speaker's centre line."""
    g = extrude(RectangleRounded(GUIDE_W, GUIDE_H, 4.0), amount=GUIDE_T)
    half = (SCREW_Z[1] - SCREW_Z[0]) / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            g -= Pos(sx * HOLE_SPACING / 2, sy * half, -1) * extrude(Circle(GUIDE_HOLE / 2), amount=GUIDE_T + 2)
    g -= Pos(0, 0, -1) * extrude(RectangleRounded(HOLE_SPACING - 2 * 18.0, GUIDE_H - 2 * 14.0, 6.0), amount=GUIDE_T + 2)   # window
    for sy in (-1, 1):
        g -= Pos(0, sy * GUIDE_H / 2, -1) * extrude(Circle(2.5), amount=GUIDE_T + 2)   # centre notches
    return g


def stresses(gap=GAP, under_wall=UNDER_WALL, under_tip=UNDER_TIP):
    """Sustained bending stress, MPa, for a SOLID section, half the Beam on each arm, load at the socket."""
    p = BEAM_KG * G / 2
    yh = y_hole(gap)
    out = {"load_per_arm_N": round(p, 2), "moment_at_wall_Nmm": round(p * yh, 0)}
    worst = 0.0
    y = PLATE_T + R_INSIDE
    while y < yh - PAD_HALF:
        t = -PAD_H - under(y, gap, under_wall, under_tip)
        worst = max(worst, p * (yh - y) / (ARM_W * t * t / 6))
        y += 1.0
    out["arm_max_MPa"] = round(worst, 2)
    # wall plate: the two screws share the couple about the plate's bottom edge in proportion to their height above it
    a = [z - under_wall for z in SCREW_Z]
    t_top = p * yh / (a[1] + a[0] ** 2 / a[1])
    t_low = t_top * a[0] / a[1]
    m = t_top * (SCREW_Z[1] - SCREW_Z[0])
    out["top_screw_tension_N"], out["low_screw_tension_N"] = round(t_top, 1), round(t_low, 1)
    out["plate_at_low_screw_MPa"] = round(m / ((ARM_W - SCREW_CB) * PLATE_T ** 2 / 6), 2)
    return out


def main():
    part = arm()
    used = to_use(part)
    yh, yt = y_hole(), y_tip()

    # ---- the solid itself
    assert part.is_valid and len(part.solids()) == 1, "the arm is not one valid solid"
    bb = part.bounding_box()
    assert abs(bb.min.X) < 1e-6 and abs(bb.max.X - yt) < 1e-6, (bb.min.X, bb.max.X)
    assert 0 <= bb.min.Y - UNDER_WALL < 0.5 and abs(bb.max.Y - PLATE_TOP) < 1e-6, (bb.min.Y, bb.max.Y)   # the rounded wall corner sits a hair above UNDER_WALL
    assert abs(bb.min.Z) < 1e-6 and abs(bb.max.Z - ARM_W) < 1e-6, (bb.min.Z, bb.max.Z)
    ub = used.bounding_box()
    assert abs(ub.min.X + ARM_W / 2) < 1e-6 and abs(ub.max.X - ARM_W / 2) < 1e-6 and abs(ub.min.Y) < 1e-6 \
        and abs(ub.max.Y - yt) < 1e-6 and abs(ub.max.Z - PLATE_TOP) < 1e-6, "to_use() does not land the arm in the use frame"

    # ---- the speaker bolt
    engagement = BOLT_LEN - WASHER_T - STACK
    assert 6.0 <= engagement <= 9.0 and engagement < THREAD_MAX, f"thread engagement {engagement}"
    arm_t_at_hole = -PAD_H - under(yh)
    head_room = arm_t_at_hole + PAD_H - STACK           # counterbore depth: an M5 cap head (5 mm) plus the washer must sink in it
    assert head_room >= 5.0 + WASHER_T + 1.0, f"the bolt head stands proud: counterbore {head_room:.2f} deep"
    assert (ARM_W - CB_L) / 2 >= 5.0, "counterbore side walls under 5 mm"
    assert PAD_HALF * 2 - 0 >= 30 and yh - PAD_HALF - GAP >= RECESS_DEPTH + 5, "the pad reaches back under the recess"

    # ---- the wall screws
    assert SCREW_Z[0] - SCREW_CB / 2 >= -PAD_H + R_INSIDE + 1.5, "the lower screw seat runs into the plate fillet"
    assert SCREW_Z[1] + SCREW_CB / 2 <= PLATE_TOP - 4.0 - 0.9, "the upper screw seat runs into the plate's rounded top"
    assert SCREW_CB >= 11.1 + 2 * NUDGE and (ARM_W - SCREW_CB) / 2 >= 8.0

    # ---- against the Beam, modelled around one socket (use frame, the socket on X = 0)
    beam = Pos(0, GAP + BEAM_D / 2, (BEAM_H - FOOT_STANDOFF) / 2) * Box(120, BEAM_D, BEAM_H - FOOT_STANDOFF)   # flat bottom on the socket plane
    foot_x0 = FOOT_X0 - HOLE_SPACING / 2               # the strip's inner end, from this socket, running outboard
    foot = Pos(foot_x0 + 30, GAP + FOOT_Y, -FOOT_STANDOFF / 2) * Box(60, FOOT_W, FOOT_STANDOFF)
    assert (used & beam).volume < 1e-3, "the arm cuts into the Beam"
    foot_gap = used.distance_to(foot)
    assert foot_gap >= 3.0, f"only {foot_gap:.2f} mm between the arm and the rear foot strip"
    pad_gap = used.distance_to(beam)
    assert pad_gap < 1e-6, "the pad does not touch the Beam"
    assert PLATE_TOP <= BEAM_H - FOOT_STANDOFF - 5.0, "the wall plate shows above the speaker"
    assert yt <= GAP + BEAM_D - 20.0, "the arm tip shows at the speaker's front"

    # ---- the HDMI plug: clear of the arm, its cable inboard of the wall plate, and room to turn before the wall
    plug_x = -(HOLE_SPACING / 2 - HDMI_X)              # inboard of this arm
    plug_side = (abs(plug_x) - PLUG_W / 2) - ARM_W / 2   # along the wall only: the plug is also well above the arm
    plug_out = PLUG_LEN - RECESS_DEPTH                 # plug end past the Beam's rear face
    plug = Pos(plug_x, GAP - plug_out / 2, PORT_Z - FOOT_STANDOFF) * Box(PLUG_W, plug_out, 10.0)   # the part out in the gap
    plug_gap = used.distance_to(plug)
    over_arm = Pos(0, GAP - plug_out / 2, PORT_Z - FOOT_STANDOFF) * Box(PLUG_W, plug_out, 10.0)    # the same plug if the port were right over the arm
    plug_gap_worst = used.distance_to(over_arm)
    assert plug_gap_worst >= 4.0, f"an HDMI plug over the arm would be {plug_gap_worst:.1f} mm from it"
    cable_side = (abs(plug_x) - CABLE_D / 2) - ARM_W / 2   # the cable's run up the wall passes inboard of the wall plate
    assert cable_side >= 3.0, f"the cable's run up the wall is {cable_side:.1f} mm from the wall plate"
    bend_room = GAP - plug_out - (BEND_R + CABLE_D / 2)
    assert bend_room >= 0.0, f"a {PLUG_LEN:g} mm plug cannot turn its cable in a {GAP:g} mm gap (short by {-bend_room:.1f})"

    # ---- strength, solid section
    s = stresses()
    assert s["arm_max_MPa"] <= 1.0 and s["plate_at_low_screw_MPa"] <= 1.0, s

    # ---- drill guide
    gd = guide()
    assert gd.is_valid and len(gd.solids()) == 1
    gb = gd.bounding_box()
    assert abs(gb.max.X - gb.min.X - GUIDE_W) < 1e-6 and abs(gb.max.Y - gb.min.Y - GUIDE_H) < 1e-6

    # ---- exports: <stem>.stl is the print frame, <stem>-model.stl the use frame for scenes
    out = {}
    for stem, shape in (("beam-mount-arm", part), ("beam-mount-arm-model", used), ("beam-mount-guide", gd)):
        path = PROJECT / f"{stem}.stl"
        export_stl(shape, str(path), tolerance=0.01, angular_tolerance=0.1)
        m = trimesh.load(path)
        assert m.is_watertight and m.is_winding_consistent, f"{stem}.stl is not watertight"
        out[stem] = {"volume_cm3": round(m.volume / 1000, 2), "size_mm": [round(float(v), 2) for v in m.extents]}
    assert abs(out["beam-mount-arm"]["volume_cm3"] - part.volume / 1000) < 0.05

    # ---- probe the exported meshes: every hole is open where a fastener goes and solid beside it
    half = (SCREW_Z[1] - SCREW_Z[0]) / 2
    probes = {
        "beam-mount-arm-model": {
            "solid": [(0, 5, 30), (0, 60, -12), (0, yh + 10, -3), (7, yh, -3), (CB_L / 2 + 2.5, yh, -10), (0, yh + CB_W / 2 + 2, -10)]
                     + [(4, 2, z) for z in SCREW_Z] + [(SCREW_CB / 2 + 1.5, 10, z) for z in SCREW_Z],
            "open": [(0, yh, -3), (SLOT, yh, -3), (-SLOT, yh, -3), (0, yh, -10), (CB_L / 2 - 1.5, yh, -10), (0, yh + CB_W / 2 - 1, -10),
                     (0, yh, under(yh) + 0.5)]
                    + [(0, 2, z) for z in SCREW_Z] + [(SCREW_CB / 2 - 1.5, 10, z) for z in SCREW_Z] + [(0, PLATE_T - 0.5, z) for z in SCREW_Z],
        },
        "beam-mount-guide": {
            "solid": [(HOLE_SPACING / 2, half + 8, GUIDE_T / 2), (0, GUIDE_H / 2 - 6, GUIDE_T / 2)],
            "open": [(sx * HOLE_SPACING / 2, sy * half, GUIDE_T / 2) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, GUIDE_T / 2)],
        },
    }
    for stem, sets in probes.items():
        m = trimesh.load(PROJECT / f"{stem}.stl")
        assert m.contains(sets["solid"]).all(), f"{stem}: a probe that should be in plastic is not: {m.contains(sets['solid'])}"
        assert not m.contains(sets["open"]).any(), f"{stem}: a hole is blocked: {m.contains(sets['open'])}"

    report = {
        "gap_mm": GAP, "speaker_front_from_wall_mm": GAP + BEAM_D, "socket_axis_from_wall_mm": yh, "arm_tip_from_wall_mm": yt,
        "arm_width_mm": ARM_W, "plate_mm": [ARM_W, PLATE_TOP - UNDER_WALL, PLATE_T], "pad_mm": [ARM_W, 2 * PAD_HALF, PAD_H],
        "screw_heights_above_socket_plane_mm": list(SCREW_Z), "wall_screw": f"#8, {SCREW_HOLE:g} mm hole, {NUDGE:g} mm nudge each way, {FIX_T:g} mm under the head", "bolt": f"M5 x {BOLT_LEN:g}, {engagement:g} mm in the socket",
        "counterbore_depth_mm": round(head_room, 2), "arm_to_foot_strip_mm": round(foot_gap, 2),
        "hdmi": {"plug_mm": PLUG_LEN, "plug_past_rear_face_mm": plug_out, "bend_radius_mm": BEND_R, "room_left_mm": round(bend_room, 2),
                 "plug_to_arm_along_wall_mm": round(plug_side, 2), "plug_to_arm_mm": round(plug_gap, 2),
                 "plug_to_arm_if_port_over_arm_mm": round(plug_gap_worst, 2), "cable_to_wall_plate_along_wall_mm": round(cable_side, 2)},
        "stress_solid": s, "stl": out,
    }
    (PROJECT / "beam-mount-cad.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))

    if os.environ.get("SHOW"):
        from ocp_vscode import Camera, show
        left = Pos(-HOLE_SPACING / 2, 0, 0) * used
        right = Pos(HOLE_SPACING / 2, 0, 0) * used
        show(left, right, names=["arm-left", "arm-right"],
             reset_camera=Camera.RESET if os.environ["SHOW"] == "reset" else Camera.KEEP)


if __name__ == "__main__":
    main()
