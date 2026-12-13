# Handoff: Sonos Beam wall mount (updated 2026-12-13, first print stopped, rebuilt with a lighter plate core, not printed)

## Where it stands

FIRST PRINT STOPPED 2026-12-13 (Brian sent a photo, `images/first-print-2026-12-13.jpg`): he printed `beam-mount.3mf` in white PETG Basic and cancelled it by hand inside the plate's first 10 mm (printer: FAILED, fail_reason 0300 400C = cancelled, no HMS error, AMS 19% RH). One end of the plate (the outer 27 mm and the whole wall-side tab) is ploughed up: the same solid layer that is clean elsewhere, ridged where the nozzle dragged through plastic standing too high. Cause I hold: my 100% solid plate (240 x 146 mm, 40 layers) leaves surplus plastic nowhere to go. Unknown: why that end first (the end lifting off the plate, or the bed high there). The round 2 page now carries the failure and Choice 4, how the plate is filled: A (recommended) 1.5 mm solid skins, 4 walls, 40% core, solid modifiers round both speaker bolts, under the flanges and gussets and in the flanges, about 5 h 04 / 285 g; B 90% everywhere, 6 h 18 / 360 g; both with a 5 mm brim. Numbers from `pipeline/trial_recipes.py` (`build/recipe-trials.json`). REBUILT 2026-12-13 (Brian: "Fix this", taken as recipe A, the recommended card): `beam-mount.3mf` now has ONE modifier part, "MOD plate core: lighter fill" (sparse_infill_density 40%, z 1.5 to 8.5, 3 mm inside the plate outline and 3 mm clear of the flange, gusset and boss footprints, 0 of 28,616 samples outside the body), the object still at 100%, plus a 5 mm outer brim (the print reaches 2.4 mm from the bed's left and right edges). Real slice: 5 h 08 min, 281.3 g, no warnings; core windows read 0.38 plastic per volume, both skins 0.95, every screw-hole window solid, max 1.035 (gussets; the check now fails over 1.05). sha256 starts d739e8e14e1d3d82. NOT printed; not opened in Studio. Plate stress about 1.2 MPa with the core counted as nothing (limit 2). Page republished (artifact 61bf13a7-c938-487c-80bc-7f5b8839705a). Decisions locked: recipe A, 5 mm brim. Not committed.

BUILT, NOT PRINTED. Brian picked the recommended set on the round 2 page ("Yes, recommended"): one piece on Sonos's layout, printed flat, 50 mm behind the speaker, PETG Basic black. The print model, the released STL and ONE one-plate `beam-mount.3mf` exist and the 3MF is verified by a real slice.

- Slice: 6 h 23 min (22,957 s), 378.1 g, 240 layers at 0.25 mm, 0.6 nozzle, printed solid, no supports, no brim, 2-loop skirt.
- Proven from the G-code: plastic per volume 0.911 to 1.035 in 31 windows (beside all six screw holes, across both flange roots, in the gussets, in the plate); 0.951 solid by weight; plate top printed at 10.0, boss tops at 12.5, flange tops at 60.0; bridges only over the four wall slots (12.6 mm at most); every plate-layer seam on the wall edge or inside a bolt slot; every toolpath on the bed.
- The page is republished with the pick, pictures of the print model and the real numbers: https://claude.ai/artifact/D54xRw7kzdR1GmFJKzKqSH (slug `61bf13a7-c938-487c-80bc-7f5b8839705a`, live version `1797059000-a204`, private; get the live version again with get_artifact before any republish). The published copy matches `options.html` byte for byte.

Brian's words this round: "Yes, recommended" (the pick), and, after I reported the printer unreachable, "printer should be available.  Bambu labs can connect" (it was; its address had moved).

## Not done, and why it matters

1. Brian has NOT measured the speaker. The part is built on researched numbers: socket spacing 152 (slots take 147 to 157), socket 50 from the rear face, feet-to-rim step 2.5 (the bosses are exactly this tall), HDMI plug 45. Thread not tested (M5 expected, 10-32 possible). `MEASURED = False` in `beam_plate.py`. He was told to check before a 6 h 23 min, 378 g print.
2. The 3MF has not been opened in Bambu Studio's GUI (ground truth for an authored 3MF). Never tell Brian to reselect the printer preset there.
3. Printer, read 2026-12-11: main nozzle 0.6 mm hardened steel, reported as STANDARD flow (the notes say the high-flow 0.6 normally lives there; the flow type is a setting on the printer). The file is sliced for standard flow. The AMS held only black PLA Basic at 17%: black PETG Basic has to be loaded.
4. I sent nothing to the printer; Brian printed the file himself on 2026-12-13 and stopped it. (Git: the build was committed and pushed to origin/main on 2026-12-12, when Brian said "Commit and push this to the vault repo".)
5. The OCP viewer push (`SHOW=reset`) was not done; the page's pictures are this geometry.

