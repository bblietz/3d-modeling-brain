---
name: project-santa-cruz-city-tag
description: "Santa Cruz City crest luggage tag: option A (die-cut shield, 3 in tall, eyelet on top) modeled and 3MF slice-verified 2026-12-08 on the Sharks tag recipe (1 h 29 min, 21 g); traced from a 302 px screenshot; back text, roster and his look still pending; not printed"
metadata:
  node_type: memory
  type: project
  originSessionId: 13ec5ba3-92b9-403f-9b90-85efe2a68073
  modified: 2026-12-09T05:00:37.739Z
---

Luggage / backpack tag with the Santa Cruz City soccer club's current shield crest (navy / light blue / white), the successor to the Sharks tags. Project folder `projects/Santa-Cruz-City-tag/`; start from its `brief.md`.

**State 2026-12-08:** Brian picked option A from the options page ("A, 3 in tall"): the tag is the die-cut crest, 61.2 x 87.0 x 4.52 mm, round eyelet on top with a 5.2 mm hole. Built like the Sharks tag after he said "look at the other santa cruz sharks luggage tag file": white base 3.32, light blue tier +0.6 (sky, CITY), navy tier +1.2 (border, wave, birds, SANTA CRUZ, bottom panel, ball), navy back text inlaid 0.56, 37 layers at 0.12 on the 0.4 nozzle, PETG. Model `santa-cruz-city-tag.py` (build123d) reads `traced.json` from `pipeline/trace.py`; per-colour STLs and renders exist. Print file `santa-cruz-city-tag.3mf` from `pipeline/make_print_3mf.py`: 1 h 28 min 53 s, 21.06 g, 12 filament changes, letter modifiers over SANTA CRUZ (infill_direction 90) and CITY (infill_direction 0, its top layer has the opposite parity) plus the concentric back-text modifier; written with `ACCEPT_LETTER_SPECKS=1` because nine sub-0.03 mm2 corner / buried specks keep the letters off the recipe's 0.00 void target (none open in the face). Not opened in the Studio GUI, not printed.

**Not settled:** Brian did not answer what goes on the back or how many tags; the model carries the Sharks layout with MAX / 18 / 2015-2016 as a stand-in (env `KID_NAME`, `KID_NUMBER`, `TEAM_YEARS`). He also did not answer whether to download the sharper logo (724 x 900) from the club's site, so the trace comes from his Desktop screenshot (crest 302 px wide) and the 11.5 mm soccer ball is the weak spot: seams recovered with an unsharp mask but slightly ragged close up. His look at the model is still pending.

**Why:** same club as the Sharks tags, new crest; he wants the same kind of tag.

**How to apply:** do not re-ask the two passed-over questions unprompted; if he supplies a sharper logo, rerun `pipeline/trace.py` with `LOGO=<file>` and check its crop rows and thresholds. Trace lesson worth reusing on any small JPEG logo: locate edges on luminance (full resolution), use colour only to label inks, and gate sharpened pixels by colour evidence. Related: [[feedback-logo-recreation-fidelity]], [[feedback-raised-letters-recipe]], [[project-logodude]], [[feedback-one-multiplate-3mf]].
