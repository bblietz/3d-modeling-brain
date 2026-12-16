#!/usr/bin/env python
"""Freestanding bench for the 66 x 28 in former wet-bar alcove: the built-in bench's drawers, all-white
frame-and-panel fronts, solid maple top and 3 in cushion carried on four proud solid maple corner posts, the way the
drawer bench (projects/Drawer-bench) is built, with CLEAR (5 in) of open floor under everything but the posts for the
robot vacuum. The client asked for a freestanding bench with room for the Roomba on 2026-10-26; the built-in design
stays untouched in projects/Built-in-bench in case they go back.

Posts (Brian's pick A from the leg options, 2026-10-26; 2-1/4 in on 2026-11-29, 2-1/8 since 2026-12-03): 2-1/8 in square soft maple, three
3/4 layers, floor to the underside of the top, square edges, no chamfers since 2026-12-04 (Brian: "remove the chamfers on the legs"; the
inside corner square), straight to the floor. Every case joint is glue and Kreg
pocket screws (Brian 2026-11-20: "i have a kreg, switch all the case joints"; it replaced the drawer bench's stopped
grooves and notched panel corners, the bottom's rabbets and the partition dado): the painted 3/4 ply ends and the 3/4
ply back butt the posts 1/2 in behind the post faces, pocket-screwed from their inside faces; the bottom butts the
ends and the back, pocket-screwed from its underside, notched around the posts; the partition stands on the bottom,
screwed up through it, and is pocket-screwed to the back. The drawer fronts run between the front posts 1/8 in behind
their faces with 1/8 reveals. The drawer
runners mount the frameless way on both sides: on the partition, and on the post side on a spacer strip glued to the
end panel flush with the posts' inner faces (Brian 2026-11-29), the runner's first front screw in the post.

Room: the top is 65-1/2 x 24-3/4, 1/4 in off the back wall and off each side wall, front edge 3 in back from the
pilaster faces as before. The posts stand inside it: the rear posts 2 in off the back wall, clear of the alcove's
baseboard and shoe (about 1-1/4 in, unmeasured) with no notch, so the top overhangs them 1-3/4 at the back, 1-1/2 at
the ends and 3/4 at the front (Brian 2026-11-01: no notch, the top 1/4 in from the walls all round). Standing the
posts off the baseboard costs the case 1-3/4 in of depth, so the drawers run on 18 in Blum 563H (Brian's pick over
pulling the case forward or the baseboard out): inside depth 510 mm against Blum's 480 for the 18 in class. The
Blum rear-bracket gap first set the 2 in; the spacer strips retired the brackets in 2026-11-29 and the 2 in stays.

What carried over unchanged (Brian's locked picks): wood top at 14 in (seat 17 in), 1-1/2 in maple frames around 1/2
in paint-grade panels inset 1/4 in on the T&G bit set, all painted white, 8 in brass bar pulls, 3/4 in front overhang
past the posts with eased arrises, one full-depth cushion, Blum TANDEM 563H undermounts, 1/2 in Baltic birch boxes
6-1/2 in tall (the 5 in of clear floor come out of the drawers at the fixed seat height), Osmo Natural on the bare maple.

Axes as in built_in_bench.py: X across the alcove (0 at the wall on your RIGHT when you face the bench from the
room; _l/_r suffixes are model names, the bench is symmetric), Y depth (0 at the back wall, +Y toward the room),
Z up (0 at the floor). Units mm; inch constants are written as n * IN. One named solid per part in PARTS, every
placed instance in INST, hardware (slides, pulls, cushion) in HW for the viewer only.

Run:  .venv/bin/python projects/Freestanding-bench/freestanding_bench.py
      SHOW=reset ...   push to the OCP viewer (scripts/cad-viewer.sh)
      TMP_STL=path ... export an STL for scripts/render_stl.py
      EXPORT=1 ...     write cutlist.md/.csv and the STEP
"""
import os
import sys

from build123d import *  # noqa: F403

VAULT = "/home/brian/ClaudeProjects/3d-modeling-brain"
PROJ = f"{VAULT}/projects/Freestanding-bench"
sys.path.insert(0, f"{VAULT}/scripts")
from cutlist import inch_frac, write_cut_list  # noqa: E402

IN = 25.4


def inch(mm):
    return inch_frac(mm, 32)


# ---------------------------------------------------------------- the space
ALCOVE_W = 66 * IN          # between the pilasters (X, 0 at the wall on your right from the room)
ALCOVE_D = 28 * IN          # back wall to the pilaster faces (Y)
TOP_SETBACK = 3 * IN        # top front edge back from the pilaster faces (as the built-in)
BASEBOARD_H = 4 * IN        # the alcove's baseboard stays; it and its shoe stand about 1-1/4 in off the wall (MEASURE)
BASEBOARD_T = 1.25 * IN

# ---------------------------------------------------------------- picks
SEAT_Z = 14 * IN            # top face of the wood top (seat 17 in with the cushion, kept for the senior dog)
CUSHION_H = 3 * IN
CLEAR = 5 * IN              # floor to the underside of everything but the posts: the robot vacuum (tallest Roomba 3.9 in)
SIDE_AIR = 0.25 * IN        # top end to each side wall (Brian 2026-11-01: 1/4 in to the walls all round)
WALL_GAP = 0.25 * IN        # top rear edge to the back wall
BB_CLEAR = 1.0 * IN         # rear posts clear of the baseboard-and-shoe estimate (2-1/4 off the wall since the 2-1/8 posts, 2026-12-03)
OVERHANG = 0.75 * IN        # top past the posts at the front
END_OVERHANG = 1.625 * IN   # 1-5/8 since the 2-1/8 posts (the 58 in back was already cut); top past the posts at the ends (the posts stayed put when the top grew to the walls)
GAP = 0.125 * IN            # reveals: fronts to posts, under the top
GAP_MID = 0.25 * IN         # between the two fronts: 1/4, so each front is a round 28-3/4 (Brian 2026-11-29: no 32nds, few 16ths)
ROUND = 0.125 * IN          # eased arrises of the top: front and both ends

# ---------------------------------------------------------------- stock (actual, MEASURE)
T18 = 18.0                  # 3/4 birch ply: ends, back, bottom, partition
T12 = 12.0                  # 1/2 Baltic birch (drawer boxes), 1/2 paint-grade ply panels
TS = 0.75 * IN              # solid maple: top, cleat
FACE_T = 0.75 * IN          # the front frames are 3/4 soft maple (poplar until 2026-12-16) as bought, no planing to the ply thickness (2026-11-29)

# ---------------------------------------------------------------- posts (the drawer bench's construction)
POST = 2.125 * IN           # square; three 3/4 layers of 1x6 glued (2-1/4), planed square to 2-1/8 (Brian 2026-12-03: "I already cut the sides, back, and
                            # bottom. Table legs need to be 2 1/8"): the cut ends (17-3/4), back (58) and bottom (60 x 20, notched 1 x 1-1/4 x 1) stay as cut,
                            # so the posts close in on them: each post keeps its two INNER faces where they were and loses 1/8 on its two outer faces
CHAMFER = 0.0               # no chamfers: the posts are plain square (Brian 2026-12-04: "remove the chamfers on the legs"); was 3/8 on three edges
PANEL_IN = 1.0 * IN         # the ends' and the back's INNER faces stand 1 in outboard of the posts' inner faces, so the
                            # bottom is a round 60 x 20 and the spacer strip a round 1 in (Brian 2026-11-29: no 32nds)
PANEL_FACE = POST - PANEL_IN      # 1-1/4: a panel's INSIDE face from the post's outer face, the number to set a square to
SETBACK = POST - PANEL_IN - T18   # what is left in front of the panel: a little under 1/2, never measured
FRONT_SETBACK = 0.125 * IN  # drawer fronts behind the post faces: 1/8 since the 2-1/8 posts (the bottom's front edge, already cut, sets the fronts' back faces)

# ---------------------------------------------------------------- joinery
RABBET_D = 0.25 * IN        # drawer boxes: the ends in the sides, the bottom in its groove
PLAY = 0.125 * IN           # total side play of the drawer bottom in its grooves: 1/16 a side, so the bottom is a round 27-3/8
TONGUE_T = 0.25 * IN        # front frames: tongue-and-groove bit set
TONGUE_L = 0.375 * IN
PANEL_T = T12                # 1/2 paint-grade ply panel (measures 12 mm): back flush with the frame, face inset FACE_T - PANEL_T
STILE_W = 1.5 * IN          # maple frame width on the fronts
CLEAT_H = 2.5 * IN          # rear top cleat on the back's inner face: the top's figure-8s

