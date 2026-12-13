---
type: project
project: Sonos-Beam-wall-mount
date: 2026-12-11
status: BUILT 2026-12-11, FIRST PRINT STOPPED 2026-12-13 (rough end), REBUILT the same day with a lighter plate core and a brim (5 h 08 min, 281 g), new file NOT PRINTED. Brian picked the recommended set ("Yes, recommended"), ONE piece on Sonos's layout printed flat, 50 mm behind the speaker, PETG Basic black. Print model beam_plate.py, released STL, one-plate beam-mount.3mf slice-verified at 6 h 23 min and 378 g (0.25 mm layers, solid, no supports). The four speaker numbers are still the researched ones (Brian has not measured), the file has not been opened in Studio, and the AMS held no PETG
tags: [x2d, petg, asa, wall-mount, sonos, speaker, bracket]
---
# Sonos Beam wall mount

Brian (2026-12-11): "I have a sonos beam that I would like to create a 3d printed wall bracket for. Create a wall mount bracket for it. The bracket should be: black; research if PLA, PETG or another material like ABS is better; the bottom of the sonos speaker has mouting holes to attach the bracket to the speaker, align these for use". Then, while the research ran: "make sure to leave enough room behind the speaker for an HDMI cable".

Brian, later the same day, when the export step was running before he had seen any options: "stop before exporting anything, you should ALWAYS provide an HTML file with options as we design this." And: "commit to memory that an html design should always be used to iterate on the model before building the model". The 3MF build was stopped before it wrote a file. Rule saved: [[feedback-html-design-before-model]].

Brian, on seeing round 1 (2026-12-11): "device should be a single piece" (with a photo of a compact printed one-piece bracket). Then, with a photo of Sonos's own Beam wall mount: "Use this design and recreate it.  This is the one sold by Sonos.  Note that this is metal, so adjust accordingly for stregth". Then: "will it fit if you print verticalliy?" Answer given: no. Sonos's plate is 638 mm long; the printer is 260 mm tall and 446 mm corner to corner through its whole volume, so no orientation holds it. One piece can be about 240 mm flat or 250 mm standing on end. Both photos are in `reference/` (kept out of git: product photos, not ours to redistribute).

Brian, on the round 2 page (2026-12-11), to my "Go with the recommended set (printed flat, 50 mm gap, PETG Basic black), or do you want different picks?": "Yes, recommended". That is the pick, and the print file is built from it. He gave no measurements. Later, after I reported the printer unreachable: "printer should be available.  Bambu labs can connect". It was; its address had moved (see Print).

Options page: `options.html` in this folder, published privately at https://claude.ai/artifact/D54xRw7kzdR1GmFJKzKqSH (same link for every round; round 2 went live 2026-12-11 as version `1797049499-6eff`, and the built status the same day as `1797059000-a204`). Round 1 as published is kept as `options-round1.html`. Since the build the page opens with the pick, pictures of the print model, and the real print time and weight, which `pipeline/options_page2.py` reads from `beam-mount-3mf-report.json`. The published copy matches the local file byte for byte.

## Research: the Beam's mounting interface

Three subagents ran on 2026-12-11 (Beam geometry, material, vault recipes). Sonos publishes the envelope, the weight and the socket depth; everything else below was measured from Sonos's own renders and the vector drawing in its wall-mount guide, or comes from third-party mount makers and forum posts. Confidence in brackets.

