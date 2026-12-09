---
title: Santa Cruz City tag brief
type: brief
project: Santa-Cruz-City-tag
date: 2026-12-08
status: option A modeled, 3MF slice-verified, not printed, waiting on Brian's look
tags: [santa-cruz-city-tag, 3d-print, bambu-x2d, petg, multicolor, luggage-tag]
---

# Santa Cruz City tag

Luggage / backpack tag carrying the Santa Cruz City soccer crest (the club's current shield logo), for the Bambu X2D. Sister project to [[Sharks-nametag/brief|the Sharks nametag]], which Brian pointed to as the reference on 2026-12-08 ("look at the other santa cruz sharks luggage tag file").

## Source artwork

- `images/logo-source-desktop.jpeg`: Brian's Desktop file `images.jpeg`, a phone screenshot, 335 x 597 px. The crest itself is 302 x 376 px (x 16 to 318, y 111 to 487), with black bars above and below and a Google Lens badge at lower left outside the shield.
- A sharper copy exists on the club's own site (Santa Cruz City Youth Soccer Club, Squarespace): `Santa Cruz City Logo FINAL (1).jpg`, 724 x 900 px. NOT downloaded yet; needs Brian's OK.
- Colours in the art: navy, light blue, white. Three filaments, inside the AMS limit of four.
- Elements: navy shield border with a white keyline inside it; light blue sky with three birds, a white sun disc and a navy wave over a navy water band; SANTA CRUZ in navy condensed caps on an arc; CITY in light blue; navy bottom panel with a soccer ball.

## Starting point (from the Sharks tag, to be confirmed)

- White PETG Basic base, navy and light blue raised in two 0.6 mm tiers (Sharks: base 3.36, tag 4.56 mm, 37 layers at 0.12 with a 0.2 first layer), printed face up.
- Back: name, number and team years inlaid flush in the bed face, mirrored.
- 5.2 mm hang hole.
- 0.4 nozzle, `0.12mm High Quality @BBL X2D`, the locked Sharks recipe (arachne, no ironing, 2-loop skirt, fill-core modifier over the letters, object key, back-text modifier). See [[lettering-x2d]] and `projects/Sharks-nametag/final/README.md`.
- Every element traced 1:1 from the source, per the logo fidelity rule. Nothing rebuilt from primitives.

## Options page (2026-12-08)

`tag-options.html`, built by `pipeline/options_page.py` from the Desktop screenshot, all at one scale with the Sharks 3 in disc ghosted for size:

| option | shape | overall | crest | area vs Sharks disc |
|---|---|---|---|---|
| A | die-cut shield, 3 in tall, eyelet on top | 61 x 87 mm | 61 x 76 mm | 88% |
| B | die-cut shield, 3 in wide, eyelet on top | 76 x 105 mm | 76 x 95 mm | 136% |
| C | crest on the Sharks 3 in disc | 76 x 76 mm | 46 x 58 mm | 100% |

Measured detail widths (source px times the option's scale; good to about 0.2 mm from this screenshot):

| detail | source px | A | B | C |
|---|---|---|---|---|
| SANTA CRUZ letter strokes | 10 | 2.0 mm | 2.5 mm | 1.5 mm |
| navy border | 9 | 1.8 mm | 2.3 mm | 1.4 mm |
| bird bodies | 4.2 | 0.8 mm | 1.1 mm | 0.6 mm |
| bird wing tips, ball seams | 2 | 0.4 mm | 0.5 mm | 0.3 mm |

The ball is small in this crest at any of these sizes (about 11.5 mm across in A, 14 mm in B), so its seams sit at or under the 0.4 nozzle's single-bead floor (about 0.45 to 0.5 mm) in all three.

## Decision: option A (Brian 2026-12-08, "A, 3 in tall")

Die-cut shield, crest 3.00 in tall, round eyelet on top. Brian did not answer the back-text or the logo-download questions, so the model defaults to the Sharks back layout with MAX / 18 / 2015-2016 as the example (env `KID_NAME`, `KID_NUMBER`, `TEAM_YEARS`), and the trace uses the Desktop screenshot. The sharper club-site logo was NOT downloaded.

## Model (2026-12-08)

`santa-cruz-city-tag.py` (build123d, the canonical CAD), fed by `traced.json` from `pipeline/trace.py`.

| item | value |
|---|---|
| overall | 61.20 x 87.00 x 4.52 mm (2.41 x 3.43 in) |
| crest | 61.20 x 76.20 mm, 0.2020 mm per source px |
| white base | 0 to 3.32 mm (0.20 + 26 x 0.12) |
| light blue tier (sky, CITY) | 3.32 to 3.92 mm (5 layers) |
| navy tier (border, wave, birds, SANTA CRUZ, bottom panel, ball) | 3.32 to 4.52 mm (10 layers) |
| back inlay (navy, mirrored) | 0 to 0.56 mm (first 4 layers) |
| hang hole | 5.2 mm, centre 4.3 mm above the crest's top edge, 3.9 mm of wall |
| eyelet lobe | R 6.5, sunk 2.2 mm into the top edge, 3 mm blend |
| layers | 37 at 0.12 (0.20 first), same count as the Sharks tag |
| volumes | white 12.95, navy 2.10, light blue 0.43 cm3 |

Every colour sits on the 0.20 + 0.12 layer grid (asserted). The white field, the keyline, the sun and the ball's white are the base showing through; nothing white is raised.

### Trace (`pipeline/trace.py`)

- Edges are located on the JPEG's luminance, which is full resolution; colour (blocky in a JPEG) only decides which inks meet at an edge. A first pass that located edges by colour gave ragged light blue outlines.
- An unsharp mask (amount 2.0, sigma 1.5 px) lifts the 1.5 to 2 px navy strokes (ball seams, wing tips) back over the 50% level; without it the ball's white patches merged. Sharpened pixels only count as navy where the colour itself shows dark ink, which removes the false navy specks the sharpening leaves at light blue letter corners.
- Result: 16 navy shapes (border, 3 birds, wave and water band, 9 letters, bottom panel, ball core), 5 light blue (sky, C, I, T, Y). Check image: `images/trace-check.png`.

### Outline cleanup (in the model)

Each traced ring is resampled at 0.5 px, corners (over 30 degrees across 3 px) are kept, runs between corners straighter than 0.5 px become straight lines, and curved runs are smoothed in proportion to their length (kills the JPEG's 8 px block wobble on the long shield edges without rounding letter corners). Navy area moves under 1.5% (asserted). Light blue is traced running on beneath the navy next to it and then cut with the finished navy outline, so the two inks share one edge with no gap; the three inks tile the crest exactly (asserted).

### Width audit (report only, per the logo fidelity rule)

Navy area narrower than 0.30 mm: 2.0 mm2; than 0.45 mm: 13.0 mm2; than 0.60 mm: 20.2 mm2; than 0.90 mm: 31.8 mm2, out of 1423 mm2. That is the ball seams, the wing tips and the ball's outline ring. Nothing was widened.

### Known limit

The ball is 11.5 mm across and comes from about 57 source px, so its seams are a faithful trace of a blurry original: recognisable, slightly ragged close up (`images/render-close-ball.png`). A sharper source file is the fix; `LOGO=<file in images/>` reruns the trace (the crop rows and thresholds in `trace.py` are tuned to the screenshot and would need a look).

### Files

- `santa-cruz-city-tag.py`, `traced.json`, `santa-cruz-city-tag-2d.json` (outlines in tag mm for the print-file builder)
- `santa-cruz-city-tag-white.stl`, `-navy.stl`, `-blue.stl` (print orientation, crest up, on Z=0)
- `images/render-*.png` from `pipeline/renders.py`; `images/trace-check.png`
- `tag-options.html` from `pipeline/options_page.py`

## Print file (2026-12-08)

`santa-cruz-city-tag.3mf`, built and verified by `pipeline/make_print_3mf.py` (rebuilds the model, assembles through the Bambu CLI, patches the project settings, injects the modifiers, round-trips, slices offline and proves the result from the G-code; about 25 s). Intermediates and the evidence live in `pipeline/build/` (git-ignored): `report.json`, `letters-santa-cruz-L37.png`, `letters-city-L32.png`.

```bash
.venv/bin/python projects/Santa-Cruz-City-tag/pipeline/make_print_3mf.py
KID_NAME=MAX KID_NUMBER=18 TEAM_YEARS=2015-2016 ACCEPT_LETTER_SPECKS=1 .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/make_print_3mf.py
```

| item | value |
|---|---|
| printer / process | Bambu Lab X2D 0.4 nozzle, 0.12mm High Quality @BBL X2D, the locked Sharks process keys |
| filaments | 1 white #FFFFFF, 2 navy #031D39, 3 light blue #4AA4E0, Bambu PETG Basic x3, Textured PEI 70 C |
| layers | 37 (white 1 to 27, navy 1 to 4 and 28 to 37, light blue 28 to 32; proven from the G-code) |
| slicer estimate | 1 h 28 min 53 s (expect about 1.4x in real time on a colour-change plate) |
| filament | white 14.02 g, navy 5.13 g, light blue 1.91 g, 21.06 g total |
| filament changes | 12 |
| tag / tower | tag centred at (128, 128); tower at (40.0, 108.5), brim 12.1 mm from the tag |

Modifiers in the object (object key `detect_narrow_internal_solid_infill 0`):

| modifier | z band (layers) | keys | note |
|---|---|---|---|
| SANTA CRUZ letters | 3.92 to 4.60 (33 to 37) | wall_loops 1, top_one_wall_type all top, top and internal solid line width 0.3, infill_direction 90 | outlines + 0.3 mm, the validated Sharks form; top fill runs along the stems (90.0 degrees, 100%) |
| CITY letters | 3.32 to 3.94 (28 to 32) | same, with infill_direction 0 | its top is layer 32, the opposite parity, so direction 0 is what puts the fill along the stems; without a modifier CITY sliced as two walls plus 135 degree fill with face voids |
| back text | 0.16 to 0.56 (2 to 4) | internal_solid_infill_pattern concentric | wholly inside the body (outside volume 0, asserted) |

The two letter modifiers stand 0.3 mm proud of the letters, so Studio shows them as thin translucent halos. A version kept inside the body was sliced and does NOT give the same toolpaths (walls move 0.02 to 0.05 mm on the SANTA CRUZ layers, up to 0.25 mm under CITY), so the validated buffered form ships. This is the one departure from [[feedback-modifiers-inside-the-body]].

### Letter-void gate: accepted with specks (my call, flagged to Brian)

The recipe's target is 0.00 mm2 of stacked voids in the letters. This tag measures 0.134 mm2 in SANTA CRUZ (8 specks of 0.012 to 0.022 mm2) and 0.014 mm2 in CITY (1 speck). None is open in the letter face (that is a hard assert and it passes; without the modifiers the same letters carry 0.435 and 0.21 mm2 of face voids). Four are sharp outline corners the single wall rounds slightly; five are pockets at slanted stroke ends that the top layer covers. The builder stops at this gate unless `ACCEPT_LETTER_SPECKS=1` is set, which accepts only corner and buried specks of 0.03 mm2 or less; the shipped 3MF was written that way. The likely cause is this font's sharper corners and the 4 degree lean of SANTA CRUZ on its arc. Unproven in print: this font, the CITY treatment, and the wider sparse strip the slicer leaves in white layers 24 to 27 under the CITY strokes (hidden under five solid light blue layers).

### Not verified

- The file opened in the Studio GUI (the CLI here has no GL; the 3MF has no thumbnail).
- Any print. No coupon was printed; the first tag is the gate print.
- The installed nozzle (printer did not answer on the LAN). The file needs the 0.4.
- Any name other than MAX 18.

### Studio checklist

1. Fit the 0.4 nozzle and select `Bambu Lab X2D 0.4 nozzle` BEFORE opening the file; never re-select the printer preset with the project open (it resets the process to 0.20 Standard).
2. Open as a project, keep the project's presets. One object, three parts, three MOD parts.
3. Filaments 1 white, 2 navy, 3 light blue, all PETG Basic; check the AMS mapping rows in the Send dialog.
4. Flushing Volumes: Re-calculate (the file carries 280 placeholders).
5. Textured PEI 70 C, top vent open, chamber fan on cool.
6. Slice: about 1 h 29 min, 21 g, 37 layers, 12 changes. A very different time means the wrong preset or nozzle.
7. Do not auto-arrange; the tower sits left of the tag. The 2-loop skirt should be there.
8. Preview layer 37 (SANTA CRUZ) and layer 32 (CITY): one wall, fill lines running up the stems.

## Open with Brian

1. His look at the model and the 3MF in Studio: tier heights, the ball, the eyelet.
2. Back text and quantity: the Sharks layout for the same roster, or something else. Not answered yet.
3. A sharper logo file (the club site has one at 724 x 900). Not answered yet; nothing downloaded.

## Log

- 2026-12-08: project created; Desktop logo copied in; Sharks and Logodude tag pipelines reviewed for reuse; options page built. Printer was unreachable over LAN (`scripts/x2d-status.py` timed out), so the installed nozzle is unconfirmed. No CAD yet.
- 2026-12-08: Brian picked A. Trace, model, STLs and renders built; pushed to the OCP viewer (viewer window could not be screenshot-verified on this Wayland session). Print-file builder in progress.
- 2026-12-08: `santa-cruz-city-tag.3mf` built and slice-verified (37 layers, 1 h 28 min 53 s, 21.06 g, 12 changes); letter-void gate accepted with nine sub-0.03 mm2 corner / buried specks. Retrospective: [[santa-cruz-city-tag]].