# ---------------------------------------------------------------- Blum TANDEM 563H, 18 in (563H4570B)
SLIDE_LEN = 18 * IN
RUNNER_LEN = 471.0          # the runner body is longer than the nominal box: 471 measured on the drawer bench's 563H4570B
UM_WIDTH_LOSS = 42.0        # inside drawer width = opening - 42
UM_BOTTOM_CLEAR = 14.0      # opening bottom to drawer side bottom edge
UM_TOP_CLEAR = 7.0          # drawer side top edge to opening top (Blum 2022/2025: opening - 21)
UM_RECESS = 13.0            # drawer side bottom edge to underside of the bottom
UM_FRONT_GAP = 0.0          # box front against the fronts' back faces: the front is glued on (Brian 2026-11-29); was 1.5 mm of air
UM_MIN_DEPTH = 480.0        # (Blum INST-TDM563H-563, read 2026-12-09) inside depth from the fronts' back faces to the back's inner face, frameless side (557 for 21 in)
UM_BRACKET_MIN, UM_BRACKET_MAX = 6.0, 48.0   # runner rear end to the back's inner face, rear-bracket side
UM_SCREW_Y = (7.0, 34.0)    # runner front screw holes behind the runner front, into the post's inner face
RUNNER_SETBACK = T12 + FACE_T - 11.5 + FRONT_SETBACK   # runner front behind the post face (Blum inset rule plus the setback)
UM_HOOK_NOTCH_W, UM_HOOK_NOTCH_H = 35.0, 13.0   # from the side's inner face; flush with the bottom
UM_HOOK_BORE = (6.0, 10.0, 7.0, 24.0)   # dia, depth, from side inner face, above side bottom

# ---------------------------------------------------------------- Kreg pocket holes (every case joint, glued too)
PH_REACH = 1.75 * IN        # a pocket's recess runs this far in from the edge on the drilled face
PH_R = 0.1875 * IN          # half the 3/8 in step bore
PH_SCREW = 1.25 * IN        # Kreg screws for 3/4 stock: fine thread into the maple posts, coarse into ply
UM_RUNNER_H = 45.0          # runner and rear bracket height above the bottom (the bracket sheet's 45 mm, conservative)

# ---------------------------------------------------------------- figure-8 fasteners (cleat only)
FIG8_DIA = 0.625 * IN
FIG8_DEPTH = 0.125 * IN
FIG8_OFFSET = 0.25 * IN     # center this far in from the inner face (opens through it)

# ---------------------------------------------------------------- derived layout
TOP_X0 = SIDE_AIR                         # the top: 65-1/2 in between 1/4 in of air at each wall
TOP_X1 = ALCOVE_W - SIDE_AIR
TOP_W = TOP_X1 - TOP_X0
TOP_Y0 = WALL_GAP
TOP_Y1 = ALCOVE_D - TOP_SETBACK           # 25 in from the back wall
TOP_D = TOP_Y1 - TOP_Y0
TOP_Z0 = SEAT_Z - TS
X0 = TOP_X0 + END_OVERHANG                # post outer faces, 1-3/4 in from the side walls
X1 = TOP_X1 - END_OVERHANG
XC = (X0 + X1) / 2
POST_IN_L = X0 + POST                     # posts' inner faces: the drawer openings' outer sides
POST_IN_R = X1 - POST
YB0 = BASEBOARD_T + BB_CLEAR              # rear posts' rear faces, 2 in off the back wall, clear of the baseboard
REAR_OVERHANG = YB0 - TOP_Y0              # the top past the rear posts, 1-3/4 in
YF1 = TOP_Y1 - OVERHANG                   # front posts' faces
YF0 = YF1 - POST
FACE_Y1 = YF1 - FRONT_SETBACK             # the fronts' faces
FACE_Y0 = FACE_Y1 - FACE_T                # the fronts' back faces: the case front line
CASE_D = FACE_Y0
END_X0 = X0 + SETBACK                     # end panels: outer face
END_IN_L = END_X0 + T18                   # inner faces
END_IN_R = X1 - SETBACK - T18
END_Y0 = YB0 + POST                       # butts the rear post's front face ...
END_Y1 = YF0                              # ... and the front post's rear face
BACK_Y0 = YB0 + SETBACK                   # the 3/4 back: outer face
BACK_Y1 = BACK_Y0 + T18
BACK_X0 = POST_IN_L                       # butts the rear posts' inner faces
BACK_X1 = POST_IN_R
BOT_Z0 = CLEAR                            # case bottom's underside: the clear floor
BOT_Z1 = BOT_Z0 + T18
OPEN_H = TOP_Z0 - BOT_Z1
PANEL_Z0 = CLEAR                          # ends and back: bottom edge, flush with the bottom's underside
PART_X0 = XC - T18 / 2
FILL_T = 0.5 * IN                         # filler strip on BOTH sides of each bay (Brian 2026-12-12: box fronts and backs were cut 26-1/2, an inch short; "I prefer to put a .5 filler strip on both sides")
OPEN_W = PART_X0 - POST_IN_L - 2 * FILL_T  # one bay, filler strip to filler strip
FRONT_W = (POST_IN_R - POST_IN_L - 2 * GAP - GAP_MID) / 2
FRONT_Z0 = CLEAR                          # fronts flush with the case underside
FRONT_H = TOP_Z0 - GAP - FRONT_Z0
FRONT_X0 = [POST_IN_L + GAP, POST_IN_L + GAP + FRONT_W + GAP_MID]
CLEAT_Y0 = BACK_Y1
CLEAT_Y1 = CLEAT_Y0 + TS
CLEAT_Z0 = TOP_Z0 - CLEAT_H

PARTS = []
INST = []
HW = []


def _box(x, y, z, dx, dy, dz):
    return Pos(x, y, z) * Box(dx, dy, dz, align=(Align.MIN, Align.MIN, Align.MIN))


def vol(s):
    try:
        return s.volume
    except Exception:
        return 0.0


def part(name):
    return next(p["solid"] for p in PARTS if p["name"] == name)


def add(name, solid, qty, material, notes="", inst=None):
    assert len(solid.solids()) == 1, name
    PARTS.append({"name": name, "solid": solid, "qty": qty, "material": material, "notes": notes})
    for n, s in (inst or [(name, solid)]):
        INST.append((n, s))


MAPLE = "soft maple"           # Brian 2026-11-20: "no hard maple, all soft"; top and front frames too
SOFT_MAPLE = "soft maple"
PLY18 = "3/4 birch ply"     # paint grade: painted or hidden, so no maple face (Brian 2026-11-20)
PAINT_PANEL = "1/2 paint-grade ply"   # painted white (Brian 2026-10-24); plywood, not MDF (Brian 2026-11-20); the frames around them are bare maple since 2026-12-16
POPLAR = "poplar"           # the hidden rear cleat only; the drawer-front frames were poplar, painted, until Brian 2026-12-16: "switch the frames to maple"
BB12 = "1/2 Baltic birch"

# ================================================================ posts
# Plain square posts: the panels butt them and are pocket-screwed from inside, so no grooves.
def make_post(x, y, front):
    """the low-X post; outer face at min X; front posts have their outer face at max Y, rear posts at min Y"""
    p = _box(x, y, 0, POST, POST, TOP_Z0)
    return p


post_fl = make_post(X0, YF0, True)
post_rl = make_post(X0, YB0, False)
post_fr = mirror(post_fl, Plane.YZ.offset(XC))
post_rr = mirror(post_rl, Plane.YZ.offset(XC))
_POST_NOTE = (f"{inch(POST)} square x {inch(TOP_Z0)} (glue up three 3/4 layers cut from the 1x6 boards, each 2-3/8 x 14-1/4, then plane the block square to 2-1/8: joint one glued-edge face and one board face, then plane the other two to 2-1/8, taking about the same off opposite faces so the middle layer stays centered; cut to length; the glue lines show on the two edge-grain faces, turn them to the side faces, toward the side wall and toward the drawers, so the front and back show face grain); all four edges square, no chamfers: just break the sharp corners with sandpaper; no grooves: the end panel butts the face toward the other post of that end, "
              f"its inside face {inch(PANEL_FACE)} in from the outer face, and is pocket-screwed into it; bare under Osmo; left/right mirrored")
