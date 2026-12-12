#!/usr/bin/env python3
"""Two variant models for the options page, in the use frame, into build/.

  arm-gap30-model.stl   the slim-gap arm: the same arm with 30 mm behind the speaker instead of 50
  one-piece-model.stl   the single-piece alternative: two flat-bottomed arms joined by a crossbar on the
                        socket line. A CONCEPT model for the pictures only: not sliced, no print file.

Every number comes from beam_mount.py; the few that are this file's own are named below. The one-piece
would print flat, undersides on the bed, so its wall plates stand up and carry their load ACROSS the layers.

Run from the vault root after beam_mount.py:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/concepts.py
"""
import json
import sys
from pathlib import Path

import trimesh
from build123d import Box, Pos, export_stl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import beam_mount as bm  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
BUILD = PROJECT / "build"

# ---- the slim-gap variant (choice 1 on the page) and the cable it needs
SLIM_GAP = 30.0
SLIM_PLUG_LEN, SLIM_CABLE_D, SLIM_BEND_R = 28.0, 4.0, 16.0   # a short-plug slim HDMI cable, bent at 4 diameters

# ---- the one-piece concept (choice 2 on the page)
FLAT_UNDER = -16.0                 # both arms get a flat underside here, so the part can lie on the bed
BAR_DEPTH = 20.0                   # crossbar, front to back, centred on the socket line
BAR_TOP = -bm.PAD_H                # level with the arm tops, so it clears the speaker like they do
BAR_INTO_ARM = 1.0                 # the bar runs this far into each arm, past the 1 mm edge chamfer, so the joint has no groove


def bend_room(gap, plug_len, cable_d, bend_r):
    """Wall to the outside of the cable after it has turned up: the same sum as beam_mount.main()."""
    return gap - (plug_len - bm.RECESS_DEPTH) - (bend_r + cable_d / 2)


def slim_arm():
    return bm.to_use(bm.arm(gap=SLIM_GAP))


def one_piece():
    flat = bm.to_use(bm.arm(under_wall=FLAT_UNDER, under_tip=FLAT_UNDER))
    half = bm.HOLE_SPACING / 2
    inboard = half - bm.ARM_W / 2                      # the arms' inboard faces
    bar = Pos(0, bm.y_hole(), (FLAT_UNDER + BAR_TOP) / 2) * Box(2 * (inboard + BAR_INTO_ARM), BAR_DEPTH, BAR_TOP - FLAT_UNDER)
    return Pos(-half, 0, 0) * flat + Pos(half, 0, 0) * flat + bar


def export(shape, stem):
    """Write build/<stem>.stl and prove it is one watertight solid."""
    assert shape.is_valid and len(shape.solids()) == 1, f"{stem} is not one valid solid"
    path = BUILD / f"{stem}.stl"
    export_stl(shape, str(path), tolerance=0.01, angular_tolerance=0.1)
    m = trimesh.load(path)
    assert m.is_watertight and m.is_winding_consistent and m.body_count == 1, f"{stem}.stl is not one watertight solid"
    assert abs(m.volume - shape.volume) < 50.0, f"{stem}.stl volume {m.volume:.0f} against {shape.volume:.0f}"
    return m


def main():
    BUILD.mkdir(exist_ok=True)
    yh = bm.y_hole()
    half = bm.HOLE_SPACING / 2

    # ---- slim-gap arm
    slim = export(slim_arm(), "arm-gap30-model")
    assert abs(slim.bounds[1][1] - bm.y_tip(SLIM_GAP)) < 1e-3 and abs(slim.bounds[1][2] - bm.PLATE_TOP) < 1e-3
    slim_room = bend_room(SLIM_GAP, SLIM_PLUG_LEN, SLIM_CABLE_D, SLIM_BEND_R)
    assert slim_room >= 0.0, f"the slim cable cannot turn in a {SLIM_GAP:g} mm gap"
    assert bend_room(SLIM_GAP, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R) < 0.0, "an ordinary plug fits the slim gap after all: the page says it does not"

    # ---- one piece
    one = export(one_piece(), "one-piece-model")
    assert abs(one.bounds[0][2] - FLAT_UNDER) < 1e-3, "the one-piece underside is not flat on the bed plane"
    assert BAR_TOP <= -bm.FOOT_STANDOFF - 3.0, "the crossbar reaches the speaker's feet"
    yz = [(yh, -11.0), (yh - BAR_DEPTH / 2 + 1, -7.0), (yh + BAR_DEPTH / 2 - 1, -15.0)]
    solid = [(x, y, z) for x in (0.0, 40.0, -40.0, half - bm.ARM_W / 2 - 0.5) for y, z in yz]
    open_ = [(sx * half, yh, z) for sx in (-1, 1) for z in (-3.0, -10.0, FLAT_UNDER + 0.5)]      # both bolt slots and washer pockets stay open
    open_ += [(0.0, yh - BAR_DEPTH / 2 - 1, -11.0), (0.0, yh + BAR_DEPTH / 2 + 1, -11.0), (0.0, yh, BAR_TOP + 1.0)]
    assert one.contains(solid).all() and not one.contains(open_).any(), "the crossbar is not where it should be"

    report = {
        "arm-gap30-model": {
            "gap_mm": SLIM_GAP, "speaker_front_from_wall_mm": SLIM_GAP + bm.BEAM_D, "arm_tip_from_wall_mm": bm.y_tip(SLIM_GAP),
            "size_mm": [round(float(v), 2) for v in slim.extents], "volume_cm3": round(slim.volume / 1000, 2),
            "cable": {"plug_mm": SLIM_PLUG_LEN, "cable_mm": SLIM_CABLE_D, "bend_radius_mm": SLIM_BEND_R,
                      "plug_past_rear_face_mm": SLIM_PLUG_LEN - bm.RECESS_DEPTH, "room_left_mm": round(slim_room, 2)},
            "ordinary_plug_short_by_mm": round(-bend_room(SLIM_GAP, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R), 2),
            "stress_solid": bm.stresses(gap=SLIM_GAP),
        },
        "one-piece-model": {
            "concept_only": True,
            "size_mm": [round(float(v), 2) for v in one.extents], "volume_cm3": round(one.volume / 1000, 2),
            "underside_mm": FLAT_UNDER, "crossbar_mm": [bm.HOLE_SPACING - bm.ARM_W, BAR_DEPTH, BAR_TOP - FLAT_UNDER],
            # the same sums as the two-arm design; printed flat, the plate figure is ACROSS the layers
            "stress_solid": bm.stresses(under_wall=FLAT_UNDER, under_tip=FLAT_UNDER),
        },
    }
    (BUILD / "concepts.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
