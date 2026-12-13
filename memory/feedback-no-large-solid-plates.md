---
name: feedback-no-large-solid-plates
description: never fill a large plate 100% solid (PETG especially); solid skins + sparse core + solid modifiers at screws and load paths; flag slice windows over 1.0 plastic per volume; brim on long parts near the bed edge
metadata:
  type: feedback
---

Do not print a large flat region 100% solid. Use solid top and bottom skins (about 1.5 mm), the normal walls, a sparse core, and solid modifier zones only round screws and along load paths. Give long parts that reach near the bed edge a brim.

**Why:** the Sonos Beam mount's first print (2026-12-13, PETG Basic, 0.6 nozzle, 240 x 146 mm plate packed solid for 40 layers, no brim) had one end ploughed rough by the nozzle and Brian stopped it. In a solid block surplus plastic has nowhere to go and builds up layer by layer. The 100% fill was my setting, not Brian's pick. My reading of the photo; whether that end also lifted is unknown. See [[project-sonos-beam-wall-mount]].

**How to apply:** when strength seems to call for "solid", put the solid where the load is ([[feedback-solid-infill-at-screw-holes]], [[feedback-modifiers-inside-the-body]]) and check stress with the core counted as nothing. In slice checks flag fill windows over 1.0 plastic per volume as well as under the minimum.
