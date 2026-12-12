---
title: Materials for parts that carry a load for months (X2D)
type: knowledge
created: 2026-12-11
tags: [materials, x2d, creep, asa, petg, pla, abs, wall-mount]
---
# Materials for parts that carry a load for months

Wall mounts, hooks, shelves, brackets: anything that holds weight all day, every day. Researched 2026-12-11 for the Sonos Beam wall mount ([[sonos-beam-wall-mount]]). The question was Brian's: "research if PLA, PETG or another material like ABS is better".

## Verdict

| Material | Verdict | Why |
|---|---|---|
| ASA | best on the evidence | lowest creep in the one side-by-side hobby test (My Tech Fun 2021, Prusament filaments), at room temperature and after 2 h at 46 C; heat deflection 100 / 92 C; satin black. Needs the chamber on heat, gives off styrene, has the weakest layer bond of the group (Z impact 4.9 kJ/m2) and cracks soon after it yields |
| PETG Basic | fine indoors at low stress | tensile 51 MPa along the strands, 35 across layers; Z impact 10.5; stretches and sags before it breaks, so it warns. About twice ASA's creep in that test, and creep speeds up above about 45 C. Heat deflection 71 / 68 C. Glossy |
| ABS | no advantage over ASA | same printing demands, heat deflection 87 / 84 C, not UV stable |
| PLA Basic, Matte, CF | avoid | a loaded test clip collapsed after 2 h at 46 C; printed PLA turns brittle within 200 days at room temperature; reported failures are sudden. PLA Matte has half the cross-layer toughness of Basic ([[pla-matte-x2d]]) |
| PETG HF, PETG Matte | avoid for this | PETG HF has the lowest layer strength of the PETG grades (Z tensile 23 MPa) |

Confidence: high that PLA is wrong for a sustained load, medium that ASA beats PETG. The ASA creep numbers are Prusament's, not Bambu's; My Tech Fun's Bambu ASA and ABS creep data exist only as downloadable spreadsheets that were not fetched.

## Design rule

- Data-sheet strength is a short-term number. For a load that stays on, Ticona's design guide for plastics allows 5 to 10% of it where failure matters. On these filaments that is about **2 to 3 MPa along the strands and 1.5 MPa across layers**.
- Geometry and print direction matter more than ASA against PETG. Put the load along the layers ([[printer-x2d]]), make the section deep where the moment is, and print load paths solid.
- Published failures of printed speaker shelves were at the shelf-to-wall corner, printed so the corner loaded across the layers. Print an L bracket on its side, so every layer holds the whole L.
- A bolt through plastic loses some clamp as the plastic relaxes. Use a washer and say "check it again after a week".
- ASA on the X2D: the chamber fan switch on heat, and in a CLI-built 3MF set the bed type (the CLI default is the Cool Plate, which gives ASA a 0 C bed).

## Sources

- Bambu Lab technical data sheets: PLA Basic, PETG Basic, ASA, ABS.
- My Tech Fun creep test (2021): https://www.mytechfun.com/video/143
- Amza et al. 2021, ageing of printed PLA and PETG: https://pmc.ncbi.nlm.nih.gov/articles/PMC8659210/
- CNC Kitchen, PLA against PETG against ASA: https://cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament
- Ticona, Designing with Plastic (the 5 to 10% rule).
