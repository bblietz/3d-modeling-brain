#!/usr/bin/env python3
"""Sonos Beam wall mount: the print model. ONE piece on the layout of Sonos's own mount.

A flat plate under the speaker, two upturned wall flanges braced by gussets, an open cable notch between the flanges
and two raised bosses under the speaker's sockets. Two M5 flat-head screws come up through the bosses into the
speaker; four #8 screws hold the flanges to the wall. Brian picked it on the round 2 options page on 2026-12-11
("Yes, recommended"): one piece printed flat, 50 mm behind the speaker for the HDMI plug, PETG Basic black.

The geometry and its fit checks are the pictured concept A: pipeline/plate_concepts.py's plate_flat() and
check_flat(), on the speaker's numbers in beam_mount.py (the round 1 draft, kept for them). Nothing is redrawn here,
so the part that prints is the part on the page. This file builds it, runs every fit check on it again, adds the
checks that belong to the print (the layer grid, the bed, overhangs) and writes

  beam-mount-plate.stl        the print frame
  beam-mount-plate-cad.json   what was built and checked
  build/plate-flat-model.stl  the same solid in the use frame (the page's pictures are rendered from it)

Frames
  use frame    X along the wall, Y out from the wall (0 = the wall), Z up, Z = 0 the speaker's socket rims
  print frame  the use frame turned half a turn about Z and set down on its underside:
               x = -X, y = front - Y, z = Z + boss height + plate thickness.
               The wall face is at the back of the bed, where the seam goes (pipeline/make_print_3mf.py).

The speaker's numbers are still the researched ones, NOT Brian's measurements (MEASURED below): the socket spacing,
the socket's distance from the rear face, the step from the feet to the socket rims and the HDMI plug length. Put
his numbers in beam_mount.py and run this again, then pipeline/make_print_3mf.py. The step goes in rounded DOWN to
a whole number of layers (LAYER), so that the printed boss is never taller than the step.

Run from the vault root:
  .venv/bin/python projects/Sonos-Beam-wall-mount/beam_plate.py
  SHOW=reset .venv/bin/python projects/Sonos-Beam-wall-mount/beam_plate.py   # push to the OCP viewer
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import trimesh
from build123d import Pos, Rot

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "pipeline"))
import beam_mount as bm  # noqa: E402
import plate_concepts as pc  # noqa: E402

MEASURED = False                 # True once Brian's four measurements are in beam_mount.py
PICK = "Brian 2026-12-11, 'Yes, recommended': one piece printed flat, 50 mm behind the speaker, PETG Basic black"
STL = "beam-mount-plate.stl"
CAD = "beam-mount-plate-cad.json"
USE_STEM = "plate-flat-model"    # build/<this>.stl, the use frame

# ---- the print
LAYER = 0.25                     # the plate top (10.0), the boss tops (12.5) and the flange tops (60.0) are whole layers.
#                                  At the 0.30 of the stock process the plate would print 9.9 and the bosses 2.7 tall.
PETG_DENSITY = 1.25              # g/cm3, Bambu PETG Basic
BED_CONTACT_MIN = 0.6            # of the 240 x 146 box: the notch and the chamfer band take the rest
BIT_R = 6.0                      # a magnetic bit holder: it has to reach every wall screw past the gussets


def to_print(x, y, z, gap=bm.GAP):
    """A use-frame point in the print frame."""
    return -x, pc.front(gap) - y, z - (pc.ZT - pc.A_T)


def print_matrix(gap=bm.GAP):
    t = trimesh.transformations.rotation_matrix(math.pi, [0, 0, 1])
    t[:3, 3] = (0.0, pc.front(gap), -(pc.ZT - pc.A_T))
    return t


def slot_ceilings(gap=bm.GAP):
    """Print-frame boxes (lo, hi) round the upper half of each wall-screw slot: the only ceilings of the print."""
    f, zc = pc.front(gap), pc.A_T + pc.A_SLOT_UP
    return [((sx * x - pc.A_SLOT_L / 2 - 0.5, f - pc.FLANGE_T - 0.5, zc), (sx * x + pc.A_SLOT_L / 2 + 0.5, f + 0.5, zc + pc.SLOT_H / 2 + 0.5))
            for sx in (-1, 1) for x in pc.A_SLOT_X]


def print_checks(m, gap=bm.GAP):
    """What belongs to the print, on the print-frame mesh: the box, the layer grid, the bed face, every overhang."""
    f, top = pc.front(gap), pc.A_T + pc.FLANGE_UP
    lo, hi = m.bounds
    assert np.allclose(lo, (-pc.A_HALF, 0.0, 0.0), atol=1e-3) and np.allclose(hi, (pc.A_HALF, f, top), atol=1e-3), f"print frame box {lo} {hi}"
    assert m.is_watertight and m.is_winding_consistent and m.body_count == 1, "the print mesh is not one watertight solid"
    # the wall flanges stand at the back of the bed, the bosses are on top of the plate, nothing else stands on it
    wall = [(sx * x, f - pc.FLANGE_T / 2, pc.A_T + 20.0) for sx in (-1, 1) for x in (66.0, 90.0, 116.0)]
    boss = [(sx * bm.HOLE_SPACING / 2, f - pc.y_hole(gap) + 6.0, pc.A_T + bm.FOOT_STANDOFF - 0.3) for sx in (-1, 1)]
    open_ = [(0.0, f - pc.FLANGE_T / 2, pc.A_T + 20.0), (0.0, 20.0, pc.A_T + 1.0), (100.0, 20.0, pc.A_T + 1.0)]
    assert m.contains(wall).all() and m.contains(boss).all() and not m.contains(open_).any(), "the print frame is not flanges-at-the-back, bosses-up"

    levels = {"plate top": pc.A_T, "boss tops": pc.A_T + bm.FOOT_STANDOFF, "flange tops": top}
    for name, z in levels.items():
        assert abs(z / LAYER - round(z / LAYER)) < 1e-9, f"the {name} at z {z:g} are not a whole number of {LAYER:g} mm layers"

    n, tri, area = m.face_normals, m.triangles, m.area_faces
    bed = np.all(tri[:, :, 2] < 1e-6, axis=1)
    assert (n[bed][:, 2] < -0.999).all(), "a facet on the bed plane does not face down"
    contact = float(area[bed].sum())
    assert contact >= BED_CONTACT_MIN * 2 * pc.A_HALF * f, f"only {contact:.0f} mm2 on the bed"

    c = m.triangles_center
    masked = np.zeros(len(n), dtype=bool)
    for b0, b1 in slot_ceilings(gap):
        masked |= np.all((c >= np.array(b0)) & (c <= np.array(b1)), axis=1)
    down = -n[:, 2]
    free = ~bed & ~masked & (down > 1e-9)
    worst = float(np.degrees(np.arcsin(np.clip(down[free].max(), -1.0, 1.0))))           # 90 = a flat ceiling, 45 = the rule
    assert worst <= pc.OVERHANG_LIMIT, f"a {worst:.1f} degree overhang outside the wall-screw slots"
    steep = masked & (down > math.sin(math.radians(pc.OVERHANG_LIMIT)))
    assert steep.any(), "the wall-screw slots have no ceiling: the masks are in the wrong place"

    # a bit holder reaches every wall screw, at both ends of its slot, past the gussets and the flange ends
    travel = (pc.A_SLOT_L - pc.SCREW_D) / 2
    room = min(min(abs(g - x) for g in (pc.NOTCH_HALF, *sum(pc.GUSSET_X, ()))) - travel - BIT_R for x in pc.A_SLOT_X)
    assert room >= 0.5, f"a {2 * BIT_R:g} mm bit holder is {room:.1f} mm from a gusset"
    return {"layer_mm": LAYER, "layers": round(top / LAYER), "whole_layer_levels_mm": levels,
            "bed_contact_mm2": round(contact), "bed_contact_fraction": round(contact / (2 * pc.A_HALF * f), 2),
            "worst_overhang_deg_from_vertical": round(worst, 1), "supports": "none",
            "bridges": {"what": "the ceilings of the four wall-screw slots", "count": len(pc.A_SLOT_X) * 2, "span_mm": pc.A_SLOT_L,
                        "ceiling_mm2": round(float(area[steep].sum()), 1)},
            "bit_holder_to_gusset_mm": round(room, 1)}


def main():
    gap = bm.GAP
    shape = pc.plate_flat(gap)
    use = pc.export(shape, USE_STEM)                         # one valid solid, one watertight mesh, in the use frame
    fit = pc.check_flat(shape, use, gap, "A", USE_STEM)

    m = use.copy()
    m.apply_transform(print_matrix(gap))
    assert abs(m.volume - use.volume) < 1e-6
    printing = print_checks(m, gap)
    m.export(PROJECT / STL)
    back = trimesh.load(PROJECT / STL)
    assert back.is_watertight and len(back.faces) == len(m.faces) and np.allclose(back.bounds, m.bounds, atol=1e-4), f"{STL} did not write cleanly"

    report = {
        "part": "beam-mount-plate", "picked": PICK, "stl": STL,
        "speaker_numbers": {"measured_by_brian": MEASURED, "socket_spacing_mm": bm.HOLE_SPACING, "socket_from_rear_face_mm": bm.HOLE_FROM_REAR,
                            "feet_to_socket_rim_mm": bm.FOOT_STANDOFF, "hdmi_plug_mm": bm.PLUG_LEN, "weight_kg": bm.BEAM_KG},
        "size_mm": [round(float(v), 2) for v in m.extents], "volume_cm3": round(m.volume / 1000, 1),
        "solid_petg_g": round(m.volume / 1000 * PETG_DENSITY), "triangles": len(m.faces),
        "print": {"frame": "underside on the bed, wall flanges at the back (+y), 240 mm along x", **printing},
        "fit": fit,
    }
    (PROJECT / CAD).write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))

    if os.environ.get("SHOW"):
        from ocp_vscode import Camera, show
        show(Pos(0, pc.front(gap), -(pc.ZT - pc.A_T)) * Rot(0, 0, 180) * shape, names=["beam-mount-plate"],
             reset_camera=Camera.RESET if os.environ["SHOW"] == "reset" else Camera.KEEP)


if __name__ == "__main__":
    main()