add("post_front", post_fl, 2, SOFT_MAPLE,
    _POST_NOTE + "; a 1/2 filler strip covers the inner face behind the drawer front, and the Blum runner screws to that",
    inst=[("post_fl", post_fl), ("post_fr", post_fr)])
add("post_rear", post_rl, 2, SOFT_MAPLE,
    _POST_NOTE + f"; the back butts its inner face, inside face {inch(PANEL_FACE)} in from the rear face, pocket-screwed into it; no "
    f"notch, the post stands {inch(BB_CLEAR)} clear of the baseboard",
    inst=[("post_rl", post_rl), ("post_rr", post_rr)])

# the post is a plain box
_post_box = POST ** 2 * TOP_Z0 - 3 * 0.5 * CHAMFER ** 2 * TOP_Z0
assert abs(post_fl.volume - _post_box) < 1e-2 and abs(post_rl.volume - _post_box) < 1e-2, post_fl.volume
assert CHAMFER == 0 and SETBACK > 0.25 * IN

# ================================================================ panels: ends and back (3/4), butted and pocket-screwed
# Kreg pockets on the inside faces along both vertical edges, at heights clear of the bottom (which butts the lowest
# 3/4 in), the top's own attachment pockets (end) and the Blum brackets and cleat (back): see the pocket checks.
END_PH_Z = [PANEL_Z0 + 4 * IN, PANEL_Z0 + 5.75 * IN]   # above the runner strip
BACK_PH_Z = [PANEL_Z0 + 3 * IN, PANEL_Z0 + 5.25 * IN]
end_l = _box(END_X0, END_Y0, PANEL_Z0, T18, END_Y1 - END_Y0, TOP_Z0 - PANEL_Z0)
end_r = mirror(end_l, Plane.YZ.offset(XC))
add("end", end_l, 2, PLY18,
    f"plain rectangle; show face out, face grain vertical, painted white (bottom edge banded); butts the posts with its "
    f"INSIDE face {inch(PANEL_FACE)} in from the posts' outer faces (set a combination square to {inch(PANEL_FACE)}): that puts the {inch(PANEL_IN)} spacer strip flush with the posts' inner faces and leaves the outer face a little under 1/2 back; top edge flush "
    f"with the post tops; glue and 2 Kreg pockets on the INSIDE face at each vertical edge, "
    f"{inch(END_PH_Z[0] - PANEL_Z0)} and {inch(END_PH_Z[1] - PANEL_Z0)} up from the bottom edge, "
    f"{inch(PH_SCREW)} fine-thread screws into the posts; mirror pair", inst=[("end_l", end_l), ("end_r", end_r)])

back = _box(BACK_X0, BACK_Y0, PANEL_Z0, BACK_X1 - BACK_X0, T18, TOP_Z0 - PANEL_Z0)
add("back", back, 1, PLY18,
    f"plain rectangle, face grain vertical; butts the rear posts' inner faces with its INSIDE face {inch(PANEL_FACE)} in from their rear faces (set a combination square to {inch(PANEL_FACE)}; "
    f"the outer face lands a little under 1/2 in), top edge flush with the post tops; glue and 2 Kreg pockets on the INSIDE face at each end, "
    f"{inch(BACK_PH_Z[0] - PANEL_Z0)} and {inch(BACK_PH_Z[1] - PANEL_Z0)} up from the bottom edge (above the runner "
    f"height, below the cleat), {inch(PH_SCREW)} fine-thread screws into the posts; with no wall screws it is what "
    "keeps the case square")

# ================================================================ runner spacer strips (Brian 2026-11-29: "Add a spacer strip")
# The 2-1/8 in front post is too shallow for the Blum runner's second front hole, so a strip glued to each end's inside
# face, flush with the posts' inner faces, carries the post-side runner the frameless way, full length; no rear brackets.
STRIP_T = PANEL_IN
STRIP_H = 2.5 * IN           # two layers side by side fit a 1x6, so they come out of the maple boards' offcuts
STRIP_X1 = END_IN_L + STRIP_T
# ================================================================ case bottom, partition, cleat
BOT_X0 = END_IN_L                         # butts the ends' inner faces ...
BOT_X1 = END_IN_R
BOT_Y0 = BACK_Y1                          # ... and the back's
bottom = _box(BOT_X0, BOT_Y0, BOT_Z0, BOT_X1 - BOT_X0, CASE_D - BOT_Y0, T18)
for _x0, _x1 in ((BOT_X0 - 1, POST_IN_L), (POST_IN_R, BOT_X1 + 1)):       # notched around the four posts
    bottom -= _box(_x0, YF0, BOT_Z0 - 1, _x1 - _x0, ALCOVE_D, T18 + 2)
    bottom -= _box(_x0, -1, BOT_Z0 - 1, _x1 - _x0, YB0 + POST + 1, T18 + 2)
# Kreg pockets on the underside (seen only from the floor): along both end edges into the ends, along the rear edge
# into the back, kept clear of the corner notches and of the partition screws at the middle
_side_y0, _side_y1 = YB0 + POST, YF0               # the end edge between the notches
BOT_PH_Y = [BOT_Y0 + u * IN for u in (4.5, 9.875, 15.25)]      # from the blank's rear edge
_rx = [BOT_X0 + u * IN for u in (5.5, 15, 24.5, 35.5, 45, 54.5)]   # from the blank's end
BOT_PH_X = _rx
PART_SCREW_Y = [BACK_Y1 + (CASE_D - BACK_Y1) * f for f in (0.15, 0.5, 0.85)]
add("bottom", bottom, 1, PLY18,
    f"face grain along the {inch(BOT_X1 - BOT_X0)} (a 4 x 8 sheet can only give it that way); butts the ends' and the "
    f"back's inner faces, underside flush with their bottom edges; all four corners notched {inch(POST_IN_L - BOT_X0)} "
    f"across x {inch(CASE_D - YF0)} (front) and {inch(YB0 + POST - BOT_Y0)} (rear) around the posts; glue and Kreg "
    f"pockets on the UNDERSIDE, {inch(PH_SCREW)} coarse-thread screws: {len(BOT_PH_Y)} along each end edge into the "
    f"ends, {len(BOT_PH_X)} along the rear edge into the back; 3 countersunk #8 x 2 screws up into the partition on its "
    "center line; front edge covered by the drawer fronts")

strip_l = _box(END_IN_L, END_Y0, BOT_Z1, STRIP_T, END_Y1 - END_Y0, STRIP_H)
strip_r = mirror(strip_l, Plane.YZ.offset(XC))
STRIP_SCREW_Z = BOT_Z1 + 2.125 * IN
STRIP_SCREW_Y = [END_Y0 + u * IN for u in (2.5, 8.875, 15.25)]
add("runner_strip", strip_l, 2, SOFT_MAPLE,
    f"two 3/4 maple layers (offcuts of the post boards) glued face to face, then planed to {inch(STRIP_T)}; its face lands flush with the posts' "
    f"inner faces and so sets where the end panel sits; stands on the case bottom between the posts (set its height on the end with an offcut of the bottom's plywood), glued to the end's inside face with "
    f"{len(STRIP_SCREW_Y)} countersunk #8 x 1-1/2 screws, {inch(STRIP_SCREW_Z - BOT_Z1)} up (above the runner); the "
    "a 1/2 filler strip glues over it and the posts' inner faces, and the post-side Blum runner screws to that; no rear bracket; mirror pair",
    inst=[("strip_l", strip_l), ("strip_r", strip_r)])

