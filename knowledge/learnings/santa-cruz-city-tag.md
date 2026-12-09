---
title: Santa Cruz City tag retrospective
type: learning
project: Santa-Cruz-City-tag
date: 2026-12-08
status: modeled and sliced, not printed
tags: [santa-cruz-city-tag, logo-trace, lettering, petg, multicolor, x2d]
---

# Santa Cruz City tag retrospective

Three-colour PETG crest tag, die-cut shield 3 in tall, built on the Sharks recipe ([[lettering-x2d]], [[sharks-nametag]]). Project log: `projects/Santa-Cruz-City-tag/brief.md`. This entry covers the model and the print file; add the print result after the gate print.

## What worked

- **Tracing a small JPEG logo (crest 302 px wide).** Locate edges on luminance, which a JPEG stores at full resolution; use colour only to say which inks meet at an edge. Locating edges on colour gave ragged light blue outlines because the colour planes are subsampled and blocky.
- **Unsharp mask before the 50% contour** (amount 2.0, sigma 1.5 px) brings 1.5 to 2 px strokes back: without it the soccer ball's white patches merged and the birds lost their wing tips. Straight edges do not move, because the sharpening is symmetric about them.
- **Gate sharpened pixels by colour evidence.** Sharpening undershoots on the light blue side of a blue/white edge and invents navy specks at letter corners; requiring a minimum navy fraction by colour (0.18) removes them. Keep the light blue trace on plain luminance, or the same overshoot punches white halos around navy shapes sitting in blue.
- **One shared edge between inks.** Trace the lighter ink running on beneath the darker one, clean both, then cut the lighter with the finished darker outline. The inks then tile the artwork exactly (asserted) with no gap or overlap.
- **Corner-preserving cleanup in place of line/arc refitting:** resample at 0.5 px, keep corners (over 30 degrees across 3 px), straighten runs with under 0.5 px of sag, and smooth curved runs with a sigma proportional to run length (clip 0.7 to 4 px) with the end points pinned. The long sigma removes the JPEG's 8 px block wobble from long edges; the short one keeps letter corners. Navy area moved under 1.5%.
- **All booleans in 2D (shapely), OCC only extrudes.** `Face(outer_wire, inner_wires)` straight from the polygons and `extrude(..., dir=(0, 0, 1))`; the whole model builds and self-checks in about 3 s.
- **Layer-grid thicknesses** (0.20 + n x 0.12) for every tier, asserted, so each colour's layers can be proven from the G-code.

## What failed or surprised

- `extrude` without `dir` sent clockwise rings and the mirrored back text downward (known gotcha; the bounding-box assert caught it).
- **The recipe's 0.00 stacked-void target was not reached on this font**: 0.134 mm2 in SANTA CRUZ and 0.014 mm2 in CITY, all sub-0.03 mm2 specks at sharp outline corners or buried under the top layer, none open in the letter face. Accepted behind an explicit switch. Likely cause: sharper corners than the Sharks letters and a 4 degree lean on the arc, so stroke ends are not square to the 0/90 fill.
- **Letters that top out on an even layer need `infill_direction 0`.** CITY tops out on layer 32; with the Sharks value of 90 its top fill ran across the stems. Check parity per word, not per part.
- **A letter modifier kept inside the body is not equivalent** to the Sharks form (outlines + 0.3 mm): walls moved 0.02 to 0.25 mm in the layers below the top. The buffered form shipped; the back-text modifier is inside the body.
- Letters standing directly on the base (CITY) make the slicer leave a wider sparse strip in the last base layers under each stroke once the modifier sets one wall. Hidden, but unproven in print.
- The Wayland desktop session could not be screenshotted (`scrot` returns a blank frame), so the OCP viewer push could not be confirmed from the agent side.

## Settings and numbers

0.4 nozzle, 0.12mm High Quality @BBL X2D, PETG Basic x3, Textured PEI 70 C, locked Sharks process keys. 37 layers, estimate 1 h 28 min 53 s, white 14.02 g, navy 5.13 g, light blue 1.91 g, 12 filament changes.

## Measured fits

None yet: not printed. To record after the gate print: hang hole (5.2 mm modeled), how the 0.4 mm ball seams and wing tips came out, letter faces, CITY base strip.

## Decisions locked

- Option A: die-cut shield, crest 3 in tall, eyelet on top (Brian 2026-12-08).
- Sharks tag recipe as the template (Brian 2026-12-08).
- Crest traced 1:1; thin details left as drawn.
