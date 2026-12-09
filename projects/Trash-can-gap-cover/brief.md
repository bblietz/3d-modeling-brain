---
title: Trash can gap cover
type: project-brief
date: 2026-11-30
status: options shown, waiting on Brian's pick and measurements
tags: [x2d, friction-fit, kitchen]
---

# Trash can gap cover

Friction-fit strip that closes the slot between the back of the pull-out door
and the front edge of the trash can shelf. Brian, 2026-11-30: "Create a
friction fit gap cover for my trashcan ... Create an html with options".

## Read from the photos (images/, converted from HEIC)

| Dimension | Read | Confidence |
|---|---|---|
| Gap, door back to shelf edge | about 5/16 in (8 mm) | low, 1/4 to 3/8 in; needs measuring |
| Gap length (shelf width) | about 17-5/8 in (448 mm) | good |
| Shelf strip, gap to can cutout | about 3/4 in | fair |
| Shelf thickness | 3/4 in assumed | not visible |
| L brackets across the gap | about 1 in wide | count and positions unknown |

Longer than the bed, so two halves of about 224 mm, notched at the brackets.

## Options page

`options.html`: A spring-fin cap (recommended), B crush-rib plug
([[friction-fits-x2d]]), C snap-under hook, D TPU bulb seal; top style flat
or ramp. No CAD yet.

## Open

- Brian's pick (option and top style)
- Gap width at left, middle, right; shelf thickness; clear depth in the slot
- Bracket count, width and positions

## 2026-11-30: pick and first CAD

Brian: "A, ramp". `gap_cover.py` (build123d) builds it from placeholder site
numbers: gap 8 mm, shelf 19 mm, two guessed bracket notches. Ramp 1/2 in tall
at the door, 15 mm onto the shelf; fins 1.24 mm, relaxed 9.5 mm, 14.6 mm deep,
1.15 % bending strain. Two halves of 223.8 mm, printed standing on end, PETG.
STLs: `gap-cover-half1.stl`, `gap-cover-half2.stl`. No 3MF or slice yet;
waiting on the measured gap, shelf thickness and bracket positions.

## 2026-11-30: measured, clips inset, 3MF sliced

Brian: gap .25 in, shelf .75 in, two brackets "one on each side", none up the
door; "make the gap filler the width of the horizontal surface and put the
clips inset from the edge to avoid the bracket".

- Fins only between 6-1/4 in from each end (about 2-1/2 in per half, at the
  seam); underside relief 5 mm high from 3 to 6-1/4 in from each end for the
  bracket foot (zone read from IMG_1821, NOT confirmed by Brian).
- Fins relaxed 7.85 mm in the 6.35 mm gap, 15.6 mm deep, strain 0.97 %.
- Both halves print standing with the fin (seam) end on the bed; 45 degree
  lead-in where the underside returns; mesh check finds no overhang past 47.
  First pass had half 1's fins starting in mid-air at z 159.
- `gap-cover.3mf` via `pipeline/make_print_3mf.py`: one plate, PETG Basic,
  0.30 Standard, 0.6 nozzle, 2 walls, 5 mm brim, skirt kept. Slice: 2 h 47 min,
  41.2 g, 746 layers, no slicer warnings.
- Risk: each half necks to about 58 mm2 between 65 and 148 mm up; may wobble.
  A narrower relief (once the bracket position is known) fixes it.
- Not opened in the Studio GUI, not printed.

## 2026-11-30: flat cap, three pieces (supersedes the ramp entries above)

Brian: "just make it the flat cap". A flat cap cannot pass over the bracket
feet, so the cover is three pieces that stop at the brackets: two ends of
3-3/4 in and a middle of 6-1/8 in, with a 2 in window at each bracket
(3-3/4 to 5-3/4 in from each end, read from IMG_1821, NOT confirmed).

- Cap 1.6 mm thick, 15 mm onto the shelf; fins full length on every piece,
  relaxed 7.55 mm in the 6.35 mm gap, 15.6 mm deep, strain 0.77 %.
- Print: flat, cap down, fins up, no supports, no brim, skirt kept.
- `gap-cover.3mf` (one plate, three objects): PETG Basic, 0.30 Standard,
  0.6 nozzle. Slice: 47 min, 28.9 g, 57 layers, no warnings, no bridge or
  overhang features. Fins print as two outer beads plus gap fill.
- STLs: `gap-cover-end-left.stl`, `gap-cover-middle.stl`,
  `gap-cover-end-right.stl`.
- Not opened in the Studio GUI, not printed. Fins flex across the layers in
  this orientation; watch for a fin cracking on first fit.

## 2026-11-30: two halves with a dovetail joint (current design)

Brian: "make the device in as few parts as possible, create a way to snap or
fasten them together". Two is the minimum (448 mm gap, 256 mm bed).

- Brackets re-read as sitting IN the gap (screwed to the shelf's front edge),
  so the flat cap runs the full 17-5/8 in; fins are left off for 6-1/4 in from
  each end (bracket position still unconfirmed), about 5 in of fins across
  the seam.
- Joint: dovetail tab on half 1 (neck 5, head 9, 7 mm long, in the cap over
  the shelf), socket in half 2 with 0.15 mm per side; pressed together from
  above. Fit untested.
- `gap-cover.3mf`: one plate, both halves flat, cap down. Slice: 37 min,
  23.0 g PETG, 57 layers, no warnings, no bridges or overhangs; skirt clears
  the bed edge by 8.75 mm.
- STLs: `gap-cover-half1.stl`, `gap-cover-half2.stl`. Earlier three-piece and
  ramp versions are superseded.
- Not opened in the Studio GUI, not printed.

## 2026-11-30: top edge roundover

Brian: "top edges should have a VERY slight roundover". 0.5 mm radius on the
cap's top outer edges (both long edges and the two outer ends); the seam
between the halves stays square so the joint closes flush. The top is the bed
face, so at 0.30 mm layers the round is about two layers. Re-sliced: 37 min,
22.9 g, 57 layers, no warnings, no bridge or overhang features.

Same day: Brian, "actually not the edge that sits against the vertical panel".
The door-side long edge is square again; the can-side edge and the two outer
ends keep the 0.5 mm roundover. Re-sliced, same time and weight.
