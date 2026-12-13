---
title: Sonos Beam wall mount
type: learning
project: Sonos-Beam-wall-mount
created: 2026-12-11
tags: [x2d, petg, asa, wall-mount, sonos, bracket, build123d]
---
# Sonos Beam wall mount

Round 2 (2026-12-11): ONE printed piece on the layout of Sonos's own wall mount (a flat plate under the speaker, two upturned wall flanges, an open cable notch between them, two raised bosses under the speaker's sockets), shortened from 638 to 240 mm to fit the printer and sized up for plastic, holding the speaker 50 mm off the wall. Round 1 was two L-shaped arms plus a drill guide; Brian dropped it the same day.

Brian's words (2026-12-11): a 3D printed wall bracket, "black", "research if PLA, PETG or another material like ABS is better", "the bottom of the sonos speaker has mouting holes to attach the bracket to the speaker, align these for use", then "make sure to leave enough room behind the speaker for an HDMI cable". After round 1: "device should be a single piece", then, with a photo of Sonos's mount, "Use this design and recreate it.  This is the one sold by Sonos.  Note that this is metal, so adjust accordingly for stregth", and "will it fit if you print verticalliy?" (no).

Built 2026-12-11, not printed. Brian picked the recommended set on the round 2 page ("Yes, recommended": printed flat, 50 mm gap, PETG Basic black). Print model `beam_plate.py`, one-plate `beam-mount.3mf`, sliced at 6 h 23 min and 378 g. He has not measured the speaker, so the four numbers the part hangs on are still the researched ones.

## What worked, the build (2026-12-11)