| What | Value used | Notes |
|---|---|---|
| Size, Gen 1 and Gen 2 | 651 x 100 x 68 mm, stadium footprint with 50 mm end radius | Sonos (high) |
| Weight | 2.88 kg | Sonos gives 2.8 and 2.88 (high) |
| Sockets | 2, in the BOTTOM face, centred on the width and on the depth (50 mm from the rear) | (high for face and count, medium for position) |
| Socket spacing | 152 mm | Sonos publishes none; 150.2 from the guide's vector drawing, 151.0 to 152.6 from two renders, one owner says 6 in (medium-low: MEASURE) |
| Thread | M5 x 0.8 in practice | Sonos's spec line says "10-32 threaded mounting socket"; Sanus, Flexson, VIVO, Soundbass and HIDEit all ship M5; a Sonos rep and a retired Sonos employee say M5 (medium: TEST BY HAND) |
| Socket depth | 12.7 mm (1/2 in) per Sonos | screws of 8, 10 and 12 mm through 2 to 3 mm plates are proven; design for 6 to 9 mm of engagement |
| Feet | four rubber strips 6.8 mm wide, running from 73.5 to 257.5 mm either side of centre, centred 11 mm in from the front and rear edges | the socket rims sit ABOVE the feet plane by an unknown step (official plate has raised bosses, VIVO uses spacers): assumed 2.5 mm (MEASURE) |
| Rear recess | centred, 144 mm wide, about 23.5 mm deep, about 41 mm tall, open to the rear and the bottom | (medium-low) |
| Ports | on the recess's front wall, facing straight back, about 20 mm above the feet plane; from behind, left to right: power, join button, Ethernet, HDMI; HDMI and power about 49 mm either side of centre | order high, positions medium-low |
| Gen 1 against Gen 2 | same pattern | one Sonos mount for both (medium-high) |
| Sonos's own mount | flat plate under the speaker with two upturned wall flanges, 638 x 121 x 31 mm, a notch between the flanges for cables | holds the speaker about 21 to 25 mm off the wall |

HDMI room, the reason for the 50 mm gap: gap needed = (plug length - recess depth) + bend radius + half the cable + 1 spare, rounded up. A 45 mm moulded plug on a 6 mm cable bent at 4 diameters needs 50 mm; a 35 mm plug 40; a 25 mm slim plug on a 4 mm cable 21. For a 6 mm cable that is plug length + 5 mm. Commercial mounts leave 21 to 25 mm (HumanCentric 42), and owners report kinked HDMI cables and right-angle adapters (Sonos community thread 6925635; a MakerWorld design had the same complaint).

Other keep-outs: 25 mm clear above for the touch controls and microphones; grille wraps the front and both ends; a passive radiator on the back baffle, so no tight plate against the rear grille; a dark window at the front centre of the bottom, 5 to 14 mm from the front edge, purpose unconfirmed (IR?): nothing of the mount is near it.

Printed Beam mounts already published: one shelf-style PLA mount failed at the shelf-to-wall corner in under 24 hours (Thingiverse 4317540 comments); a Printables designer warns his must be printed on its side or it may not hold (63346). Both point at print orientation.

Key sources: Sonos Beam page and user guide; Sonos Beam Wall Mount quickstart (sonos.com/pdfs/legal-warranty/sonos-beam-wallmount.pdf); Sanus WSSBM1, VIVO MOUNT-SONOS2B and Soundbass manuals; Sonos community threads 6825707, 6834374, 6852011, 6863977, 6858176, 6925635.

## Research: material

| Material | Verdict | Why |
|---|---|---|
| ASA | best on the evidence | lowest creep in the one side-by-side test (My Tech Fun 2021, Prusament), at room temperature and after 2 h at 46 C; HDT 100 / 92 C; satin black. Needs the chamber on heat, gives off styrene, weakest layer bond of the group (Z impact 4.9 kJ/m2) and cracks soon after yielding |
| PETG Basic | fine on an ordinary interior wall | highest tensile of the commodity grades (51 / 35 MPa), Z impact 10.5, stretches and sags before it breaks; about twice ASA's creep in that test, creep speeds up above about 45 C, glossy black; HDT 71 / 68 C |
| ABS | no advantage over ASA | same printing demands, HDT 87 / 84 C, not UV stable |
| PLA Basic, Matte, CF | avoid | a loaded clip collapsed after 2 h at 46 C; printed PLA turns brittle within 200 days at room temperature; reported failures are sudden. PLA Matte has half the cross-layer toughness of Basic ([[pla-matte-x2d]]) |
| PETG HF, PETG Matte | avoid | PETG HF has the lowest layer strength of the PETG grades (Z tensile 23 MPa) |

