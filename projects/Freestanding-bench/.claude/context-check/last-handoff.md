---
type: handoff
project: Freestanding-bench
updated: 2026-11-20
---

# Freestanding bench handoff

State: Version 3 of the post design (2026-11-01). Brian asked for the baseboard notch gone and the top 1/4 in from the walls all round; he picked 18 in runners to pay for the depth the posts lose standing off the baseboard. `freestanding_bench.py` passes all asserts: top 65-1/2 x 24-3/4 at 1/4 in from all three walls, rear posts 2 in off the back wall (no notch, 3/4 in clear of the 1-1/4 in baseboard estimate), overhangs 1-1/2 ends / 3/4 front / 1-3/4 back, boxes 27-11/16 x 6-1/2 x 18 on Blum 563H4570B, inside depth 516.1 mm (Blum 481), post-side bracket gap 44.6 mm (6 to 48). Cut list, STEP, 15 drawing sheets (232 probes), hero, assembly images, page and PDF rebuilt; shop page https://claude.ai/artifact/K37nFPcZU75QxRSvEAmfLL republished. The room picture `images/bench-in-nook-dogs.png` is still Version 1 (notched posts, 64 in top); not rerun. Options page https://claude.ai/artifact/QLCHadrNJZDeDjqka9yond untouched (Version 2, posts decided). Waiting on site measurements and the client.

## Decisions already locked

- Everything above the floor gap from the built-in: 14 in top / 17 in seat, white frame-and-panel fronts (1-1/2 maple frames, 1/2 paint-grade panels inset 1/4, T&G), 8 in brass pulls, solid maple top 3 in back from the pilasters with a 3/4 front overhang and a 1/8 roundover, one cushion, 1/2 Baltic birch boxes, Osmo Natural on bare maple.
- Brian 2026-10-26: the legs are the drawer bench's construction (proud chamfered corner posts, panels housed in them, fronts between them), size A, 2-1/2 in square.
- Brian 2026-11-01: no notch in the rear posts; the top 1/4 in from the walls all round (65-1/2 wide); 18 in Blum 563H instead of 21 in (his pick over pulling the case 1-1/2 in forward or taking the baseboard out).
- Brian 2026-11-20: no hard maple, every solid part soft maple; posts laminated from four 3/4 layers of 1x6 (no 12/4), not hollow; poplar front frames and cleat, paint-grade ply panels; paint-grade birch ply for the case; 1/8 in kerf on all his blades; lumber list assumes 1x6 x 8 ft boards and full 4 x 8 sheets (shop page Version 6).
- Brian 2026-11-20: every case joint is glue and Kreg pocket screws (he has a Kreg): no post grooves, panel notches, rabbets or dado; back 3/4 birch ply; the front panels come off the Baltic birch sheet (shop page Version 7).
- The built-in design stays as is (`projects/Built-in-bench/`, shop page Version 18) in case the client goes back.

## My calls (change via constants if Brian objects)

- CLEAR 5 in; drawers 6-1/2 tall; seat kept at 17.
- The posts stayed where they were when the top grew: END_OVERHANG 1-1/2 (X0 unchanged at 1-3/4 from the side walls), OVERHANG 3/4 front.
- BB_CLEAR 3/4: rear posts at 2 in off the wall, set by the Blum rear bracket (1-3/4 left 51 mm, over the 48 mm reach), REAR_OVERHANG 1-3/4 as the consequence. RUNNER_LEN 471 is the drawer bench's measured 563H4570B body.
- WALL_GAP 1/4, SIDE_AIR 1/4, FRONT_SETBACK 1/4, SETBACK 1/2, GROOVE_D 3/8, NOTCH_H 1-1/2, GROOVE_CLR 3/4; 1/2 maple ply back kept.
- Ends banded and painted; no plinth, strips or wall screws.

## Decisions locked 2026-11-21 to 2026-11-29

- Drawer bottoms glued and screwed through the drawer back, 4 #6 x 1 each, 3/4 in up (Brian: "add the screws").
- Pull centered on each front (Brian: "handle goes in the middle"); drawer construction page https://claude.ai/artifact/GEM7sy49VzVuLez3qadP4h.
- Posts 2-1/4 in, three 3/4 layers of 1x6, board faces not planed; chamfer the three outside edges, inside corner square (Brian 2026-11-29).
- Runner spacer strips (Brian: "Add a spacer strip"): 1-1/32 x 2-1/2 x 17-3/4 maple on each end panel, flush with the posts' inner faces; post-side runners frameless; no Blum rear brackets. End pockets at 4 and 5-3/4 in.
- Shop page Version 9; lumber 5 maple boards, 1 poplar board, 1 sheet 3/4 birch ply, 1 sheet 1/2 Baltic birch.
- Drawer fronts glued to the box fronts and brad-nailed from inside, 8 x 18 ga 1 in per drawer into the top rail and stiles only; box front against the drawer front (UM_FRONT_GAP 0). Shop page Version 10.