PART_Z0 = BOT_Z1                           # stands on the bottom
PART_PH_Z = [PART_Z0 + 3.0 * IN, PART_Z0 + 4.5 * IN]   # above the filler strips
PART_H = 7.5 * IN                          # round; it stops short of the top by what the ply is under 3/4 (1/32)
PART_Z1 = PART_Z0 + PART_H
PART_SHY = TOP_Z0 - PART_Z1
assert 0 <= PART_SHY <= 1.5, PART_SHY
partition = _box(PART_X0, BACK_Y1, PART_Z0, T18, CASE_D - BACK_Y1, PART_H)
partition -= _box(PART_X0 - 1, CLEAT_Y0 - 1, PART_Z1 - CLEAT_H, T18 + 2, TS + 1, CLEAT_H + 1)   # notch measured from its own top edge
add("partition", partition, 1, PLY18,
    f"face grain vertical; stands on the bottom (3 #8 x 2 screws up through the bottom into its edge) and butts the "
    f"back; glue and 2 Kreg pockets on one face at the rear edge, {inch(PART_PH_Z[0] - PART_Z0)} and "
    f"{inch(PART_PH_Z[1] - PART_Z0)} up (above the runners, below the cleat notch), {inch(PH_SCREW)} coarse-thread "
    f"screws into the back; front edge on the fronts' back faces (a 1/2 filler strip glues to each face along the bottom and carries the runner); notch the top rear corner {inch(TS)} deep x {inch(CLEAT_H)} tall for the cleat; at {inch(PART_H)} it stops a hair (1/32) under the top, and its two pocket screws draw the top down onto it")

# filler strips (Brian 2026-12-12: "I accidentally cut the drawer front and back to 26.5. Change the design to fit", then
# "I prefer to put a .5 filler strip on both sides instead of a 1 strip in the middle"): each bay is closed up 1/2 in on
# the post side and 1/2 in on the partition side, so the boxes stay centered behind their fronts.
_fill = lambda x: _box(x, BACK_Y1, BOT_Z1, FILL_T, CASE_D - BACK_Y1, STRIP_H)
fill_pl, fill_cl = _fill(POST_IN_L), _fill(PART_X0 - FILL_T)
fill_cr, fill_pr = mirror(fill_cl, Plane.YZ.offset(XC)), mirror(fill_pl, Plane.YZ.offset(XC))
FILL_BRADS = 6
add("filler_strip", fill_pl, 4, SOFT_MAPLE,
    f"maple offcut planed to a true {inch(FILL_T)} (check it with a rule; do not use 1/2 plywood, it runs thin and the Blum runners need the width right); "
    f"four alike, one on each side of each drawer bay: two on the partition's faces, two on the post side over the posts' inner faces and the runner strips; "
    f"bottom edge on the case bottom, front end on the fronts' back-face line (flush with the partition's front edge), rear end against the back; "
    f"glued, pinned with {FILL_BRADS} 18 ga 1 in brads each (stagger them on the two partition strips so they do not meet); "
    "they close each bay up 1 in for the 26-1/2 box fronts and backs; all four Blum runners screw to them (#6 x 5/8)",
    inst=[("fill_pl", fill_pl), ("fill_cl", fill_cl), ("fill_cr", fill_cr), ("fill_pr", fill_pr)])

cleat = _box(POST_IN_L, CLEAT_Y0, CLEAT_Z0, POST_IN_R - POST_IN_L, TS, CLEAT_H)
FIG8_XS = [POST_IN_L + u * IN for u in (8.75, 21.5, 36.5, 49.25)]
FIG8_Y = CLEAT_Y1 - FIG8_OFFSET
for xc in FIG8_XS:
    cleat -= Pos(xc, FIG8_Y, TOP_Z0 - FIG8_DEPTH) * Cylinder(FIG8_DIA / 2, FIG8_DEPTH + 1,
                                                             align=(Align.CENTER, Align.CENTER, Align.MIN))
add("cleat", cleat, 1, POPLAR,   # Brian 2026-11-20: off the poplar board, saves a maple board
    f"on edge against the back's inside face at the top, between the rear posts, through the partition notch; four "
    f"{inch(FIG8_DIA)} figure-8 recesses {inch(FIG8_DEPTH)} deep on the top edge, centered {inch(FIG8_OFFSET)} in from the "
    "front face; glued and screwed to the back from inside (#8 x 1 countersunk, nothing through the back)")

# ================================================================ top: solid maple, pocket screws at the front, figure-8s at the back
top = _box(TOP_X0, TOP_Y0, TOP_Z0, TOP_W, TOP_D, TS)
_front = top.edges().filter_by(Axis.X).group_by(Axis.Y)[-1]
_ends = top.edges().filter_by(Axis.Y)
top = fillet(_front + _ends, ROUND)
add("top", top, 1, MAPLE,
    f"glue up from 4 or 5 boards, grain along the {inch(TOP_W)}; {inch(ROUND)} roundover on the front and both end "
    f"arrises, top and bottom (the back edge stays square against the wall); overhangs the posts {inch(END_OVERHANG)} at "
    f"each end, {inch(OVERHANG)} at the front and {inch(REAR_OVERHANG)} at the back; pocket screws up through the ends "
    "and partition near the front, figure-8s on the cleat at the back")

# ================================================================ drawer fronts: bare maple frame, white inset panel, T&G
RL = FRONT_W - 2 * STILE_W + 2 * TONGUE_L     # rail length with stub tenons
PW, PH = RL, FRONT_H - 2 * STILE_W + 2 * TONGUE_L
GROOVE_WALL = 0.25 * IN                       # groove centered in the 3/4 frame: 1/4 wall, 1/4 groove, 1/4 wall
GY0 = FACE_Y1 - GROOVE_WALL - TONGUE_T        # groove / tongue plane; the panel face sits GROOVE_WALL below the frame face
PANEL_Y0 = GY0 + TONGUE_T - PANEL_T           # the panel's back: a hair (1/32) shy of the frame's back, falls out of the ply
assert abs(GY0 - FACE_Y0 - GROOVE_WALL) < 1e-6 and 0 <= PANEL_Y0 - FACE_Y0 < 1.5


def front_parts(x0):
    z0 = FRONT_Z0
    stile = _box(x0, FACE_Y0, z0, STILE_W, FACE_T, FRONT_H)
    stile -= _box(x0 + STILE_W - TONGUE_L, GY0, z0 - 1, TONGUE_L + 1, TONGUE_T, FRONT_H + 2)
    stile_r = mirror(stile, Plane.YZ.offset(x0 + FRONT_W / 2))
    rail = _box(x0 + STILE_W - TONGUE_L, FACE_Y0, z0, RL, FACE_T, STILE_W)
    rail -= _box(x0 + STILE_W - TONGUE_L - 1, GY0, z0 + STILE_W - TONGUE_L, RL + 2, TONGUE_T, TONGUE_L + 1)
    for xe in (x0 + STILE_W - TONGUE_L, x0 + FRONT_W - STILE_W):
        rail -= _box(xe, FACE_Y0 - 1, z0 - 1, TONGUE_L, GY0 - FACE_Y0 + 1, STILE_W + 2)
        rail -= _box(xe, GY0 + TONGUE_T, z0 - 1, TONGUE_L, FACE_Y1 - GY0 - TONGUE_T + 1, STILE_W + 2)
    rail_top = mirror(rail, Plane.XY.offset(z0 + FRONT_H / 2))
    panel = _box(x0 + STILE_W - TONGUE_L, GY0, z0 + STILE_W - TONGUE_L, PW, TONGUE_T, PH)
    panel += _box(x0 + STILE_W, PANEL_Y0, z0 + STILE_W, PW - 2 * TONGUE_L, PANEL_T, PH - 2 * TONGUE_L)
    return stile, stile_r, rail, rail_top, panel


_fl = front_parts(FRONT_X0[0])
_fr = front_parts(FRONT_X0[1])
add("front_stile", _fl[0], 4, SOFT_MAPLE,
    f"{inch(TONGUE_T)} x {inch(TONGUE_L)} groove centered on the inner edge, through ({inch(GROOVE_WALL)} wall each side); the rail tenons show on both ends (the top one is the visible one); bare maple, Osmo Natural like the posts and top",
    inst=[("stile_ll", _fl[0]), ("stile_lr", _fl[1]), ("stile_rl", _fr[0]), ("stile_rr", _fr[1])])
add("front_rail", _fl[2], 4, SOFT_MAPLE,
    f"{inch(TONGUE_T)} x {inch(TONGUE_L)} groove centered on the inner edge, through; {inch(TONGUE_T)} x {inch(TONGUE_L)} "
    f"centered stub tenon on both ends (same bit); length includes both tenons; bare maple, Osmo Natural like the posts and top",
    inst=[("rail_lb", _fl[2]), ("rail_lt", _fl[3]), ("rail_rb", _fr[2]), ("rail_rt", _fr[3])])