- Design allowable (Ticona's design guide for plastics): 5 to 10% of data-sheet strength where failure is critical. Here that is about 2 to 3 MPa along the strands and 1.5 MPa across layers. The arms sit at 0.8 MPa, along the strands.
- Sonos rates the Beam itself for 0 to 40 C, so any place the speaker may live is inside PETG's range at this stress. ASA is the pick for a spot that gets warm (over a TV's top vents, a sun patch) or for the satin finish.
- Confidence: high that PLA is wrong, medium that ASA beats PETG (the ASA creep numbers are Prusament's; My Tech Fun's Bambu ASA numbers exist only as spreadsheets that were not downloaded).
- On hand: the printer, read 2026-12-11, held only black PLA Basic (AMS slot 2, 17% left). No PETG or ASA was loaded; what is on the shelf is not confirmed.

## Round 1 draft: two arms and a drill guide (SUPERSEDED 2026-12-11)

Superseded by Brian's single-piece direction the same day. Kept for the record and because round 2 reuses its speaker numbers (`beam_mount.py`) and its HDMI gap reasoning. Do not build it.

Backend: build123d, `beam_mount.py` (constants at the top, asserts, mesh probes at every hole, SHOW-gated viewer push). Chosen because the part is one extruded profile with holes.

- **Two identical arms and a drill guide.** Each arm is one L profile extruded 32 mm and printed lying on its side, so every layer holds the whole L and the load runs along the layers ([[printer-x2d]]). Wall plate UP behind the speaker (hidden in the gap), arm forward under the speaker, a raised pad under the socket.
- **Gap 50 mm** from the wall to the speaker's rear face; speaker front 150 mm from the wall; socket axis 100 mm; arm tip 126 mm (24 mm behind the speaker's front).
- **Arm**: 126 x 83.8 x 32 mm, 85.5 cm3. Plate 14 mm thick, top 60 mm above the socket plane (5.5 below the speaker's top). Arm underside tapers from 24 mm below the socket plane at the wall to 14 at the tip. R12 fillet inside the L, bullnose tip, 1 mm chamfer on both side faces.
- **Pad**: 32 x 40 mm, 6 mm above the arm top, so the arm passes 3.5 mm under the rear foot strip (if the step is 2.5).
- **Speaker bolt**: M5 x 16 (or 10-32 x 5/8) with a flat washer 12 to 15 mm across, up through a slot 5.5 x 10.5 (2.5 mm each way along the wall), 7 mm of plastic between washer and speaker, 8 mm in the socket; head sunk 9 mm in a 16 x 21 pocket in the underside.
- **Wall screws**: two #8 per arm, 34 mm apart, on FLAT seats in 13 mm counterbores, 6 mm clearance holes: each arm can be nudged 0.9 mm up or down and levelled across the pads before tightening. Not the vault's usual countersink: a countersunk head centres the arm on the screw, and two supports 152 mm apart turn 1 mm of height error into 4 mm across the speaker. 6.5 mm under the head, so the 1-1/4 in screws that come with anchors reach.
- **Drill guide**: 180 x 68 x 1.5 mm frame, symmetric both ways. Its long edges are the speaker's top and bottom lines, its notches the centre line, its four 3.2 mm holes the wall screws. Laid on the speaker's underside, one long row of holes checks the socket spacing.
- **Checks in the source** (all pass): one valid solid; pad touches the speaker and nothing else does; 3.5 mm to the foot strip; HDMI plug clears the arm along the wall and its cable has 1.5 mm to spare in the bend; thread engagement 8 mm; counterbore walls 5.5 mm; stress, solid section, half the speaker per arm: arm 0.77 MPa, plate at the lower screw 0.83 MPa; top wall screw 15 N, lower 8 N.
- **Driver access**: the lower wall screw sits 20 mm above the arm top and 126 mm behind the arm tip. A hand screwdriver or a 6 in bit goes straight in; a short drill-driver has to tilt about 6 degrees to clear the pad.

## Options page, round 1 (2026-12-11)

- Built by `pipeline/options_page.py` from `beam_mount.py`'s constants, the renders in `images/` (`pipeline/scenes.py`, OpenSCAD on the draft STLs plus to-scale matplotlib drawings) and the two concept models in `build/` (`pipeline/concepts.py`). One self-contained file, checked in headless Chrome (no console errors, no outside requests, phone width, scripts off).
- Three choices as pictured cards, the recommended one preselected: gap 50 mm against slim 30 mm (side views at one scale); two arms against one piece; PETG Basic against ASA.
- "Try your own cable": a live to-scale side section with sliders for the gap (22 to 60), the HDMI plug length (25 to 60) and the cable thickness (4 to 8, bend radius 4 x). It shows "Fits, N mm to spare" or "Does not fit: N mm short" and the gap that plug and cable need.
- "My picks": inputs for the four measurements and the thread, and a box that writes the picks as one sentence to paste back.
- The one-piece concept as drawn is weaker: about 1 MPa across the layers in the wall plates (limit about 1.5) and about 2 MPa in its flat 10 mm arms, against 0.8 MPa along the layers for the two arms. It is 184 mm wide. Concept model only.

## Round 2 design: one piece on Sonos's layout (2026-12-11; concept A picked by Brian the same day)

Sonos's mount is a flat steel plate under the speaker with two upturned wall flanges, an open cable notch between them and two raised bosses under the speaker's sockets, 638 x 121 x 31 mm. Round 2 keeps that layout, shortens it to fit the printer and sizes the plastic up. Concept models, written by `pipeline/plate_concepts.py` into `build/` with every check as an assert; numbers in `build/plate-concepts.json`. Concept A's geometry and checks are also the print model's (see Print). Frame: X along the wall, Y out from the wall, Z up, Z = 0 the speaker's socket rims; the plate's top face is the speaker's feet plane.

**Why shorter.** The speaker hangs from two sockets 152 mm apart in its middle, so a 240 mm piece carries it. What is cut is the long ends of Sonos's plate and most of the length of its flanges; the short flanges are thicker and braced instead.

**Concept A, printed flat (recommended; PICKED and built).** `build/plate-flat-model.stl`, 240 x 146 x 60 mm, 318 cm3 (about 400 g PETG Basic or 330 g ASA by volume; the real PETG slice is 378 g).
- Plate 10 mm thick (about as stiff as 2 mm of steel when new: plastic is about 100 times less stiff, and stiffness goes with thickness cubed). Front edge 4 mm behind the speaker's front face. Front corners R30, 3 mm chamfer under the front and ends, 1 mm on top.
- Two wall flanges, each 58 mm long (62 to 120 mm either side of centre), 8 mm thick, 50 mm above the plate, top corners R8.
- Two gussets per flange, 5 mm thick, at 88 to 93 and 115 to 120 mm from centre, 46 mm up the flange, ending 4 mm short of the speaker's rear face. They exist because the flat print loads the flange corner ACROSS the layers: 1.79 MPa without them (limit 1.5), 0.23 MPa with them.
- Cable notch through the plate, open to the wall: 124 mm wide at the wall, narrowing at 45 degrees to 89 mm under the front wall of the speaker's connector recess.
- Two bosses at 76 mm either side of centre, 50 mm in front of the speaker's rear face: cones 24 to 18 mm across, as tall as the step from the feet to the socket rims (2.5 assumed, MEASURE). Bolt slots 5.5 x 10.5 (2.5 mm each way along the wall, so 147 to 157 mm spacing fits), countersunk underneath for M5 x 20 flat-head screws (10-32 x 3/4 in if that is the thread), 7.5 mm of thread in the socket.
- Four wall-screw slots, two per flange, 74 and 104 mm from centre, 34 mm above the plate top, 11 long by 5.5 tall: #8 pan-head screws with washers up to 7/16 in. The slots let the piece turn enough to take out about 4 mm of slope across the speaker before tightening.
- Figures (solid section, 2.88 kg at mid-depth): plate 0.79 MPa in plane (limit 2), flange corner 0.23 MPa across the layers (limit 1.5), 16 N steady pull on each wall screw, front edge down 0.17 mm new and about 0.5 mm with creep (creep taken as 3 times, an estimate).
- Checked in the source: one watertight solid; 8 mm of bed free each side for the skirt; HDMI and power plugs 15 mm from the nearest plastic and 28.5 mm sideways from a gusset; the notch open where the cables drop; all four feet strips over the plate; the bosses just touch the speaker; washers 1.5 mm or more from every gusset and edge.

**Concept A at 30 mm.** `build/plate-flat-gap30-model.stl`, 240 x 126 x 60 mm, 286 cm3. Shorter gussets, so the flange corner sits at 0.57 MPa across the layers (still under half the limit). Needs a slim plug: an ordinary 45 mm plug on a 6 mm cable is 18.5 mm short; a 28 mm plug on a 4 mm cable has 7.5 mm to spare.

**Concept B, printed standing on one end.** `build/plate-standing-model.stl`, 250 x 146 x 58 mm, 357 cm3 (about 450 g PETG Basic). Brian's vertical idea applied to the shortened piece. Every layer holds the whole L, so the load runs along the layers (plate 0.39 MPa, ear 0.60 MPa, limit 2). Printing without support forces the shape: each flange becomes an ear rising at 45 degrees, the notch a V, the rounded front corners straight 24 mm cuts, the underside a wedge (14 mm at the wall to 5 at the front), and there is room for only one wall screw per side (two in all, 35 N each). 250 mm tall on a 146 x 58 footprint, 10 mm under the printer's height limit: the riskier print. Worst overhang on the model 45.4 degrees.

**Option C, full Sonos length in three sections.** The 240 mm centre piece plus a 199 mm wing each side, joined. Not one piece; drawn on the page only as a to-scale outline. If Brian picks it, the joints are the next round.

Recommendation on the page: A, 50 mm gap, PETG Basic black. A wide flat plate is the shape ASA likes to warp on, which tips the material choice further to PETG than in round 1.

## Options page, round 2 (2026-12-11)

- Built by `pipeline/options_page2.py`: the speaker's numbers from `beam_mount.py`, the design's dimensions imported from `pipeline/plate_concepts.py`, its checked figures from `build/plate-concepts.json`, eleven renders `images/r2-*.png` from `pipeline/plate_scenes.py` (OpenSCAD on the concept STLs, round 1's helpers), round 1's style sheet and `measure.png`. One self-contained file, 2.0 MB. Checked with `pipeline/check_page.py` in headless Chrome: no console errors, no outside requests, no duplicate ids, phone width, dark, scripts off. The published copy matches the local file byte for byte.
- Opens with the answer to "will it fit if you print vertically": six lengths as bars at one scale (speaker 651, Sonos's plate 638, the printer corner to corner 446, its height 260, its bed 256, one printed piece 240) and a to-scale plan of the piece under the speaker with Sonos's outline dashed.
- "The design": the piece on its own with callouts, what is kept from Sonos's mount and what changes for plastic, the gap behind the speaker with the speaker drawn as glass, the view from below.
- Three choices as pictured cards, the recommended one preselected: how it prints (flat; standing on end; full length in three sections); gap 50 mm against slim 30 mm (side views at one scale); PETG Basic against ASA.
- Kept from round 1: the "Try your own cable" live side section (now cut through the notch), the four checks on the speaker, and "My picks", which writes the picks as one sentence to paste back. New: hardware to buy and seven hanging steps.

## Print model and 3MF (built 2026-12-11, NOT printed)

Built from Brian's pick ("Yes, recommended") on the researched speaker numbers, because he has not measured: socket spacing 152, socket 50 from the rear face, step 2.5, plug 45. `MEASURED = False` in the source; `measured_by_brian: false` in both JSON reports and on the page.

**Model.** `beam_plate.py` (build123d). It builds concept A's `plate_flat()` from `pipeline/plate_concepts.py`, runs that concept's own checks on it (`check_flat()`, the function the page's figures come from), turns the checked mesh into the print frame and runs the print checks. So what Brian picked on the page is what is released; there is no second copy of the dimensions. Run: `.venv/bin/python projects/Sonos-Beam-wall-mount/beam_plate.py` (`SHOW=reset` pushes it to the OCP viewer; not done, the page's pictures are this geometry).

- Released: `beam-mount-plate.stl`, in the print frame (lying on its underside, wall flanges at the back of the bed, bosses up), 240.0 x 146.0 x 60.0 mm, 318.0 cm3, 7324 triangles, watertight. Facts in `beam-mount-plate-cad.json`.
- Print frame from the use frame: turned 180 degrees about Z and set on its underside (x = -X, y = 146 - Y, z = Z + 12.5).
- Print checks, asserted in the source: bed contact 24,069 mm2 (0.69 of the footprint); worst overhang 46.3 degrees from vertical on the mesh (the 45 degree chamfers and boss cones); the only ceilings are the tops of the four wall slots, 11 mm bridges; plate top, boss tops and flange tops on whole 0.25 mm layers; a 12 mm bit holder clears the gussets by 1.6 mm at each wall screw.
- Pictures: `images/plate-print-views.png` (four OpenSCAD views of the released STL) and `images/plate-print-sections.png` (six sections with the screws, washers and a bit holder drawn in), from `pipeline/print_views.py`.

**3MF.** `beam-mount.3mf`: ONE plate, one part, centred on the bed (8 mm free left and right, 55 front and back). Built and slice-verified by `pipeline/make_print_3mf.py`, which runs inside the memory-capped scope and copies the 3MF and `beam-mount-3mf-report.json` into this folder only after every check has passed. Run: `.venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/make_print_3mf.py --scratch <dir>`.

| Setting | Value | Why |
|---|---|---|
| Presets | machine `Bambu Lab X2D 0.6 nozzle`, process `0.30mm Standard @BBL X2D 0.6 nozzle`, filament `Bambu PETG Basic @BBL X2D`, black | standard flow, as the printer reported its nozzle |
| Layers | 0.25 mm, first layer too | plate top 10.0, boss tops 12.5 and flange tops 60.0 are whole layers; at the stock 0.30 the plate prints 9.9 thick and the bosses 2.7 tall |
| Walls and infill | 4 walls, 100% infill, zig-zag (Bambu's rectilinear) | the stress figures are for a solid section |
| Seam | back | runs up the wall edge, out of sight |
| Supports, brim | none | the only ceilings are 11 mm bridges; 69% of the footprint is on the bed |
| Skirt | 2 loops, 3 mm out | [[feedback-keep-skirt]] |
| Plate | Textured PEI | |
| PETG | no ironing, `top_one_wall_type` not apply | the vault's PETG exception |

Every override is also listed in `different_settings_to_system`, and every one is echoed in the sliced G-code (asserted).

**Slice** (Bambu CLI through `graft_slice`, 2026-12-11): **6 h 23 min (22,957 s), 378.1 g**, 240 layers, top at 60.0 mm, no slicer warnings. Proven from the G-code:

- Solid at every screw hole and in the corners: plastic per volume 0.911 to 1.035 in 31 windows (four beside each of the two bolt slots and the four wall slots, across both flange roots, in the inner gussets, in the plate between flange and bolt, mid-plate). Lowest: 0.911, beside a wall slot.
- Solid overall: 378.1 g against 397.5 g for 318.0 cm3 at 1.25 g/cm3 is 0.951, which is the preset's 0.95 flow ratio. One-off cross-check (not in the script): every one of the 240 layers carries 0.935 to 0.960 of its model volume. There are no separate screw-hole modifier pads because the whole part is at 100%; [[feedback-solid-infill-at-screw-holes]] is met by the G-code proof.
- Heights: plate top printed at 10.0, both boss tops at 12.5, flange tops at 60.0.
- Bridging only at z 47.0, over the four wall slots, longest line 12.6 mm. No support, no brim.
- Seams: all 66 outer-wall loops in the plate layers start on the wall edge (22) or inside a bolt slot (44).
- Skirt: 2 loops; skirt and every toolpath inside x 7.0 to 249.0, y 54.0 to 204.9 on the 256 mm bed.
- "Floating vertical shell" (179.6 mm of filament, 0.14% of the print) is the slicer's label for shell fill just under top surfaces (z 9.0, 10.25 to 11.5, 40.5 to 41.5, 58.25 to 59.25). Those layers are as full as the rest.
- Two runs of the same build gave 22,929 and 22,957 s with the same grams. Quote the time to the minute.

**Not done.** The file has not been opened in Bambu Studio's GUI, which is the ground truth for an authored 3MF. Nothing was sent to the printer.

**Printer, read 2026-12-11** with `scripts/x2d-status.py`: main nozzle 0.6 mm hardened steel, reported as STANDARD flow (HS01). The vault's notes say the 0.6 high-flow normally lives there, and the flow type is a setting on the printer, not sensed ([[x2d-printer-control]]), so either the nozzle or the setting has changed. The file is sliced for standard flow, which is safe on either nozzle. The AMS held only black PLA Basic (slot 2, 17%): black PETG Basic has to be loaded, 378 g needed. The first read timed out because the printer's address had moved (192.168.1.50 to .11); the script now finds it by SSDP ([[reference-x2d-printer-lan]]).

**If a measurement differs.** A socket spacing from 147 to 157 mm needs no change (the bolt slots take it). Otherwise change the number in `beam_mount.py` (`HOLE_SPACING`, `HOLE_FROM_REAR`, `FOOT_STANDOFF`, `PLUG_LEN`, `GAP`), with the step rounded DOWN to a multiple of 0.25, set `MEASURED = True` in `beam_plate.py`, and rerun in this order: `pipeline/plate_concepts.py`, `beam_plate.py`, `pipeline/print_views.py`, `pipeline/make_print_3mf.py`, `pipeline/plate_scenes.py` if the shape changed, `pipeline/options_page2.py`, `pipeline/check_page.py`, then republish the page. A design change (not a measurement) goes on the page first.

## Decisions already locked

- Brian 2026-12-11: black; bolt to the mounting holes on the bottom of the speaker; enough room behind the speaker for an HDMI cable.
- Brian 2026-12-11: the options page comes first; nothing is exported until he has picked on it.
- Brian 2026-12-11: ONE piece, modelled on Sonos's own wall mount, adjusted for strength because the original is metal. The two-arm draft and its drill guide are dropped.
- Brian 2026-12-11, "Yes, recommended": printed flat, 50 mm behind the speaker, PETG Basic black.
- Mine, in the build, and still Brian's to change: printed solid (4 walls, 100% zig-zag); 0.25 mm layers; seam at the back; no supports, no brim; standard-flow 0.6 presets; 240 mm long, plate 10 mm, flanges 8 mm with two gussets each; M5 x 20 flat-head speaker screws; four #8 pan-head wall screws with washers into drywall anchors or one stud; no Sonos logo on the part; the Beam's generation does not matter. A lighter print, solid only where it is loaded, was estimated at 320 to 340 g and not built.

## First print stopped (2026-12-13)

FIRST PRINT STOPPED 2026-12-13 (Brian sent a photo, `images/first-print-2026-12-13.jpg`): he printed `beam-mount.3mf` in white PETG Basic and cancelled it by hand inside the plate's first 10 mm (printer: FAILED, fail_reason 0300 400C = cancelled, no HMS error, AMS 19% RH). One end of the plate (the outer 27 mm and the whole wall-side tab) is ploughed up: the same solid layer that is clean elsewhere, ridged where the nozzle dragged through plastic standing too high. Cause I hold: my 100% solid plate (240 x 146 mm, 40 layers) leaves surplus plastic nowhere to go. Unknown: why that end first (the end lifting off the plate, or the bed high there). The round 2 page now carries the failure and Choice 4, how the plate is filled: A (recommended) 1.5 mm solid skins, 4 walls, 40% core, solid modifiers round both speaker bolts, under the flanges and gussets and in the flanges, about 5 h 04 / 285 g; B 90% everywhere, 6 h 18 / 360 g; both with a 5 mm brim. Numbers from `pipeline/trial_recipes.py` (`build/recipe-trials.json`). 

REBUILT 2026-12-13 (Brian: "Fix this", taken as recipe A, the recommended card): `beam-mount.3mf` now has ONE modifier part, "MOD plate core: lighter fill" (sparse_infill_density 40%, z 1.5 to 8.5, 3 mm inside the plate outline and 3 mm clear of the flange, gusset and boss footprints, 0 of 28,616 samples outside the body), the object still at 100%, plus a 5 mm outer brim (the print reaches 2.4 mm from the bed's left and right edges). Real slice: 5 h 08 min, 281.3 g, no warnings; core windows read 0.38 plastic per volume, both skins 0.95, every screw-hole window solid, max 1.035 (gussets; the check now fails over 1.05). sha256 starts d739e8e14e1d3d82. NOT printed; not opened in Studio. Plate stress about 1.2 MPa with the core counted as nothing (limit 2).

## Open

0. Brian prints the rebuilt file (wash the plate, bed levelling on) and reports; open questions from the first print: did that end lift, was the other end rough too.

1. Brian measures on the speaker BEFORE printing (6 h 23 min and 378 g ride on four researched numbers): socket spacing (152; anything from 147 to 157 fits), socket to rear face (50), step from the feet to the socket rim (2.5; the bosses are made to this number), HDMI plug length to the end of the stiff boot (45 allowed). And the thread test: an M5 screw by hand, five turns. Rebuild as described under Print if a number differs.
2. Brian opens `beam-mount.3mf` in Bambu Studio and looks over the plate (the GUI is the ground truth). Do not reselect the printer preset there: it resets the tuned process ([[reference-studio-printer-preset-resets-process]]).
3. Load black PETG Basic (378 g). Check on the printer's screen that its nozzle setting matches the nozzle that is in (it reported standard flow).
4. Hardware: 2 M5-0.8 x 20 flat-head machine screws (10-32 x 3/4 in if that is the thread), 4 #8 pan-head screws with #8 washers, anchors or a stud, a 2 in driver bit.
5. After the print: fits, level, any rattle, sag after a month; fill the retrospective's table.
6. Git: the build was committed and pushed to origin/main on 2026-12-12 (Brian: "Commit and push this to the vault repo"). Later changes: commit and push only when Brian asks.

## Files

- Print: `beam-mount.3mf` (the one print file), `beam-mount-3mf-report.json` (placement, overrides and every slice proof), `beam_plate.py` (the print model and its checks), `beam-mount-plate.stl` (released), `beam-mount-plate-cad.json`, `pipeline/make_print_3mf.py` (builds and verifies the 3MF), `pipeline/print_views.py` (the check pictures `images/plate-print-views.png` and `images/plate-print-sections.png`)
- Round 2 page: `options.html` (built by `pipeline/options_page2.py`, checked by `pipeline/check_page.py`), `pipeline/plate_concepts.py` (the three concept models, their checks and `build/plate-concepts.json`; concept A's functions are the print model's geometry and checks), `pipeline/plate_scenes.py` (the `images/r2-*.png` renders), `build/plate-flat-model.stl`, `build/plate-flat-gap30-model.stl`, `build/plate-standing-model.stl`
- Round 1, superseded: `options-round1.html` (built by `pipeline/options_page.py`), `pipeline/scenes.py`, `pipeline/concepts.py`, the other files in `images/` and `build/`, `beam_mount.py` (draft CAD; still the source of the speaker's numbers), `beam-mount-arm.stl`, `beam-mount-arm-model.stl`, `beam-mount-guide.stl`, `beam-mount-cad.json`. Working models for pictures, NOT print files
- `reference/`: Brian's two reference photos (git-ignored)
- Retrospective: [[sonos-beam-wall-mount]] in `knowledge/learnings/`