## Next

1. Site measurements (opening at every height, baseboard and shoe projection on all three walls, receptacle), the Blum hook-bore scrap test.
2. If the client should see the new shape in the room: `photo_match.py` (overlay, `check`), `render_in_room.py guided`, then `styled` (concept only), then `dogs`; never the dogs and the props in one pass; `check` after each; web jpg at 1300 px; report every Gemini cost (about $0.50 for the chain).
3. Any change: edit constants, then `EXPORT=1 freestanding_bench.py`, `part_drawings.py`, `hero_shot.py` (CUSHION=0), `assembly_shots.py` (viewer via `scripts/cad-viewer.sh`; an identical byte count on a changed scene means a stale tab), `make_cutlist_page.py`, `make_pdf.py`, publish `cutlist.html` with root `projects/Freestanding-bench` to the same URL with the files map.

## 2026-11-29: round dimensions (Brian: "no 32nd-ths and try to stay away from 16ths ... Keep the top the same size but change the rest of the design where needed")

Shop page Version 11, drawer page Version 6. Every cut is on the 1/8 in; the model and part_drawings.py assert it.

- Front frames are 3/4 poplar as bought (were planed to the ply thickness); groove and tenon centered, 1/4 wall each side; panel face 1/4 below the frame, panel back a hair shy of the frame back.
- Fronts 28-3/4 x 8-1/8: reveals 1/8 at the posts and under the top, 1/4 between the two fronts (was 1/8). Rails and panel 26-1/2.
- Ends and back: INSIDE face 1-1/4 from the post outer or rear face (combination square). Outer-face setback falls out at about 1/2 (17/32), never measured. Spacer strip 1 in thick.
- Case bottom 60 x 20, corner notches 1 across x 1-1/4 front and 1 rear. Partition 7-1/2 x 20, stops 1/32 under the top by design.
- Drawer box: front and back 27-1/2 (27 inside, 0.2 mm off the Blum rule), bottom 17-1/4 x 27-3/8 (1/8 side play).
- Pocket, screw and figure-8 positions moved to round numbers. Hook bores are marked from the runner hook, not dimensioned.
- Sheet thickness prints as the stock (3/4 ply, 1/2 ply), not 23/32 or 15/32.

## 2026-12-03: 2-1/8 in posts around parts already cut (Brian: "I already cut the sides, back, and bottom. Table legs need to be 2 1/8")

Shop page Version 12. The ends (8-1/4 x 17-3/4), back (8-1/4 x 58) and bottom (60 x 20, notches 1 x 1-1/4 front, 1 rear) are CUT: never change them. No other cut size changed either.

- Posts 2-1/8 square: three 3/4 layers glued (2-1/4), planed square on all four faces.
- Each post keeps its two inner faces where they were and loses 1/8 on its outer faces. Post outer faces 62-1/4 apart.
- Top overhang: 1-5/8 at each end (was 1-1/2), 3/4 front, 2 at the back (was 1-3/4). Rear posts 2-1/4 off the wall.
- Drawer fronts sit 1/8 behind the post faces (was 1/4): the cut bottom sets the fronts back faces.
- Panel inside faces 1-1/8 from the post outer faces (combination square), was 1-1/4. Strip still 1 in.

## 2026-12-04: no chamfers on the legs (Brian: "remove the chamfers on the legs")

Shop page Version 13. Posts are plain 2-1/8 square, edges only broken with sandpaper. Nothing else changed.

## 2026-12-04: plywood cutting layout (Brian: "provide a layout on a sheet of plywood. I prefer to rough cut with a tracksaw if needed and then use the tablesaw for final cut")

Shop page Version 14 has a "Plywood cutting layout" section from `sheet_layout.py` (checks every 1/2 in part is placed once with kerfs). 1/2 Baltic birch 4 x 8: tracksaw crosscuts at 57 from the left (panel A: four 6-1/2 rips and one 5-7/8 rip, then crosscut to stops) and 28 from the right (panel B: fence 27-3/8, then two 17-1/4 rips for the bottoms). 3/4 sheet not drawn: only the partition is left.