add("front_panel", _fl[4], 2, PAINT_PANEL,
    f"{inch(TONGUE_T)} x {inch(TONGUE_L)} tongue on all four edges, flush with the show face (rabbet the BACK edges until "
    f"a {inch(TONGUE_T)} tongue is left, fitted to the groove); grain horizontal; size includes the tongues; "
    f"face {inch(GROOVE_WALL)} below the frame's face; glue in (plywood, no movement); paint the face white BEFORE the glue-up, tongues left bare",
    inst=[("panel_l", _fl[4]), ("panel_r", _fr[4])])

front_l = _fl[0] + _fl[1] + _fl[2] + _fl[3] + _fl[4]
assert len(front_l.solids()) == 1, "front frame and panel do not close up"
_bb = front_l.bounding_box()
assert abs(_bb.size.X - FRONT_W) < 1e-6 and abs(_bb.size.Z - FRONT_H) < 1e-6 and abs(_bb.size.Y - FACE_T) < 1e-6
_pb = _fl[4].bounding_box()
assert abs(_pb.min.Y - PANEL_Y0) < 1e-6 and abs((FACE_Y1 - _pb.max.Y) - GROOVE_WALL) < 1e-6, "panel is not inset"
assert abs(_pb.max.Y - (GY0 + TONGUE_T)) < 1e-6, "tongue is not flush with the panel face"

# ================================================================ drawer boxes: Blum 563H
END_LEN = 26.5 * IN                         # box front and back AS CUT (Brian 2026-12-12; was 27-1/2), the bays are filled to suit; Blum wants inside width = opening - 42 mm
BOX_IN_W = END_LEN - 2 * RABBET_D           # 27 in
BOX_W = BOX_IN_W + 2 * T12
assert abs(BOX_IN_W - (OPEN_W - UM_WIDTH_LOSS)) < 0.5, BOX_IN_W - (OPEN_W - UM_WIDTH_LOSS)
BOX_H = 6.5 * IN            # the opening is 7-17/32; Blum allows opening minus 21 mm
BOX_D = SLIDE_LEN
BOX_Z0 = BOT_Z1 + UM_BOTTOM_CLEAR
BOX_Y1 = CASE_D - UM_FRONT_GAP
BOX_Y0 = BOX_Y1 - BOX_D
assert abs(END_LEN - (BOX_W - 2 * (T12 - RABBET_D))) < 1e-6
BOTTOM_D = 17.25 * IN                        # bottom: a round cut; butted to the back, the rest reaches into the front groove
BOTTOM_REACH = BOTTOM_D - (BOX_D - 2 * T12)  # how far it enters the 1/4 front groove (about 3/16)
assert 0.125 * IN <= BOTTOM_REACH <= RABBET_D, BOTTOM_REACH
# the bottom butts the back (no groove, the hook bores are in the way), so it is glued and screwed through the back
# (Brian 2026-11-21: "add the screws"): #6 x 1, pre-drilled, countersunk, on the bottom's center line
BACK_SCREW_U = [u * IN for u in (3.5, 10, 16.5, 23)]            # from the back blank's end
BACK_SCREW_UP = UM_RECESS + T12 / 2                                  # above the back's bottom edge
BITE_TOP = (BOX_Z0 + BOX_H) - (FRONT_Z0 + FRONT_H - STILE_W)   # box front overlap on the top rail
BITE_BOT = (FRONT_Z0 + STILE_W) - BOX_Z0                       # and on the bottom rail
BITE_SIDE = (FRONT_X0[0] + STILE_W) - (POST_IN_L + FILL_T + OPEN_W / 2 - BOX_W / 2 + T12 - RABBET_D)   # box front over each stile: about 5/8 since the 26-1/2 box
BRAD_L = 1.0 * IN           # 18 ga brads from inside the box: through the 1/2 box front into the maple frame only
BRAD_N = 4                  # per drawer, into the top rail only


def make_drawer(bay_x0, sfx):
    xc = bay_x0 + OPEN_W / 2
    x0 = xc - BOX_W / 2
    z0, y0, y1 = BOX_Z0, BOX_Y0, BOX_Y1
    gz = z0 + UM_RECESS                      # underside of the bottom
    side = _box(x0, y0, z0, T12, BOX_D, BOX_H)
    side -= _box(x0 + T12 - RABBET_D, y1 - T12, z0 - 1, RABBET_D + 1, T12 + 1, BOX_H + 2)
    side -= _box(x0 + T12 - RABBET_D, y0 - 1, z0 - 1, RABBET_D + 1, T12 + 1, BOX_H + 2)
    side -= _box(x0 + T12 - RABBET_D, y0 - 1, gz, RABBET_D + 1, BOX_D + 2, T12)
    side_r = mirror(side, Plane.YZ.offset(xc))
    ex0 = x0 + T12 - RABBET_D
    front = _box(ex0, y1 - T12, z0, END_LEN, T12, BOX_H)
    front -= _box(ex0 - 1, y1 - T12 - 1, gz, END_LEN + 2, RABBET_D + 1, T12)
    backp = _box(ex0, y0, z0, END_LEN, T12, BOX_H)
    nw = UM_HOOK_NOTCH_W + RABBET_D
    for xe in (ex0, ex0 + END_LEN - nw):
        backp -= _box(xe, y0 - 1, z0 - 1, nw, T12 + 2, UM_HOOK_NOTCH_H + 1)
    dia, depth, off, up = UM_HOOK_BORE
    for xin in (x0 + T12, x0 + BOX_W - T12):
        bx = xin + off if xin < xc else xin - off
        backp -= Pos(bx, y0 - 1, z0 + up) * Rot(-90, 0, 0) * Cylinder(dia / 2, depth + 1,
                                                                        align=(Align.CENTER, Align.CENTER, Align.MIN))
    bx0 = x0 + T12 - RABBET_D + PLAY / 2
    by0 = y0 + T12
    bot = _box(bx0, by0, gz, END_LEN - PLAY, BOTTOM_D, T12)
    return side, side_r, front, backp, bot


_dl = make_drawer(POST_IN_L + FILL_T, "l")
_dr = make_drawer(PART_X0 + T18 + FILL_T, "r")
add("drawer_side", _dl[0], 4, BB12,
    f"{inch(RABBET_D)} deep x 1/2 BB (measure) rabbet across both ends on the inside face; "
    f"{inch(RABBET_D)} deep x 1/2 BB (measure) bottom groove, underside {inch(UM_RECESS)} up from the bottom edge, through",
    inst=[("dside_ll", _dl[0]), ("dside_lr", _dl[1]), ("dside_rl", _dr[0]), ("dside_rr", _dr[1])])
add("drawer_front", _dl[2], 2, BB12,
    f"box front, sits in the side rabbets; {inch(RABBET_D)} deep bottom groove to match the sides; "
    f"the drawer front glues to its outside face (full contact) and is brad-nailed from inside the box, {BRAD_N} x 18 ga "
    f"{inch(BRAD_L)} in brads into the maple frame only: the box front overlaps the top rail "
    f"by a good 1 in, so nail along the top, 1/2 in in from its top edge; it laps the stiles by only about 5/8, so no brads there; never into the panel field, where a {inch(BRAD_L)} in brad would come through the painted face",
    inst=[("dfront_l", _dl[2]), ("dfront_r", _dr[2])])
add("drawer_back", _dl[3], 2, BB12,
    f"box back, sits in the side rabbets; no bottom groove (a groove would break into the hook bores), the bottom butts "
    f"its front face, glued, and {len(BACK_SCREW_U)} #6 x 1 screws through this part into the bottom's edge, "
    f"countersunk in the rear face, {inch(BACK_SCREW_UP)} above the bottom edge at {', '.join(inch(u) for u in BACK_SCREW_U)} "
    f"from the left end (3/32 pilot into the edge); Blum notch {inch(UM_HOOK_NOTCH_W)} in from each side's inner face x {inch(UM_HOOK_NOTCH_H)} tall at both bottom corners; hook bores "
    "1/4 dia x 3/8 deep into the rear face, one at each end: mark them from the runner's rear hooks with the box sitting "
    "on its runners, or use Blum's drilling template (they land a strong 1/4 in from each side's inner face and just under 1 in up)",
    inst=[("dback_l", _dl[3]), ("dback_r", _dr[3])])
