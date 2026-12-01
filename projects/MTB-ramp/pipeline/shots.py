#!/usr/bin/env python
"""Viewer images for the shop page (the GPU Chrome tab from
`scripts/cad-viewer.sh` must be open): images/hero.png, then
images/assembly/exploded.png and one step-NN.png per assembly step (new
parts in wood colors, parts already placed in pale grey), all steps at one
scale. STEPS is imported by make_shop_page.py so text and pictures cannot
drift. Pattern: projects/Drawer-bench/hero_shot.py and assembly_shots.py.

Usage: .venv/bin/python projects/MTB-ramp/pipeline/shots.py
"""
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ["EXPORT"] = "0"
PROJ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJ))
import ramp as r  # noqa: E402  runs the model's checks
from build123d import Pos  # noqa: E402

OUT = PROJ / "images"
SETTLE = float(os.environ.get("SETTLE", "2.5"))
IN = r.IN

# (file stem, title, instance-name prefixes added in this step, shop text)
STEPS = [
    ("step-01", "Sides",
     ("side_",),
     "Cut two side blanks, 35-1/2 x 11-5/8, from the 3/4 plywood. Screw them together face to face in the "
     "waste, draw the 8 ft curve and the raked back corner on the top one, and cut through both at once. Sand "
     "the curve fair while they are still together, then mark the cross piece centers on both, measured along "
     "the curve from the lip."),
    ("step-02", "Cross pieces",
     ("rib_", "nose_cleat"),
     "Cut six 2x4 ribs and the plywood cleat to the deck width less the two sides (about 22-1/4; measure your "
     "sheet and your plywood). Glue and screw them between the sides on their marks, square to the curve, tops "
     "flush with it: two 2-1/2 screws through the side into each end, pilot holes first. Five ribs on edge "
     "nearest the lip, then the one on the flat, then the cleat at the nose."),
    ("step-03", "Runners",
     ("runner_",),
     "Cut two 27 in runners. Glue and screw one flat against the outside of each side, sitting on the ground, "
     "its front end 17-1/2 forward of the side's back edge so 9-1/2 sticks out behind. Drive the 2-1/2 screws "
     "from inside the frame, between the ribs. These stop the ramp flipping backward; do not leave them off."),
    ("step-04", "Deck",
     ("deck",),
     "Lay the sheet on with its back edge at the lip and its sides flush. Screw it down starting at the lip "
     "and working toward the nose, one cross piece at a time, so the bend goes in gradually: 1-5/8 screws every "
     "6 in, countersunk, and 1 in screws into the cleat. Run a row into each side's top edge as well, from the "
     "lip down to the 2x4 on the flat; below that the side is too low to take a screw. The first 12 in of the "
     "sheet stays loose and rests on the ground."),
    ("step-05", "Finish",
     (),
     "Sand a long bevel on the top front edge of the deck so a tire rolls on without catching it. Paint or seal "
     "every face and edge, with grit in the deck coat. Glue strips of old inner tube under the runners and the "
     "sides so the ramp cannot slide on pavement."),
]

COLORS = {r.PLY_DECK: "#c79a62", r.PLY_SIDE: "#e8d7ad", "2x4": "#d3ae6e"}
DONE = "#dedad2"
EXPLODE = {"deck": (0, 0, 280), "side_l": (0, -230, 0), "side_r": (0, 230, 0),
           "runner_l": (0, -420, 0), "runner_r": (0, 420, 0)}


def color(name):
    if name == "deck":
        return COLORS[r.PLY_DECK]
    if name.startswith("side_") or name == "nose_cleat":
        return COLORS[r.PLY_SIDE]
    return COLORS["2x4"]


def prefixed(name, prefixes):
    return any(name == p or name.startswith(p) for p in prefixes)


def fit_radius(items):
    bb = None
    for _, s in items:
        b = s.bounding_box()
        bb = b if bb is None else bb.add(b)
    return max(bb.diagonal / 2, bb.center().length)


def capture(items, colors, out, position, target, zoom):
    from ocp_vscode import Camera, save_screenshot, set_port, show
    set_port(3939)
    show(*[s for _, s in items], names=[n for n, _ in items], colors=colors,
         grid=(False, False, False), axes=False, axes0=False,
         reset_camera=Camera.RESET, position=position, target=target, zoom=zoom)
    try:   # park the pointer so the viewer's hover highlight does not tint a face
        subprocess.run(["xdotool", "mousemove", "2", "2"], check=False, timeout=5)
    except Exception:
        pass
    time.sleep(SETTLE)
    save_screenshot(str(out))
    print("wrote", out.relative_to(PROJ), out.stat().st_size if out.exists() else "MISSING")


INST = r.INSTANCES
# From behind and to the side of the lip, above: shows the open back, the
# ribs and the runners. X runs up the ramp, Z is up.
TARGET = (29 * IN, r.DECK_W / 2 * IN, 4.5 * IN)
POS = (TARGET[0] + 1500, TARGET[1] - 1900, TARGET[2] + 1100)
# Hero: from the rider's side, looking up the ramp.
HERO_POS = (TARGET[0] - 1700, TARGET[1] - 1700, TARGET[2] + 1000)

if __name__ == "__main__":
    (OUT / "assembly").mkdir(parents=True, exist_ok=True)
    wood = [color(n) for n, _ in INST]
    capture(INST, wood, OUT / "hero.png", HERO_POS, TARGET, 1.55)
    ex = [(n, Pos(*EXPLODE[n]) * s if n in EXPLODE else s) for n, s in INST]
    capture(ex, wood, OUT / "assembly" / "exploded.png",
            (POS[0], POS[1] - 200, POS[2] + 300), (TARGET[0], TARGET[1], TARGET[2] + 80), 1.35)
    placed, r_full = [], fit_radius(INST)
    for stem, title, prefixes, text in STEPS:
        new = [(n, s) for n, s in INST if prefixed(n, prefixes)]
        items = placed + new
        colors = [DONE] * len(placed) + [color(n) for n, _ in new]
        if not new:                      # a finishing step: the whole ramp in wood colors
            colors = [color(n) for n, _ in items]
        capture(items, colors, OUT / "assembly" / f"{stem}.png", POS, TARGET,
                1.45 * fit_radius(items) / r_full)
        placed = items
    assert len(placed) == len(INST), "steps do not cover every placed part"
    print("shots done")