- One geometry function for the page and for the print. The print model calls the concept's `plate_flat()` and its `check_flat()`, so what Brian picked on the page is what is released and no dimension exists twice. The refactor that made the checks callable was proven by byte-identical concept outputs before and after.
- Layer height chosen from the part's own levels. At 0.25 mm the plate top (10.0), the boss tops (12.5) and the flange tops (60.0) are whole layers; at the stock 0.30 the 2.5 mm boss prints 2.7 tall and the plate 9.9 thick. On a part whose fit is one small step, pick the layer height that divides the step, prove the printed heights from the G-code (highest plastic in a spot), and round a measured step DOWN to the layer grid.
- The build script copies the 3MF and its report into the project only after every check has passed. A failed run leaves nothing in the project folder that could be mistaken for a release.
- "Solid" proven three ways that do not share a failure: 31 windows at the screw holes, flange roots and gussets (0.911 to 1.035 plastic per volume); weight against volume (378.1 g of 397.5 g is 0.951, the preset's 0.95 flow ratio); and a one-off sum of E per layer against the mesh's section area (0.935 to 0.960 in all 240 layers). The per-layer sum is ten lines and finds a hollow band anywhere, with no windows to place.
- Check pictures as OpenSCAD renders of the released STL, tiled with PIL, plus mesh-plane sections with the screws, washers and a bit holder drawn in. matplotlib's depth sorting drew the flanges through the plate on this part.
- Reading the printer before promising anything: it showed standard flow on the 0.6 and no PETG in the AMS, both of which change what Brian has to do before pressing print.

## What failed, the first print (2026-12-13)

FIRST PRINT STOPPED 2026-12-13 (Brian sent a photo, `images/first-print-2026-12-13.jpg`): he printed `beam-mount.3mf` in white PETG Basic and cancelled it by hand inside the plate's first 10 mm (printer: FAILED, fail_reason 0300 400C = cancelled, no HMS error, AMS 19% RH). One end of the plate (the outer 27 mm and the whole wall-side tab) is ploughed up: the same solid layer that is clean elsewhere, ridged where the nozzle dragged through plastic standing too high. Cause I hold: my 100% solid plate (240 x 146 mm, 40 layers) leaves surplus plastic nowhere to go. Unknown: why that end first (the end lifting off the plate, or the bed high there). The round 2 page now carries the failure and Choice 4, how the plate is filled: A (recommended) 1.5 mm solid skins, 4 walls, 40% core, solid modifiers round both speaker bolts, under the flanges and gussets and in the flanges, about 5 h 04 / 285 g; B 90% everywhere, 6 h 18 / 360 g; both with a 5 mm brim. Numbers from `pipeline/trial_recipes.py` (`build/recipe-trials.json`). 

REBUILT 2026-12-13 (Brian: "Fix this", taken as recipe A, the recommended card): `beam-mount.3mf` now has ONE modifier part, "MOD plate core: lighter fill" (sparse_infill_density 40%, z 1.5 to 8.5, 3 mm inside the plate outline and 3 mm clear of the flange, gusset and boss footprints, 0 of 28,616 samples outside the body), the object still at 100%, plus a 5 mm outer brim (the print reaches 2.4 mm from the bed's left and right edges). Real slice: 5 h 08 min, 281.3 g, no warnings; core windows read 0.38 plastic per volume, both skins 0.95, every screw-hole window solid, max 1.035 (gussets; the check now fails over 1.05). sha256 starts d739e8e14e1d3d82. NOT printed; not opened in Studio. Plate stress about 1.2 MPa with the core counted as nothing (limit 2).

- Lesson: never pack a large plate 100% solid in PETG. Solid skins plus a sparse core, with solid modifiers only at screws and load paths.
- Lesson: my slice check was one-sided. It proved every window reached 0.85 plastic per volume and never flagged windows over 1.0 (the gusset windows read 1.035).
- Lesson: a 240 mm part 8 mm from the bed edge with no brim has nothing holding its ends down.

## What failed, the build

- "Printer unreachable" was a stale address. The printer's DHCP lease had moved (192.168.1.50 to .11) and I reported an MQTT timeout to Brian as an unconfirmed printer. His answer: "printer should be available.  Bambu labs can connect". A timeout is a stale address, not a printer that is off. `scripts/x2d-status.py` now finds the printer by its SSDP broadcast (UDP 2021) when the stored address does not answer.
- The shared `plastic_density` helper (in `projects/Fishing-rod-holder/pipeline/make_print_3mf.py`) reads a G2/G3 arc as its chord. The four wall loops round a slot's end are semicircles, so their plastic was credited across the hole, and the windows past the slot ends read 0.73 on a part that was full. Fixed here in this project's own `read_moves` (arcs cut into chords of 0.5 mm at most) and a local `plastic_density`. The shared helper is unchanged: any project that puts a window beside a round hole or slot end with it will read falsely low.
- The first check pictures carried 10 px default-font labels that could not be read on the page. Anything that goes on the page gets a real font size, and gets looked at on the page.
- I wrote a page sentence for the measured case that only read right in the unmeasured case. Text that depends on a flag gets both branches written out.
- Two runs of the same build differed by 28 s (22,929 and 22,957 s) with identical grams. Quote slice times to the minute.

## What worked, round 2 (the single piece)

- Steel to plastic by numbers, not by eye. Stiffness goes with E times thickness cubed: 10 mm of PETG (about 2000 MPa) is about as stiff as 2 mm of steel (200000 MPa) when new. Strength by the sustained allowables in [[sustained-load-materials-x2d]], with the layer direction named for every section.
- Gussets are what make a flat-printed L safe. Lying flat, the flange corner is the one place loaded ACROSS the layers: 1.79 MPa as a bare 8 mm flange (over the 1.5 limit). Two 5 mm gussets per flange turn the root into a section 46 mm deep and bring it to 0.23 MPa. Work the root as flange plus gussets about their common centroid.
- "Will it fit vertically?" answered with one to-scale bar chart: the speaker, Sonos's plate, the printer's corner-to-corner diagonal, its height, its bed, and the piece. The diagonal bar (446 mm, and only for a thin rod) ends the "what about at an angle" follow-up before it is asked. A rectangle W wide fits a 256 mm bed diagonally only up to about 362 - W long, so a 146 mm deep plate gains nothing from turning.
- Showing what a support-free print forces. Standing on end, every surface has to start from plastic, so the flanges become 45 degree ears, the notch a V, the round corners straight cuts, and only two wall screws fit. Drawn beside the flat version, the cost of "the strongest orientation" is visible instead of argued.
- Hand numbers first. Every stress and deflection figure was worked by hand, and the script's output had to match before it went on the page (it did, to two digits).
- The page generator was written and browser-tested against a stub JSON and stand-in pictures while the geometry and renders were still in progress. The JSON's key names were the contract between the three scripts.
- The second picture agent was briefed with frozen geometry, round 1's helpers to reuse, and "write the script early, save each picture as it is made". Eleven renders came back in one pass (about 36 minutes), and I viewed every one before building the page.
- Concept geometry in one file with its checks as asserts (plug clearance by `distance_to`, feet over the plate and washers off the gussets by `trimesh.contains` probes, bed fit with skirt room, the 45 degree rule on the standing version's mesh). Built and passed on the first run; only the renders were delegated.

## What failed, round 2

- Round 1 drew my own two-arm shape, and a one-piece variant of my own, although the research had already found Sonos's own mount and its layout. When the maker sells an accessory for the job, put "copy its layout" on the first page as a pictured option.
- A background subagent doing the concept models and all the pictures was lost when the session ended, and it had written nothing to disk. An agent that saves only at the end loses everything: brief it to write its script early and save each picture as it is made, and keep the geometry in the lead's hands.
- A new section heading reused `id="fit"`, which the live drawing's readout already owned, so the script overwrote the heading. `pipeline/check_page.py` now reports duplicate ids.
- I gave the 30 mm variant the same 0.5 MPa bound on the flange corner as the 50 mm one; its shorter gussets give 0.57. A bound belongs to a variant, not to the family.

## What worked, round 1 (two arms, superseded)

- Three research subagents in parallel before any geometry: the speaker's interface, the material, and the vault's own recipes. The interface research changed the design before any CAD: the sockets are in the bottom, not the back; their rims sit above the rubber feet, so the speaker needs a raised pad, not a flat shelf; and bought mounts leave only 21 to 25 mm behind the speaker, which is the cause of the kinked HDMI cables owners report.
- The HDMI requirement as one formula in the source with an assert: gap = (plug length - recess depth) + bend radius + half the cable. One constant (`GAP`) moves the whole part, and the options page's table is the same formula.
- One profile extruded and printed on its side, so every layer holds the whole L. Sustained stress 0.8 MPa against an allowable of 2 to 3 MPa ([[sustained-load-materials-x2d]]). The stress function lives in the CAD file and is asserted, so thinning the arm later fails loudly.
- Unknown dimensions absorbed by geometry instead of guessed: two separate arms plus a 2.5 mm slot each way for the socket spacing (sources span 150 to 153), a 5.5 mm clearance hole that takes M5 or 10-32, a 6 mm pad for the unknown step between feet and socket rims.
- The drill guide doubles as a gauge: one long row of its holes is the socket spacing, so a short print checks the one number no source agrees on before the long print.
- Flat-seat wall screws with a 6 mm clearance hole, not the vault's usual countersink. Two supports 152 mm apart turn 1 mm of height error between the arms into 4 mm across the 651 mm speaker, and a countersunk head centres the part on the screw and leaves nothing to adjust. Any mount made of two separate brackets needs adjustment at the wall.
- `trimesh.contains` probes at every hole (plastic here, open there) on the exported mesh, in place of the matplotlib render, which hides small holes. OpenSCAD `--render` with a `difference()` gives true sections.
- The options page as a design tool, once I built it: pictured choice cards, a live to-scale side section with sliders for the gap, the plug length and the cable thickness, and a box that writes the picks as one sentence. The live drawing turns "how much room does my cable need" from a paragraph into something Brian can move.
- Checking the plug against the arm with solids (`distance_to`) instead of constants: the constant check said 0.5 mm along the wall; the real clearance is 14.5 mm, because the plug is also far above the arm.

## What failed, round 1

- A 1 mm side-face chamfer after 2D fillets fails ("try a smaller length") on any convex profile corner with a radius at or under about 1.5 mm. Keep convex radii at 2 mm or more when a chamfer follows.
- `extrude()` of a clockwise polygon goes toward -Z. Name the direction.
- The printer was unreachable (MQTT timeout), so the installed nozzle and the filament on hand were not confirmed.
- I changed the wall-screw seats after the STL was exported and two subagents were already building from it, and had to message both. Settle fastener seats before fanning out.
- The big one: I built the whole CAD model and started the 3MF export before Brian had seen a single option. He stopped it: "stop before exporting anything, you should ALWAYS provide an HTML file with options as we design this", then "commit to memory that an html design should always be used to iterate on the model before building the model". The options page was in my plan, but after the build. It goes first: [[feedback-html-design-before-model]].

## Measured fits

| Feature | Modelled | Result |
|---|---|---|
| Socket spacing | 152 mm, slots 2.5 each way | not measured |
| Step from feet to socket rim | 2.5 assumed, bosses made to the measured number | not measured |
| HDMI plug in the 50 mm gap | 45 mm plug, 1.5 mm spare at the bend | not measured |
| M5 x 20 flat head in the socket | 7.5 mm of thread | not printed |
| Level | wall slots take out about 4 mm across the speaker | not printed |
| Front edge of the plate | down 0.17 mm new, about 0.5 mm with creep | not printed |
| Plate thickness and boss height | 10.0 and 2.5 (whole 0.25 mm layers in the slice) | not printed |

## Settings used

Sliced 2026-12-11, not printed. One part lying flat on its underside, wall flanges at the back of the bed.

- Machine `Bambu Lab X2D 0.6 nozzle`, process `0.30mm Standard @BBL X2D 0.6 nozzle`, filament `Bambu PETG Basic @BBL X2D` black (standard flow, as the printer reported).
- Overrides: layer height 0.25 (first layer too), 4 walls, 100% infill zig-zag, seam back, no supports, no brim, 2-loop skirt at 3 mm, Textured PEI, no ironing, `top_one_wall_type` not apply.
- Result: 6 h 23 min, 378.1 g, 240 layers. Bridges only over the four wall slots (12.6 mm at most).

## Open

- Brian's four measurements (socket spacing, socket to rear face, foot step, HDMI plug length) and the thread test, before the print. His look at `beam-mount.3mf` in Bambu Studio. Black PETG Basic loaded.
- After hanging: fill the table above, and look again after a month for sag and a loose M5.