add("drawer_bottom", _dl[4], 2, BB12,
    f"plain rectangle: {inch(RABBET_D)} into the side and front grooves, butted to the back, glued and screwed through it ({len(BACK_SCREW_U)} #6 x 1 into this edge); the Blum locking devices sit flush under it at the front corners (their screws go into the box front)",
    inst=[("dbot_l", _dl[4]), ("dbot_r", _dr[4])])

# ================================================================ hardware and soft goods (viewer only)
for i, bay_x0 in enumerate((POST_IN_L + FILL_T, PART_X0 + T18 + FILL_T)):
    for side_x in (bay_x0, bay_x0 + OPEN_W - 37.0):
        HW.append((f"slide_{i}_{'l' if side_x == bay_x0 else 'r'}",
                   _box(side_x, BOX_Y0, BOT_Z1, 37.0, BOX_D, UM_BOTTOM_CLEAR - 1.0)))
PULL_L, PULL_SQ, PULL_STAND = 8 * IN, 0.5 * IN, 1.0 * IN
for fx in FRONT_X0:
    cx, cz = fx + FRONT_W / 2, FRONT_Z0 + FRONT_H / 2
    bar = _box(cx - PULL_L / 2, FACE_Y1 + PULL_STAND, cz - PULL_SQ / 2, PULL_L, PULL_SQ, PULL_SQ)
    for px in (cx - 80, cx + 80):
        bar += Pos(px, FACE_Y1, cz) * Rot(-90, 0, 0) * Cylinder(4, PULL_STAND + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    HW.append((f"pull_{'l' if fx == FRONT_X0[0] else 'r'}", bar))
cushion = _box(TOP_X0 + 0.25 * IN, TOP_Y0, SEAT_Z, TOP_W - 0.5 * IN, TOP_D, CUSHION_H)
cushion = fillet(cushion.edges(), 0.75 * IN)
HW.append(("cushion", cushion))

# ================================================================ checks
for p in PARTS:
    assert len(p["solid"].solids()) == 1, p["name"]
for i, (na, a) in enumerate(INST):
    for nb, b in INST[i + 1:]:
        assert vol(a & b) < 1e-3, f"overlap {na} x {nb}"
for nh, h in HW:
    for na, a in INST:
        assert vol(h & a) < 1e-3, f"hardware overlap {nh} x {na}"

# layout
assert abs(TOP_Y1 - (ALCOVE_D - 3 * IN)) < 1e-9
assert abs(FRONT_X0[0] - POST_IN_L - GAP) < 1e-9 and abs(POST_IN_R - (FRONT_X0[1] + FRONT_W) - GAP) < 1e-9
assert abs(FRONT_X0[1] - (FRONT_X0[0] + FRONT_W) - GAP_MID) < 1e-9
assert abs(TOP_Z0 - (FRONT_Z0 + FRONT_H) - GAP) < 1e-9 and abs(FRONT_Z0 - BOT_Z0) < 1e-9
assert abs(FACE_Y1 - (YF1 - FRONT_SETBACK)) < 1e-9
_all = Compound(children=[s for _, s in INST])
_bbw = _all.bounding_box()
assert abs(_bbw.min.X - TOP_X0) < 1e-6 and abs(_bbw.max.X - TOP_X1) < 1e-6, "the top is the widest part"
assert _bbw.min.X >= SIDE_AIR - 1e-6 and _bbw.max.X <= ALCOVE_W - SIDE_AIR + 1e-6, "air to the walls"
assert abs(_bbw.min.Y - WALL_GAP) < 1e-6 and abs(_bbw.max.Y - TOP_Y1) < 1e-6
assert abs(_bbw.min.Z) < 1e-6 and abs(_bbw.max.Z - SEAT_Z) < 1e-6

# the clear floor: everything but the posts starts at CLEAR; the posts stand on the floor and reach the top
POSTS = {"post_fl", "post_fr", "post_rl", "post_rr"}
for n, s in INST:
    bb = s.bounding_box()
    if n in POSTS:
        assert abs(bb.min.Z) < 1e-6 and abs(bb.max.Z - TOP_Z0) < 1e-6, n
    else:
        assert bb.min.Z >= CLEAR - 1e-6, f"{n} hangs below the clear floor"
# the baseboard and shoe (estimate plus 1/4 in) along all three walls hit nothing: no notches anywhere
_bb_t = BASEBOARD_T + 0.25 * IN
for _env in (_box(-1, -1, -1, ALCOVE_W + 2, _bb_t + 1, BASEBOARD_H + 1),
             _box(-1, -1, -1, _bb_t + 1, ALCOVE_D + 1, BASEBOARD_H + 1),
             _box(ALCOVE_W - _bb_t, -1, -1, _bb_t + 1, ALCOVE_D + 1, BASEBOARD_H + 1)):
    for n, s in INST:
        assert vol(_env & s) < 1e-3, f"{n} stands in the baseboard"
assert abs(YB0 - (BASEBOARD_T + BB_CLEAR)) < 1e-9 and abs(X0 - TOP_X0 - END_OVERHANG) < 1e-9
assert abs(post_rl.bounding_box().min.Y - YB0) < 1e-6 and abs(TOP_Y0 + REAR_OVERHANG - YB0) < 1e-9
def housed(guest, host, probe):
    assert vol(probe & guest) > probe.volume * 0.999, "probe not inside guest"
    assert vol(probe & host) < 1e-6, "host not relieved for the guest"


def butts(a, b, axis, at):
    """a and b meet on the plane axis = at: each ends there, and they touch over a real area"""
    ba, bb = a.bounding_box(), b.bounding_box()
    lo = {"x": (ba.min.X, ba.max.X, bb.min.X, bb.max.X), "y": (ba.min.Y, ba.max.Y, bb.min.Y, bb.max.Y),
          "z": (ba.min.Z, ba.max.Z, bb.min.Z, bb.max.Z)}[axis]
    assert min(abs(lo[0] - at), abs(lo[1] - at)) < 1e-6 and min(abs(lo[2] - at), abs(lo[3] - at)) < 1e-6, (axis, at, lo)
    grow = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    probe = Pos(*[g * 0.5 for g in grow]) * a & b
    probe2 = Pos(*[-g * 0.5 for g in grow]) * a & b
    assert max(vol(probe), vol(probe2)) > 100, f"no contact on {axis} = {at}"


# every case joint is a butt joint now: the panels on the posts, the bottom on the ends and the back, the partition
# on the bottom and the back
butts(end_l, post_fl, "y", YF0)
butts(end_l, post_rl, "y", YB0 + POST)
butts(back, post_rl, "x", POST_IN_L)
butts(bottom, end_l, "x", END_IN_L)
butts(bottom, back, "y", BACK_Y1)
butts(partition, bottom, "z", BOT_Z1)
butts(partition, back, "y", BACK_Y1)
assert abs(bottom.bounding_box().min.Z - PANEL_Z0) < 1e-6, "bottom not flush with the panels' bottom edges"
housed(part("cleat"), part("partition"), _box(PART_X0 + 0.5, CLEAT_Y0 + 0.5, CLEAT_Z0 + 0.5, T18 - 1, TS - 1, 10))
# pocket holes: each recess (PH_REACH in from the edge, a bore radius around it) clear of what shares that face
assert END_PH_Z[0] - PH_R >= BOT_Z1 + 0.25 * IN, "end pocket in the bottom's joint"
assert END_PH_Z[1] + PH_R <= TOP_Z0 - PH_REACH - 0.25 * IN, "end pocket in the top's attachment pockets"
assert BACK_PH_Z[0] - PH_R >= BOT_Z1 + UM_RUNNER_H, "back pocket at runner height"
assert BACK_PH_Z[1] + PH_R <= CLEAT_Z0, "back pocket under the cleat"
assert PART_PH_Z[0] - PH_R >= PART_Z0 + UM_RUNNER_H, "partition pocket behind a runner"
assert PART_PH_Z[1] + PH_R <= CLEAT_Z0, "partition pocket in the cleat notch"
# the end's screws enter the front post well outboard of the Blum runner front screws (5/8 into the inner face)
assert END_IN_L + 0.25 * IN <= POST_IN_L - 0.625 * IN, "end pocket screw meets a runner screw"
for _y in BOT_PH_Y:
    assert _side_y0 + PH_R + 0.25 * IN <= _y <= _side_y1 - PH_R - 0.25 * IN, "bottom pocket in a notch"
for _x in BOT_PH_X:
    assert POST_IN_L + PH_R <= _x <= POST_IN_R - PH_R and abs(_x - XC) >= T18 / 2 + 1 * IN, "bottom pocket at a notch or the partition"
# the bottom's notches clear the posts and the bottom reaches the posts' inner faces
for pn in ("post_fl", "post_rl"):
    assert vol(dict(INST)[pn] & bottom) < 1e-6
assert abs((bottom & _box(POST_IN_L - 1, YF0 + 1, BOT_Z0, 2, 5, T18)).volume - 1 * 5 * T18) < 1e-3, "bottom short of the post's inner face"

# Blum
assert abs(BOX_Z0 - BOT_Z1 - UM_BOTTOM_CLEAR) < 1e-6
assert TOP_Z0 - (BOX_Z0 + BOX_H) >= UM_TOP_CLEAR, "box too tall for the opening"
assert abs(BOX_D - SLIDE_LEN) < 1e-6
assert CASE_D - BACK_Y1 >= UM_MIN_DEPTH, f"case too shallow for the {inch(SLIDE_LEN)} in runner on the partition side: {CASE_D - BACK_Y1:.1f} < {UM_MIN_DEPTH}"
_runner_rear = YF1 - RUNNER_SETBACK - RUNNER_LEN
assert _runner_rear >= END_Y0 + 0.25 * IN, "post-side runner tail runs past the spacer strip"
assert UM_SCREW_Y[0] + RUNNER_SETBACK < POST - 0.25 * IN, "runner's first front screw misses the post"
assert abs(STRIP_X1 - POST_IN_L) < 1e-6 and STRIP_T > 0.75 * IN, "strip not flush with the post's inner face"
assert BOT_Z1 + UM_RUNNER_H + 0.25 * IN <= STRIP_SCREW_Z <= BOT_Z1 + STRIP_H - 0.25 * IN, "strip screw behind the runner"
assert END_PH_Z[0] - PH_R >= BOT_Z1 + STRIP_H + 0.25 * IN, "end pocket under the runner strip"
butts(strip_l, end_l, "x", END_IN_L)
butts(strip_l, post_fl, "y", YF0)
butts(strip_l, post_rl, "y", YB0 + POST)
butts(strip_l, bottom, "z", BOT_Z1)
assert BOX_Y0 > CLEAT_Y1 and BOX_Y0 > BACK_Y1, "box hits the cleat or back"
assert abs(BOX_Y1 - FACE_Y0) < 1e-6, "box front not against the drawer front's back face (it is glued on)"
assert BITE_TOP >= 0.75 * IN, "too little frame behind the box front for the brads"
assert 0.5 * IN < BITE_SIDE < 0.75 * IN, "stile overlap changed: update the brad notes"
assert PART_PH_Z[0] - PH_R >= BOT_Z1 + STRIP_H + 0.25 * IN, "partition pocket under a filler strip"
assert BRAD_L - T12 <= FACE_T - 0.125 * IN and BRAD_L - T12 > PANEL_T + (PANEL_Y0 - FACE_Y0), "brad length: short of the frame's face, too long for the panel"
for _dr_ in (_dl, _dr):                       # back-to-bottom screws: in the bottom's edge, clear of the bores and notches
    _bb = _dr_[3].bounding_box()
    for _u in BACK_SCREW_U:
        _p = Vector(_bb.min.X + _u, BOX_Y0 + T12 + 8, BOX_Z0 + BACK_SCREW_UP)
        assert _dr_[4].is_inside(_p), "back screw misses the bottom"
        assert _dr_[3].is_inside(Vector(_p.X, BOX_Y0 + T12 / 2, _p.Z)), "back screw is not in solid back"
        assert min(abs(_u - (RABBET_D + UM_HOOK_BORE[2])), abs(_u - (END_LEN - RABBET_D - UM_HOOK_BORE[2]))) > 1.5 * IN
        assert _u > UM_HOOK_NOTCH_W + RABBET_D + 0.5 * IN and _u < END_LEN - UM_HOOK_NOTCH_W - RABBET_D - 0.5 * IN
assert BACK_SCREW_UP - 2.0 > UM_RECESS and BACK_SCREW_UP + 2.0 < UM_RECESS + T12, "back screw off the bottom's thickness"
assert T12 - UM_HOOK_BORE[1] >= 1.9, "hook bore would break through the back"   # a 2 mm skin; test-drill scrap first
_dia, _depth, _off, _up = UM_HOOK_BORE
_bx = _dl[0].bounding_box().min.X + T12 + _off
_probe_air = Pos(_bx, BOX_Y0 + 1, BOX_Z0 + _up) * Rot(-90, 0, 0) * Cylinder(_dia / 2 - 0.5, _depth - 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
assert vol(_probe_air & part("drawer_back")) < 1e-3, "hook bore not cut"
_probe_wood = _box(_bx - 1, BOX_Y0 + _depth + 0.3, BOX_Z0 + _up - 1, 2, T12 - _depth - 0.6, 2)
assert abs(vol(_probe_wood & part("drawer_back")) - _probe_wood.volume) < 1e-3, "no wood between the bore and the back's front face"
_sx = _dl[0].bounding_box().min.X + T12
_notch_air = _box(_sx + 0.5, BOX_Y0 + 0.5, BOX_Z0 + 0.5, UM_HOOK_NOTCH_W - 1, T12 - 1, UM_HOOK_NOTCH_H - 1)
assert vol(_notch_air & part("drawer_back")) < 1e-3, "rear notch not cut"
_notch_wood = _box(_sx + UM_HOOK_NOTCH_W + 0.3, BOX_Y0 + 0.5, BOX_Z0 + 0.5, 2, T12 - 1, UM_HOOK_NOTCH_H - 1)
assert abs(vol(_notch_wood & part("drawer_back")) - _notch_wood.volume) < 1e-3, "rear notch too wide"
assert abs((BOX_Z0 + UM_RECESS) - (BOX_Z0 + UM_HOOK_NOTCH_H)) < 1e-6, "notch not flush with the bottom"

housed(part("front_panel"), part("front_stile"),
       _box(FRONT_X0[0] + STILE_W - TONGUE_L + 0.3, GY0 + 0.3, FRONT_Z0 + FRONT_H / 2, TONGUE_L - 0.6, TONGUE_T - 0.6, 10))
housed(part("front_rail"), part("front_stile"),
       _box(FRONT_X0[0] + STILE_W - TONGUE_L + 0.3, GY0 + 0.3, FRONT_Z0 + 2, TONGUE_L - 0.6, TONGUE_T - 0.6, STILE_W - TONGUE_L - 4))
housed(part("front_panel"), part("front_rail"),
       _box(FRONT_X0[0] + FRONT_W / 2, GY0 + 0.3, FRONT_Z0 + STILE_W - TONGUE_L + 0.3, 10, TONGUE_T - 0.6, TONGUE_L - 0.6))
housed(part("drawer_front"), part("drawer_side"),
       _box(_dl[0].bounding_box().max.X - RABBET_D + 0.3, BOX_Y1 - T12 + 0.5, BOX_Z0 + BOX_H / 2, RABBET_D - 0.6, T12 - 1, 10))
housed(part("drawer_bottom"), part("drawer_side"),
       _box(_dl[0].bounding_box().max.X - RABBET_D + PLAY / 2 + 0.3, BOX_Y0 + BOX_D / 2, BOX_Z0 + UM_RECESS + 0.5,
            RABBET_D - PLAY / 2 - 0.6, 10, T12 - 1))
housed(part("drawer_bottom"), part("drawer_front"),
       _box(XC / 2, BOX_Y1 - T12 + 0.3, BOX_Z0 + UM_RECESS + 0.5, 10, BOTTOM_REACH - 0.6, T12 - 1))
_bb_b, _bb_k = _dl[4].bounding_box(), _dl[3].bounding_box()
assert abs(_bb_b.min.Y - _bb_k.max.Y) < 1e-6, "bottom does not butt the back"

# volumes against analytic values
assert abs(part("front_stile").volume - (STILE_W * FACE_T * FRONT_H - TONGUE_L * TONGUE_T * FRONT_H)) < 1e-3
assert abs(part("front_panel").volume - (PW * PH * TONGUE_T + (PW - 2 * TONGUE_L) * (PH - 2 * TONGUE_L) * (PANEL_T - TONGUE_T))) < 1e-3
assert abs(part("drawer_bottom").volume - (END_LEN - PLAY) * BOTTOM_D * T12) < 1e-3
assert abs(part("end").volume - T18 * (END_Y1 - END_Y0) * (TOP_Z0 - PANEL_Z0)) < 1e-3, part("end").volume
assert abs(part("back").volume - T18 * (BACK_X1 - BACK_X0) * (TOP_Z0 - PANEL_Z0)) < 1e-3, part("back").volume

# Brian 2026-11-29: no 32nds, no 16ths: every blank's size sits on the 1/8 in (sheet thickness is the stock, not a cut)
for _p in PARTS:
    _sz = sorted(_p["solid"].bounding_box().size)
    for _d in (_sz[1:] if _p["material"] in (PLY18, BB12, PAINT_PANEL) else _sz):
        assert abs(_d / IN * 8 - round(_d / IN * 8)) < 1e-4, (_p["name"], _d / IN)

assembly = Compound(children=[s for _, s in INST] + [s for _, s in HW])

# ================================================================ outputs
TMP = os.environ.get("TMP_STL")
if TMP:
    SUBSETS = {   # SUBSET=case|posts|fronts|drawers|nocushion|drawer1 picks instances by name prefix for the renders
        "case": ("post_", "end_", "bottom", "partition", "cleat", "back"),
        "posts": ("post_",),
        "fronts": ("stile_", "rail_", "panel_"),
        "front1": ("stile_l", "rail_l", "panel_l"),
        "drawers": ("dside_", "dfront_", "dback_", "dbot_"),
        "drawer1": ("dside_l", "dfront_l", "dback_l", "dbot_l"),
        "nocushion": tuple(n for n, _ in INST + HW if n != "cushion"),
    }
    sel = SUBSETS.get(os.environ.get("SUBSET", ""), None)
    picked = [s for n, s in INST + HW if sel is None or n.startswith(sel)]
    export_stl(Compound(children=picked), TMP)

if os.environ.get("EXPORT"):
    HARDWARE_LINES = [
        {"part": "Blum TANDEM plus BLUMOTION 563H, 18 in (563H4570B)", "qty": 2, "unit": "pair",
         "material": "hardware", "notes": "one pair per drawer; 100 lb (Blum's static rating); runner fronts at the line of the fronts' back faces (Blum's inset rule, checked against Blum's installation sheet 2026-12-09); Rockler's 18 in kit #47648 includes locking devices and rear brackets, the brackets are not used"},
        {"part": "Blum locking devices T51.1901 R and L", "qty": 2, "unit": "pair", "material": "hardware",
         "notes": "front corners under the drawer bottom, screwed into the 1/2 box front: use #6 x 1/2 so the points stay inside it"},
        {"part": "Brass bar pull, 8 in", "qty": 2, "unit": "ea", "material": "hardware",
         "notes": "break-away machine screws long enough for 1/2 panel + 1/2 box front"},
        {"part": "Figure-8 tabletop fasteners", "qty": 4, "unit": "ea", "material": "hardware", "notes": "cleat to top"},
        {"part": "Kreg pocket screws 1-1/4 fine thread", "qty": 6 + 2 * 2 * len(END_PH_Z) + 2 * len(BACK_PH_Z), "unit": "ea",
         "material": "hardware", "notes": "into maple: ends and partition to the top near the front (6), ends to the posts "
         f"({2 * 2 * len(END_PH_Z)}), back to the rear posts ({2 * len(BACK_PH_Z)})"},
        {"part": "Kreg pocket screws 1-1/4 coarse thread", "qty": 2 * len(BOT_PH_Y) + len(BOT_PH_X) + len(PART_PH_Z),
         "unit": "ea", "material": "hardware", "notes": "into ply: bottom to the ends "
         f"({2 * len(BOT_PH_Y)}) and the back ({len(BOT_PH_X)}), partition to the back ({len(PART_PH_Z)})"},
        {"part": "Wood screws #8 x 1", "qty": 4, "unit": "ea", "material": "hardware",
         "notes": "cleat to the back from inside, countersunk"},
        {"part": "Wood screws #6 x 1", "qty": 2 * len(BACK_SCREW_U), "unit": "ea", "material": "hardware",
         "notes": f"drawer backs into the bottoms' rear edges ({len(BACK_SCREW_U)} a drawer), countersunk, pre-drilled 3/32"},
        {"part": "Wood screws #8 x 1-1/2", "qty": 2 * len(STRIP_SCREW_Y), "unit": "ea", "material": "hardware",
         "notes": "spacer strips to the end panels from inside, countersunk, pre-drilled; glued too"},
        {"part": f"Brads, 18 ga x {inch(BRAD_L)} in", "qty": 2 * BRAD_N + 4 * FILL_BRADS, "unit": "ea", "material": "hardware",
         "notes": "drawer fronts to the box fronts with glue, nailed from inside the box into the top rail only (4 a drawer); the four filler strips, 6 each"},
        {"part": "Wood screws #8 x 2", "qty": len(PART_SCREW_Y), "unit": "ea", "material": "hardware",
         "notes": "up through the bottom into the partition's edge, countersunk, pre-drilled"},
        {"part": "Iron-on maple edge banding, 7/8", "qty": 1, "unit": "roll", "material": "hardware",
         "notes": f"the ends' bottom edges (about {inch(2 * (END_Y1 - END_Y0))} in all), painted with them"},
        {"part": "Bench cushion", "qty": 1, "unit": "ea", "material": "soft goods",
         "notes": f"about {inch(TOP_W - 0.5 * IN)} x {inch(TOP_D)} x {inch(CUSHION_H)}, boxed"},
    ]
    write_cut_list(PARTS, f"{PROJ}/cutlist.md", csv_path=f"{PROJ}/cutlist.csv",
                   title=f"Freestanding bench {inch(TOP_W)} x {inch(TOP_D)} on {inch(POST)} in posts (two drawers, {inch(CLEAR)} in clear floor)",
                   units="in", denom=32, extra_lines=HARDWARE_LINES)
    # sheet goods are bought, not cut, to thickness: show the stock name, not 23/32 or 15/32 (Brian 2026-11-29: no 32nds)
    _md = open(f"{PROJ}/cutlist.md").read()
    _md = _md.replace(f"| {inch(T18)} x ", "| 3/4 ply x ").replace(f"| {inch(T12)} x ", "| 1/2 ply x ")
    _md = _md.replace("Inches rounded to the nearest 1/32.", "Every cut is on the 1/8 in. Sheet thickness is the stock as bought (3/4 ply runs about 1/32 under).")
    open(f"{PROJ}/cutlist.md", "w").write(_md)
    export_step(assembly, f"{PROJ}/freestanding_bench.step")
    print("exported cutlist + step")

if os.environ.get("SHOW"):
    from ocp_vscode import show, set_port, Camera
    set_port(3939)
    show(*[s for _, s in INST + HW], names=[n for n, _ in INST + HW],
         reset_camera=(Camera.RESET if os.environ["SHOW"] == "reset" else Camera.KEEP))

print("OK  parts:", [p["name"] for p in PARTS])
print(f"top {inch(TOP_W)} x {inch(TOP_D)} at {inch(SEAT_Z)}  posts {inch(POST)} sq x {inch(TOP_Z0)}, outer faces {inch(X1 - X0)} apart  "
      f"clear floor {inch(CLEAR)}  fronts {inch(FRONT_W)} x {inch(FRONT_H)}  opening {inch(OPEN_W)} x {inch(OPEN_H)}  "
      f"box {inch(BOX_W)} x {inch(BOX_H)} x {inch(BOX_D)} (inside height {inch(BOX_H - UM_RECESS - T12)})  "
      f"rear posts {inch(YB0)} off the wall, top past them {inch(REAR_OVERHANG)}  "
      f"inside depth {CASE_D - BACK_Y1:.1f} mm (Blum {UM_MIN_DEPTH:.0f})  runner tail {YF1 - RUNNER_SETBACK - RUNNER_LEN - END_Y0:.1f} mm in front of the rear post")
