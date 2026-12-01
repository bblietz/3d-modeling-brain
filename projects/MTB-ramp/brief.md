---
tags: [project, furniture, woodworking, bike]
type: brief
status: design-approved-not-built
date: 2026-11-30
---

# MTB kicker ramp

Portable kicker for kids aged about 10 (Brian, 2026-11-30: "portable, kicker.
Kids age 10 will use it"). The deck is a 2 ft x 4 ft sheet of 11/32 in plywood
Brian already has.

## Decisions

- **Shape: Option B** (Brian's pick, 2026-11-30, from [options.html](options.html)):
  8 ft radius, flush entry, lip 11-7/8 in at the deck top, 28.5 degree takeoff.
- Deck: the whole sheet, uncut, one layer, face grain along the bend.
- Sides: two from one 2 ft x 4 ft panel of 3/4 in ply, blank 35-1/2 x 11-5/8 in.
  They start 12 in back from the deck's front edge, where the curve is 3/4 in
  up; the deck's first 12 in is a tongue resting on the ground.
- Cross pieces: five 2x4 on edge, one 2x4 on the flat, one 3/4 in ply cleat,
  all square to the curve. Largest clear deck span 4-3/8 in.
- Anti-tip: two 27 in 2x4 runners flat outside the sides, 9-1/2 in past the
  back. A wheel on the lip pushes along a line that reaches the ground about
  4-3/4 in behind the sides; the runners reach 4-3/4 in past that.
- No metal threshold and no hand slots (the research suggested both): the
  tongue has nothing behind it to fasten metal to, and the open back gives a
  grip on the lip rib. Front edge gets a sanded bevel.

## Research basis (2026-11-30)

- Size class: Ninja Turbo Kicker (40 in long, 10 to 13 in tall, 22.5 in wide),
  MTB Hopper Intro (41 in, 11.4 to 14.6 in). Lee McCormack: about 30 degrees
  and a gentle curve for beginners.
- APA dry bend minimum along the face grain: 6 ft for 5/16, 8 ft for 3/8, so
  an 8 ft radius is close to the limit for 11/32. Screw the deck down from the
  lip toward the nose, one cross piece at a time.
- Single thin deck: BikeRadar's mini kicker runs one 9 mm layer on ribs about
  5 in apart. No source load-rates a single 11/32 deck; the spacing here is
  inferred from that build and is meant for kids, not adults.

## Files

- [ramp.py](ramp.py): build123d model with checks (spans, ground clearance,
  stock yield, tipping).
- [plan.html](plan.html): design page (side view, side blank layout, steps).
- [cutlist.md](cutlist.md), `cutlist.csv`, `mtb-ramp.step`.
- `pipeline/options_page.py`, `pipeline/plan_page.py`: page generators.

## Open

- Brian approved the design 2026-11-30 ("Yes, build it"). Shop page
  [cutlist.html](cutlist.html) and `cutlist.pdf` built the same day: viewer
  hero image, a drawing per cut, five assembly steps with viewer images.
  Regenerate with `ramp.py`, `pipeline/shots.py` (viewer open),
  `pipeline/make_shop_page.py`, `pipeline/make_pdf.py`.
- Not built in wood yet. Write `knowledge/learnings/mtb-ramp.md` after the
  build: how the 8 ft bend went, measured sheet sizes, whether it slides.
- Not verified: the 11/32 sheet's exterior rating (check the stamp), actual
  sheet and 3/4 ply sizes (measure before cutting ribs).