## Decisions already locked

- Brian 2026-12-11: black; bolt to the mounting holes on the bottom of the speaker; enough room behind the speaker for an HDMI cable.
- Brian 2026-12-11: the HTML options page comes first; nothing is built or exported until he has picked on it ([[feedback-html-design-before-model]]). A design change still goes on the page first.
- Brian 2026-12-11: a single piece, recreating Sonos's own mount, adjusted for strength in plastic. The two-arm draft and its drill guide are dropped.
- Brian 2026-12-11, "Yes, recommended": printed flat, 50 mm gap, PETG Basic black.
- Mine, in the build, still his to change: printed solid (4 walls, 100% zig-zag); 0.25 mm layers so the plate top, boss tops and flange tops are whole layers; seam at the back; no supports, no brim; standard-flow 0.6 presets; 240 mm long, plate 10 mm, flanges 8 mm with two gussets each; four #8 pan-head wall screws with washers; M5 x 20 flat-head speaker screws; no Sonos logo on the part. A lighter print (solid only where loaded) was estimated at 320 to 340 g and not built.

## Key numbers

240.0 x 146.0 x 60.0 mm, 318.0 cm3. Plate 0.79 MPa in plane (limit 2). Flange corner 0.23 MPa across the layers with gussets, 1.79 without (limit 1.5). 16 N steady pull on each of four wall screws. Front edge down 0.17 mm new, about 0.5 mm with creep (estimate). M5 x 20 flat head: 7.5 mm of thread in the socket. On the bed: 8 mm free left and right, 55 front and back. Print frame from the use frame: x = -X, y = 146 - Y, z = Z + 12.5 (flanges at the back of the bed, bosses up).

## Files

- `beam-mount.3mf`: the one print file. `beam-mount-3mf-report.json`: placement, overrides, every slice proof.
- `beam_plate.py`: the print model (build123d). Builds concept A's `plate_flat()` and runs its `check_flat()` from `pipeline/plate_concepts.py`, then the print checks. Writes `beam-mount-plate.stl` and `beam-mount-plate-cad.json`.
- `pipeline/make_print_3mf.py`: presets, CLI export, authoring, slice and all G-code checks; copies the 3MF and report into the project only when everything passes. Run with `--scratch <dir>`; it re-runs itself inside the memory-capped scope. Its own `read_moves` cuts G2/G3 arcs into 0.5 mm chords (the shared Fishing-rod-holder `plastic_density` reads arcs as chords and reads falsely low beside slot ends).
- `pipeline/print_views.py`: `images/plate-print-views.png` and `images/plate-print-sections.png`.
- `pipeline/options_page2.py`: the page generator; reads `beam-mount-3mf-report.json` when it exists and adds the "Built from your pick" block. `pipeline/check_page.py`: headless Chrome check (`PAGE=` and `OUT=` env overrides).
- `pipeline/plate_concepts.py`, `pipeline/plate_scenes.py`: the concept models, `build/plate-concepts.json` and the `images/r2-*.png` renders.
- `beam_mount.py`, `beam-mount-arm*.stl`, `beam-mount-guide.stl`, `beam-mount-cad.json`, `options-round1.html`: the dropped round 1 draft. `beam_mount.py` is still the source of the speaker's numbers. NOT print files.
- `reference/`: Brian's two reference photos (git-ignored).
- Also changed this round, outside the project: `scripts/x2d-status.py` (new default address, SSDP rediscovery), `knowledge/x2d-printer-control.md`, `memory/reference-x2d-printer-lan.md`, `memory/feedback-solid-infill-at-screw-holes.md` (the arc gotcha).

## Next steps

1. When Brian sends measurements: a spacing from 147 to 157 needs no change. Otherwise change the number in `beam_mount.py` (`HOLE_SPACING`, `HOLE_FROM_REAR`, `FOOT_STANDOFF`, `PLUG_LEN`, `GAP`), the step rounded DOWN to a multiple of 0.25, set `MEASURED = True` in `beam_plate.py`, then rerun in order: `pipeline/plate_concepts.py`, `beam_plate.py`, `pipeline/print_views.py`, `pipeline/make_print_3mf.py --scratch <dir>`, `pipeline/plate_scenes.py` if the shape changed, `pipeline/options_page2.py`, `pipeline/check_page.py`, and republish to the SAME artifact (list_files first, base_version from get_artifact).
2. If the numbers match as built: set `MEASURED = True`, rerun `beam_plate.py`, the 3MF build and the page so the "still assumed" line goes away.
3. If the thread is 10-32: same part, 10-32 x 3/4 in flat-head screws; the 5.5 mm slots take both.
4. After the print: fits, level, any rattle; sag and a loose M5 after a month. Fill the table in `knowledge/learnings/sonos-beam-wall-mount.md`.
5. Later changes: commit and push only if Brian asks. Never commit the printer access code.
