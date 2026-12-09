"""Bambu Studio project 3MF for the Santa Cruz City crest tag: santa-cruz-city-tag.3mf, one plate, ONE object.

  object "Santa Cruz City tag <NAME> <NUMBER>", three parts in the model's shared coordinates (santa-cruz-city-tag.py):
    white base          filament 1  z 0..3.32      layers 1-27
    navy artwork        filament 2  z 3.32..4.52   layers 28-37 (border, wave, birds, SANTA CRUZ, panel, ball)
                                    z 0..0.56      layers 1-4   (name / number / years inlaid in the bed face)
    light blue artwork  filament 3  z 3.32..3.92   layers 28-32 (sky and CITY)
  37 layers: 0.20 first + 36 x 0.12 (0.12mm High Quality @BBL X2D, 0.4 nozzle), PETG Basic x3, Textured PEI.

The locked "Sharks tag" lettering recipe (knowledge/lettering-x2d.md, projects/Sharks-nametag/final/README.md),
rebuilt on the CURRENT Studio presets (inherits chain + include templates, flatten() as in
projects/Logodude/pipeline/make_tag_3mf.py; the Sharks flat-*.json files date from August):
  - LOCKED process keys (the Sharks SMOOTH_TOP set), every one listed in different_settings_to_system
  - object key detect_narrow_internal_solid_infill 0 through the assemble list's print_params
  - the modifier parts of modifiers() below (letter fill-core C7 keys; back text concentric)
  - the 2 x 3 x 3 flush block, Manual filament map (all three on the main nozzle), Textured PEI at the stock 70 C
  - prime tower at the free spot nearest the bed centre (brim >= 12 mm from the tag, >= 15 mm from the bed edges),
    its brim re-measured from the file's own slice (one rebuild pass if it moved)

The script rebuilds the model first (EXPORT=1, SHOW removed), so the 3MF always matches the source, and verifies
its own output with asserts: authored file and CLI round trip, a real offline slice, and G-code proofs (colour per
layer and footprint, one wall and fill direction on the letter tops, stacked voids, and a baseline slice without
the modifiers proving they changed nothing outside their own footprints). The deliverable is only written after
every assert has passed. Every Bambu CLI run sits in a memory-capped systemd scope, one at a time.

Usage (from the vault root):
    .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/make_print_3mf.py
    KID_NAME=MAX KID_NUMBER=18 TEAM_YEARS=2015-2016 .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/make_print_3mf.py
Writes projects/Santa-Cruz-City-tag/santa-cruz-city-tag.3mf (OUT=<path> writes it somewhere else); the candidate file,
the slices, report.json and the letter-top pictures go to pipeline/build/.

The letter-void gate. The recipe's required result is 0.00 mm2 of visible stacked voids on the letter tops (the
toolpath_voids.py measure). On this tag's letters the measure leaves a few specks under 0.03 mm2 that are not voids
in the letter face (outline corner tips, and pockets the top layer covers; see letter_metrics). The script does not
decide that for you: with everything else proven it stops at that gate, the checked candidate left in pipeline/build/,
unless ACCEPT_LETTER_SPECKS=1 is set, which accepts specks of those two kinds up to SPECK_MAX each (a void in the
letter face still fails) and writes the deliverable.
"""
import hashlib
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

import numpy as np
import shapely
import trimesh
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.affinity import translate
from shapely.geometry import MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

PIPE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(PIPE)
VAULT = os.path.dirname(os.path.dirname(PROJECT))
SHARKS = os.path.join(VAULT, "projects", "Sharks-nametag", "pipeline")
sys.path.insert(0, SHARKS)
import fillcore_mod as fm  # noqa: E402  section_polys, extrude, centered, layer_centers, object_pos, check_object, recipe keys
import gcode_features as gf  # noqa: E402  header
import graft_slice as gs  # noqa: E402  graft_config, ensure_instances
import toolpath_voids as tv  # noqa: E402  rasterize, poly_mask, fill_direction, disk and the measure's constants

STEM = "santa-cruz-city-tag"
BUILD = f"{PIPE}/build"
OUT = os.environ.get("OUT", f"{PROJECT}/{STEM}.3mf")
PY = f"{VAULT}/.venv/bin/python"
ROOT = os.path.expanduser("~/.config/BambuStudio/system/BBL")
MACHINE = "Bambu Lab X2D 0.4 nozzle"
PROCESS = "0.12mm High Quality @BBL X2D"
FILAMENT = "Bambu PETG Basic @BBL X2D 0.4 nozzle"
NOZZLE = "0.4"
COLOURS = ["#FFFFFF", "#031D39", "#4AA4E0"]            # filament n = position in this list: white, navy, light blue
PARTS = [("white", "white base", 1), ("navy", "navy artwork", 2), ("blue", "light blue artwork", 3)]   # white = anchor
KID_NAME = os.environ.get("KID_NAME", "MAX").upper()   # same defaults as the model
KID_NUMBER = os.environ.get("KID_NUMBER", "18")
TEAM_YEARS = os.environ.get("TEAM_YEARS", "2015-2016")
ACCEPT_LETTER_SPECKS = os.environ.get("ACCEPT_LETTER_SPECKS") == "1"   # see "The letter-void gate" above
PLATE = " ".join(s for s in (KID_NAME, KID_NUMBER) if s)
OBJECT = f"Santa Cruz City tag {PLATE}".strip()
CENTER = (128.0, 128.0)                                # the tag's bounding box centre on the 256 x 256 bed
BED_TYPE = "Textured PEI Plate"
BED_KEYS = ("textured_plate_temp", "textured_plate_temp_initial_layer")
FILAMENT_MAP = ["1", "1", "1"]                         # all three on extruder 1 (the AMS-fed main nozzle)
EXPECT_LAYERS = {"inlay": 4, "base": 27, "blue": 32, "navy": 37}   # the layer each tier tops out on
# Every Bambu CLI run (assemble, round trip, slice) goes through this scope: the box runs live trading services.
SCOPE = ["systemd-run", "--user", "--scope", "--quiet", "-p", "MemoryMax=12G", "-p", "MemoryHigh=10G",
         "-p", "MemorySwapMax=2G", "-p", "OOMPolicy=continue", "--"]

# Locked process keys = the Sharks SMOOTH_TOP set (flatten_04.py), re-applied to the current preset. List values
# are written once per extruder variant of the preset. Every key goes in different_settings_to_system[0].
LOCKED = {
    "ironing_type": "no ironing",                      # PETG pits and smears under ironing
    "top_one_wall_type": "not apply",                  # coupon C: two walls on every top surface (the letter modifier overrides)
    "top_surface_line_width": "0.42", "top_shell_layers": "5", "top_surface_speed": ["60"],
    "seam_gap": "0%", "small_perimeter_speed": ["30"], "small_perimeter_threshold": ["10"], "gap_infill_speed": ["40"],
    "wall_generator": "arachne", "wall_distribution_count": "3", "wall_transition_filter_deviation": "50%",
    "min_feature_size": "10%", "min_bead_width": "50%",
    "sparse_infill_density": "50%", "sparse_infill_pattern": "zig-zag",
    "skirt_loops": "2", "skirt_distance": "3", "skirt_height": "1",        # Brian's standing rule (feedback-keep-skirt)
    "initial_layer_speed": ["30"], "initial_layer_infill_speed": ["50"],   # the small first-layer inlay islands bond
    "prime_tower_brim_width": "5", "prime_tower_rib_wall": "1", "prime_tower_fillet_wall": "1",
}
OBJECT_KEYS = fm.C7_OBJECT_KEYS                        # detect_narrow_internal_solid_infill 0
C7_KEYS = fm.C7_MOD_KEYS                               # wall_loops 1, top_one_wall_type all top, 0.3 fill lines, infill_direction 90
BACK_KEYS = fm.BACK_MOD_KEYS                           # internal_solid_infill_pattern concentric
BACK_BUFFER = fm.BACK_BUFFER                           # 0.5 mm: inside the white's two walls round each inlaid stroke
LETTER_BUFFER = 0.3                                    # mm, the validated letter modifier: outlines grown by this
LETTER_BAND = 5                                        # layers under a word's top that its modifier covers (the Sharks band)
LETTER_ABOVE = fm.MOD_ABOVE                            # 0.08 mm of modifier over the letter top (SANTA CRUZ)
CITY_ABOVE = 0.02                                      # CITY tops out under navy layers: 0.08 would reach layer 33's slice plane
CITY_UNDER = 4                                         # white layers under CITY that its modifier also changes (see modifiers)
MOD_CLEAR = 0.03                                       # a modifier face stays at least this far from every slice plane
OUTSIDE_TOL = 1e-4                                     # mm3: "no modifier volume outside the body" at file precision
# Layer-1 prime tower brim relative to wipe_tower_x/y (x0, y0, x1, y1), measured on this file's own slice 2026-12-08
# (the Sharks single was (-3.74, -5.03, 47.79, 47.55)); main() re-measures it every run and rebuilds once if it moved.
BRIM_OFFSETS = (-5.26, -5.29, 45.30, 44.37)
BRIM_TOL = 0.5
NOT_PART = ("Prime tower", "Wipe tower", "Skirt", "Brim", "Flush + retract net", "Start purge", "Custom", "Support",
            "Support interface", "Support transition")
FOOT_PAD = 0.05                                        # mm, a colour's extrusion centre lines stay inside its outline + this
ZONE_PAD = 0.05                                        # mm, a bead is outside a modifier when its centre line is farther than
#                                                        half a line width plus this from the modifier's footprint
STEM_LEAN_MAX = 15.0                                   # deg, the words sit on a shallow arc; fill at 90 is still along the stems
CORNER_BAND = 0.15                                     # mm, a stacked-void blob this close to the outline is an outline corner tip
SPECK_MAX = 0.03                                       # mm2, the largest corner / buried speck ACCEPT_LETTER_SPECKS=1 accepts
PATH_TOL = 0.005                                       # mm, two toolpaths this close are the same path (G-code resolution 0.001)
RELINK_MAX = 1.0                                       # mm, re-linked solid fill: the same lines, joined at other ends (about two line spacings)
CONCENTRIC_MAX, RECTILINEAR_MIN = 0.6, 0.8             # share of fill length within tv.ANGLE_TOL of its main direction


# ------------------------------------------------------------------ presets
def load(kind, name):
    with open(f"{ROOT}/{kind}/{name}.json") as f:
        return json.load(f)


def flatten(kind, name):
    """inherits chain plus include templates (projects/Logodude/pipeline/make_tag_3mf.py)."""
    chain = [load(kind, name)]
    while "inherits" in chain[-1]:
        chain.append(load(kind, chain[-1]["inherits"]))
    merged = {}
    for layer in reversed(chain):
        for inc in layer.get("include", []):
            merged.update({k: v for k, v in load(kind, inc).items() if k not in ("name", "type", "from", "instantiation")})
        merged.update(layer)
    merged.pop("inherits", None)
    merged.pop("include", None)
    merged["name"] = name
    return merged


PROCESS_SYS = flatten("process", PROCESS)
MACHINE_CFG = flatten("machine", MACHINE)
FILAMENT_CFG = flatten("filament", FILAMENT)
BED_TEMP = FILAMENT_CFG["textured_plate_temp"][0]
NOZZLE_TEMP = FILAMENT_CFG["nozzle_temperature"][0]
assert MACHINE in FILAMENT_CFG["compatible_printers"] and MACHINE in PROCESS_SYS["compatible_printers"], (FILAMENT, PROCESS, MACHINE)
assert (BED_TEMP, NOZZLE_TEMP, FILAMENT_CFG["filament_type"][0]) == ("70", "250", "PETG"), (BED_TEMP, NOZZLE_TEMP)
assert all(FILAMENT_CFG[k] == [BED_TEMP] for k in BED_KEYS), "PETG Basic stock textured-plate temperatures"
assert MACHINE_CFG["nozzle_diameter"] == [NOZZLE, NOZZLE], MACHINE_CFG["nozzle_diameter"]
assert (PROCESS_SYS["layer_height"], PROCESS_SYS["initial_layer_print_height"]) == ("0.12", "0.2")
BEAD = float(PROCESS_SYS["line_width"])                # 0.42 mm
PROCESS_CFG = dict(PROCESS_SYS)
for _k, _v in LOCKED.items():
    PROCESS_CFG[_k] = [_v[0]] * len(PROCESS_SYS[_k]) if isinstance(_v, list) else _v


def cli(args, what, timeout=1800):
    """One Bambu Studio CLI run in BUILD, inside the memory-capped scope."""
    r = subprocess.run(SCOPE + ["bambu-studio"] + args, capture_output=True, text=True, timeout=timeout, cwd=BUILD)
    assert r.returncode == 0, f"CLI {what} rc={r.returncode}:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    return r


# ------------------------------------------------------------------ model and geometry
def rebuild_model():
    """Run the model with EXPORT=1 so the STLs and the 2D outlines beside it are this run's."""
    env = dict(os.environ, EXPORT="1", KID_NAME=KID_NAME, KID_NUMBER=KID_NUMBER, TEAM_YEARS=TEAM_YEARS)
    env.pop("SHOW", None)
    t0 = time.time()
    r = subprocess.run([PY, f"{PROJECT}/{STEM}.py"], env=env, capture_output=True, text=True, timeout=900, cwd=VAULT)
    assert r.returncode == 0, f"model build failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    assert "all checks passed" in r.stdout and r.stdout.startswith(f"{KID_NAME} {KID_NUMBER} {TEAM_YEARS}: tag "), r.stdout
    for name in [f"{STEM}-{c}.stl" for c, _, _ in PARTS] + [f"{STEM}-2d.json"]:
        assert os.path.getmtime(f"{PROJECT}/{name}") >= t0 - 1, f"{name} was not rewritten by the model"
    return r.stdout.strip().splitlines()[0]


def _same(a, b, tol=1e-3):
    return a.symmetric_difference(b).area < tol


def _pick(sections, wanted, label):
    """The mesh cross-section polygons that are the outlines `wanted` (2D JSON), in that order."""
    out = []
    for w in wanted:
        hits = [s for s in sections if _same(s, w)]
        assert len(hits) == 1, f"{label}: {len(hits)} mesh outlines match the letter at x {w.centroid.x:.1f}"
        out.append(hits[0])
    return out


def load_geometry():
    """Everything the build and the proofs need, read from the model's STLs and its 2D outline file (tag mm)."""
    with open(f"{PROJECT}/{STEM}-2d.json") as f:
        d2 = json.load(f)
    first, layer = d2["layer"]
    tops = {k: float(v) for k, v in d2["z"].items()}
    assert (f"{first:g}", f"{layer:g}") == (PROCESS_SYS["initial_layer_print_height"], PROCESS_SYS["layer_height"]), (first, layer)
    top_layer = {k: 1 + (v - first) / layer for k, v in tops.items()}
    assert all(abs(v - round(v)) < 1e-6 for v in top_layer.values()), f"tier tops off the layer grid: {top_layer}"
    top_layer = {k: int(round(v)) for k, v in top_layer.items()}
    assert top_layer == EXPECT_LAYERS, top_layer
    centers = fm.layer_centers(first, layer, tops["navy"])
    assert len(centers) == EXPECT_LAYERS["navy"]
    meshes = {c: trimesh.load(f"{PROJECT}/{STEM}-{c}.stl") for c, _, _ in PARTS}
    assert all(m.is_watertight for m in meshes.values())
    zr = {c: (round(float(m.bounds[0][2]), 4), round(float(m.bounds[1][2]), 4)) for c, m in meshes.items()}
    assert zr == {"white": (0.0, round(tops["base"], 4)), "navy": (0.0, round(tops["navy"], 4)),
                  "blue": (round(tops["base"], 4), round(tops["blue"], 4))}, zr
    P = {k: [Polygon(q["outer"], q["holes"]) for q in d2[k]] for k in ("body", "navy", "blue", "santa_cruz", "city")}
    hx, hy, hd = d2["hole"]
    z_lo, z_hi = (tops["base"] + tops["blue"]) / 2, (tops["blue"] + tops["navy"]) / 2   # mid light-blue tier, mid navy-only tier
    sec = lambda c, z: fm.section_polys(meshes[c], z)   # noqa: E731
    # the body: the white base's outline (with the hang hole), the same above the inlay as in the 2D file
    base = unary_union(sec("white", (tops["inlay"] + tops["base"]) / 2))
    assert _same(base, P["body"][0].difference(Point(hx, hy).buffer(hd / 2, 96)), 0.02), "white base outline differs from the 2D file"
    # navy and light blue artwork: prisms (same outline low and high), matching the 2D file
    navy_fp, blue_fp = unary_union(sec("navy", z_hi)), unary_union(sec("blue", z_lo))
    assert _same(navy_fp, unary_union(sec("navy", z_lo))) and _same(navy_fp, unary_union(P["navy"])), "navy artwork is not the 2D file's prisms"
    assert _same(blue_fp, unary_union(P["blue"])) and not sec("blue", z_hi), "light blue artwork is not the 2D file's prisms"
    assert not sec("white", z_lo), "white above the base"
    santa = _pick(sec("navy", z_hi), P["santa_cruz"], "SANTA CRUZ")
    assert all(_same(a, b, 1e-9) for a, b in zip(santa, _pick(sec("navy", z_lo), P["santa_cruz"], "SANTA CRUZ low"))), "letters are not prisms"
    city = _pick(sec("blue", z_lo), P["city"], "CITY")
    assert len(santa) == 9 and len(city) == 4
    # the back inlay: every navy outline inside the first four layers, nothing navy between it and the artwork
    back = sec("navy", tops["inlay"] / 2)
    assert back and not sec("navy", (tops["inlay"] + tops["base"]) / 2), "navy between the back inlay and the artwork"
    back = unary_union(back)
    # (the glyph curves are tessellated, so two cross-sections of the inlay differ by a few hundredths of a mm2)
    assert _same(back, unary_union(sec("navy", 0.05)), 1e-3 * back.area) and back.buffer(BACK_BUFFER + 0.5).within(base), "back inlay"
    anchor = meshes["white"].bounds.mean(axis=0)
    pos = (CENTER[0] - float(anchor[0]), CENTER[1] - float(anchor[1]))    # where the STLs' shared origin lands on the plate
    lean = [_stem_lean(p) for p in santa + city]
    assert max(abs(v) for v in lean) <= STEM_LEAN_MAX, f"letter stems lean {lean}"
    return dict(first=first, layer=layer, tops=tops, centers=centers, n_layers=len(centers), meshes=meshes,
                base=base, navy=navy_fp, blue=blue_fp, santa=santa, city=city, back=back, anchor=anchor, pos=pos,
                lean_santa=lean[:9], lean_city=lean[9:], stl_bounds={c: m.bounds.copy() for c, m in meshes.items()})


def _stem_lean(p):
    """Degrees the letter's long axis leans off +Y (minimum rotated rectangle)."""
    xy = np.asarray(p.minimum_rotated_rectangle.exterior.coords)[:4]
    e = max((xy[1] - xy[0], xy[2] - xy[1]), key=lambda v: float(np.hypot(*v)))
    a = math.degrees(math.atan2(e[1], e[0])) % 180
    return round(a - 90, 1)


def layers_between(G, z0, z1):
    """Layer numbers whose slice plane (layer centre) lies inside z0..z1; asserts MOD_CLEAR from every plane."""
    for c in G["centers"]:
        assert min(abs(c - z0), abs(c - z1)) > MOD_CLEAR - 1e-9, (c, z0, z1)
    return [i + 1 for i, c in enumerate(G["centers"]) if z0 < c < z1]


def make_modifier(G, key, name, src, shape, z0, z1, keys, layers, reach=None, letters=None, outside=0.0):
    """One modifier part: `shape` (tag mm) extruded z0..z1, touching exactly `layers`. `reach` = the layers it is
    allowed to change (default: its own), `letters` = the outlines it serves, `outside` = mm3 of it outside the body."""
    assert layers_between(G, z0, z1) == layers, (key, layers_between(G, z0, z1), layers)
    mesh = fm.extrude(shape, z0, z1)
    assert mesh.is_watertight, key
    return dict(key=key, name=name, src=src, shape=shape, z0=z0, z1=z1, keys=dict(keys), layers=layers, mesh=mesh,
                reach=list(reach or layers), letters=letters, outside=outside)


def keys_text(keys):
    return ", ".join(f"{k} {v}" for k, v in keys.items())


def letters_modifier(G, key, word, polys, tier, above, under=0):
    """The Sharks fill-core (C7) modifier for one word: its letter outlines grown LETTER_BUFFER, from the layer
    boundary LETTER_BAND layers under the letter top to `above` over it.
    infill_direction: solid fill turns 90 degrees per layer and runs at infill_direction on odd layers (measured,
    then proven on the slice by check_gcode), so a word whose top layer is odd takes 90 and an even one 0: either
    way the top-layer lines run along the stems (+Y)."""
    top, top_layer = G["tops"][tier], EXPECT_LAYERS[tier]
    z0, z1 = top - LETTER_BAND * G["layer"], top + above
    word_fp = unary_union(polys)
    shape = unary_union([p.buffer(LETTER_BUFFER) for p in polys])
    others = unary_union([G["navy"], G["blue"]]).difference(word_fp.buffer(1e-6))
    assert others.distance(word_fp) > LETTER_BUFFER + BEAD + ZONE_PAD, f"{word}: other artwork {others.distance(word_fp):.2f} mm from the letters"
    keys = dict(C7_KEYS, infill_direction="90" if top_layer % 2 else "0")
    layers = list(range(top_layer - LETTER_BAND + 1, top_layer + 1))
    ring = (shape.area - word_fp.area) * (top - z0) + shape.area * above     # the grown outline and the overhang are air
    mod = make_modifier(G, key, f"MOD {word} letters C7: {keys_text(keys)}", f"mod-{key}.stl", shape, z0, z1, keys, layers,
                        reach=list(range(layers[0] - under, layers[-1] + 1)), letters=list(polys), outside=ring)
    return dict(mod, tool=[c for c, _, _ in PARTS].index(tier), lean=max(abs(_stem_lean(p)) for p in polys))


def modifiers(G):
    """The modifier parts, in file order (evidence: pipeline/modifier_study.py, slices of 2026-12-08).

    SANTA CRUZ (navy, ten letter layers 28-37): the C7 keys over the top five, layers 33-37, z 3.92..4.60, as on the
      Sharks tag. Over all ten layers the lower five came out worse (one wall and sparse infill) and white layer 27 changed.
    CITY (light blue, five letter layers 28-32, strokes about 2.4 mm): the control slice is NOT clean (two walls
      plus fill at 135 degrees, 0.21 mm2 of face voids), so it gets the same keys over its five layers, z 3.32..3.94,
      with infill_direction 0: its top is an even layer, and 90 would lay the top lines across the stems.
      CITY stands on the white base (SANTA CRUZ's band stands on its own lower letter layers), and with one letter
      wall instead of two the slicer leaves a wider strip of sparse infill in the CITY_UNDER white layers under each
      stroke: the modifier's reach is layers 24-32.
    back text (navy inlay, layers 1-4): internal_solid_infill_pattern concentric over the inlay grown BACK_BUFFER,
      z 0.16..0.56 (layers 2-4; layer 1 is the visible face), inside the white base.

    The letter modifiers are the validated buffered form (outlines + 0.3 mm, z overhang), which stands partly outside
    the body. An inside-the-body form (the outlines exactly, stopping 0.02 mm under the letter top, also as the
    letters' own mesh squashed to the band) gave the same metrics but not the same toolpaths: walls up to 0.05 mm and
    one fill link 0.13 to 0.17 mm away in layers 33-36, and the slicer repeats a slice to 0.001 mm. So it is not used."""
    back = make_modifier(G, "back", f"MOD back text: {keys_text(BACK_KEYS)}", "mod-back-text.stl", G["back"].buffer(BACK_BUFFER),
                         G["first"] - 0.04, G["tops"]["inlay"], BACK_KEYS, list(range(2, EXPECT_LAYERS["inlay"] + 1)))
    return [letters_modifier(G, "santa-cruz", "SANTA CRUZ", G["santa"], "navy", LETTER_ABOVE),
            letters_modifier(G, "city", "CITY", G["city"], "blue", CITY_ABOVE, under=CITY_UNDER), back]


# ------------------------------------------------------------------ prime tower
def tower_spot(part_on_plate, offsets):
    """wipe_tower_x/y of the free spot closest to the bed centre: brim >= fm.TOWER_DISC_MIN from the part,
    >= fm.TOWER_EDGE_MIN from the edges (the edge rule keeps it off every corner, the back-left one included)."""
    cx, cy = (offsets[0] + offsets[2]) / 2, (offsets[1] + offsets[3]) / 2
    grid = [(float(x), float(y)) for x in np.arange(0, fm.BED, 0.5) for y in np.arange(0, fm.BED, 0.5)]
    for t in sorted(grid, key=lambda t: math.hypot(t[0] + cx - CENTER[0], t[1] + cy - CENTER[1])):
        if check_tower(t, part_on_plate, offsets, strict=False):
            return t
    raise AssertionError("no tower spot")


def check_tower(tower, part_on_plate, offsets, strict=True):
    x0, y0, x1, y1 = (tower[0] + offsets[0], tower[1] + offsets[1], tower[0] + offsets[2], tower[1] + offsets[3])
    edge = min(x0, y0, fm.BED - x1, fm.BED - y1)
    part = box(x0, y0, x1, y1).distance(part_on_plate)
    ok = edge >= fm.TOWER_EDGE_MIN and part >= fm.TOWER_DISC_MIN
    assert ok or not strict, f"tower {tower}: brim {part:.2f} mm from the tag, {edge:.2f} mm from a bed edge"
    return (round(part, 2), round(edge, 2)) if ok else None


# ------------------------------------------------------------------ build
def assemble(G):
    """CLI: the three STLs as ONE object at CENTER with the object key -> BUILD/raw.3mf."""
    os.makedirs(BUILD, exist_ok=True)
    for f in os.listdir(BUILD):
        if os.path.isfile(f"{BUILD}/{f}"):
            os.remove(f"{BUILD}/{f}")
    for fname, data in (("machine.json", MACHINE_CFG), ("process.json", PROCESS_CFG), ("filament.json", FILAMENT_CFG)):
        with open(f"{BUILD}/{fname}", "w") as f:
            json.dump(data, f, indent=1)
    # pos_x/pos_y place the STLs' shared origin; one assemble_index = one object; print_params = object keys
    spec = {"plates": [{"plate_name": PLATE, "need_arrange": False, "plate_params": {"curr_bed_type": BED_TYPE},
                        "objects": [{"path": f"{PROJECT}/{STEM}-{c}.stl", "count": 1, "filaments": [fid], "assemble_index": [1],
                                     "pos_x": [G["pos"][0]], "pos_y": [G["pos"][1]], "pos_z": [0]} for c, _, fid in PARTS],
                        "assembled_params": [{"assemble_index": 1, "print_params": OBJECT_KEYS}]}]}
    with open(f"{BUILD}/assemble.json", "w") as f:
        json.dump(spec, f, indent=1)
    cli(["--arrange", "0", "--load-assemble-list", "assemble.json", "--load-settings", "machine.json;process.json",
         "--load-filaments", ";".join(["filament.json"] * len(PARTS)), "--export-3mf", "raw.3mf", "--outputdir", "."], "assemble")
    assert os.path.exists(f"{BUILD}/raw.3mf")


def patch_config(cfg, tower):
    """The CLI export's fixes: colours, Manual map, the flush block (extruders x filaments^2, 280 placeholders),
    bed type and stock temperatures, the tower, and every changed key in different_settings_to_system."""
    nf, ne = len(COLOURS), len(cfg["nozzle_diameter"])
    cfg["filament_colour"] = cfg["filament_multi_colour"] = list(COLOURS)
    cfg["filament_map_mode"], cfg["filament_map"], cfg["filament_nozzle_map"] = "Manual", list(FILAMENT_MAP), list(FILAMENT_MAP)
    cfg["flush_multiplier"], cfg["flush_multiplier_fast"] = ["1"] * ne, ["1.2"] * ne
    cfg["flush_volumes_matrix"] = ["0" if a == b else "280" for _ in range(ne) for a in range(nf) for b in range(nf)]
    cfg["flush_volumes_vector"] = ["140"] * (ne * nf)
    cfg["curr_bed_type"] = BED_TYPE
    for k in BED_KEYS:
        cfg[k] = [BED_TEMP] * nf
    cfg["wipe_tower_x"], cfg["wipe_tower_y"] = [f"{tower[0]:g}"], [f"{tower[1]:g}"]
    diff = cfg["different_settings_to_system"]
    assert len(diff) == nf + 2, diff    # [process, filament 1..n, machine]
    diff[0] = ";".join(sorted(set(x for x in diff[0].split(";") if x) | set(LOCKED)))
    for i in range(1, nf + 1):
        diff[i] = ";".join(sorted(set(x for x in diff[i].split(";") if x) | set(BED_KEYS)))
    return cfg


def _mesh_xml(oid, uuid, mesh):
    lines = [f'  <object id="{oid}" p:UUID="{uuid}" type="model">', "   <mesh>", "    <vertices>"]
    lines += [f'     <vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>' for x, y, z in mesh.vertices]
    lines += ["    </vertices>", "    <triangles>"]
    lines += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces]
    lines += ["    </triangles>", "   </mesh>", "  </object>"]
    return "\n".join(lines) + "\n"


def inject_modifier(block, model3d, objfiles, oid, pid, mod, pos):
    """fillcore_mod.inject_modifier with full-precision coordinates: the <part> (region keys BEFORE <mesh_stat/>,
    Studio drops keys after it) at the end of the object's model_settings block, a <component> in 3dmodel.model
    and the mesh, centred on its bounding box like the CLI's own parts, in the object's 3D/Objects file."""
    mesh_c, mc = fm.centered(mod["mesh"])
    t = [pos[0] + mc[0], pos[1] + mc[1], mc[2]]
    part = (f'    <part id="{pid}" subtype="modifier_part" uuid="7f0a1d2e-0000-4000-8000-{pid:012d}">\n'
            f'      <metadata key="name" value="{html.escape(mod["name"])}"/>\n'
            f'      <metadata key="matrix" value="1 0 0 {t[0]:.12g} 0 1 0 {t[1]:.12g} 0 0 1 {t[2]:.12g} 0 0 0 1"/>\n'
            f'      <metadata key="source_file" value="{mod["src"]}"/>\n'
            '      <metadata key="source_object_id" value="0"/>\n'
            '      <metadata key="source_volume_id" value="0"/>\n'
            f'      <metadata key="source_offset_x" value="{mc[0]:.12g}"/>\n'
            f'      <metadata key="source_offset_y" value="{mc[1]:.12g}"/>\n'
            f'      <metadata key="source_offset_z" value="{t[2]:.12g}"/>\n')
    for k, v in mod["keys"].items():
        part += f'      <metadata key="{k}" value="{v}"/>\n'
    part += (f'      <mesh_stat face_count="{len(mesh_c.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" '
             'facets_reversed="0" backwards_edges="0"/>\n    </part>\n')
    block = block[:-len("</object>")] + part + "</object>"
    om = re.search(rf'<object id="{oid}" [^>]*>\s*<components>(.*?)</components>', model3d, re.S)
    assert om, oid
    path = re.search(r'p:path="([^"]+)"', om.group(1)).group(1)
    comp = (f'    <component p:path="{path}" objectid="{pid}" p:UUID="{pid:08x}-b206-40ff-9872-83e8017abed1" '
            f'transform="1 0 0 0 1 0 0 0 1 {t[0]:.12g} {t[1]:.12g} {t[2]:.12g}"/>\n')
    model3d = model3d[:om.end() - len("</components>")] + comp + model3d[om.end() - len("</components>"):]
    fname = path.lstrip("/")
    assert " </resources>" in objfiles[fname]
    objfiles[fname] = objfiles[fname].replace(" </resources>", _mesh_xml(pid, f"{pid:08x}-81cb-4c03-9d28-80fed5dfa1dc", mesh_c)
                                              + " </resources>", 1)
    return block, model3d


def author(G, mods, tower, out):
    """BUILD/raw.3mf -> the project file `out`: patched settings, friendly names, Manual filament map, modifier parts."""
    with zipfile.ZipFile(f"{BUILD}/raw.3mf") as zin:
        cfg = patch_config(json.loads(zin.read("Metadata/project_settings.config")), tower)
        model = zin.read("Metadata/model_settings.config").decode()
        model3d = zin.read("3D/3dmodel.model").decode()
        objfiles = {n: zin.read(n).decode() for n in zin.namelist() if n.startswith("3D/Objects/")}
        blocks = list(re.finditer(r'<object id="(\d+)">.*?</object>', model, re.S))
        assert len(blocks) == 1, len(blocks)
        m = blocks[0]
        oid = m.group(1)
        block = re.sub(r'(<object id="\d+">\s*<metadata key="name" value=")[^"]*"', lambda k: f'{k.group(1)}{html.escape(OBJECT)}"',
                       m.group(0), count=1)
        for c, pname, _ in PARTS:   # the CLI names each part after its STL
            block, n = re.subn(rf'(<part id="\d+" subtype="normal_part"[^>]*>\s*<metadata key="name" value=")[^"]*("/>(?:(?!</part>).)*?value="{re.escape(STEM)}-{c}\.stl")',
                               rf'\g<1>{pname}\g<2>', block, flags=re.S)
            assert n == 1, (c, n)
        opos = fm.object_pos(model3d, oid, G["anchor"])
        assert max(abs(opos[0] - G["pos"][0]), abs(opos[1] - G["pos"][1]), abs(opos[2])) < 1e-4, f"object origin at {opos}, expected {G['pos']}"
        for mod in mods:
            block, model3d = inject_modifier(block, model3d, objfiles, oid, fm.next_object_id(model3d, objfiles), mod, opos)
        model = model[:m.start()] + block + model[m.end():]
        model, n = re.subn(r'( *)<metadata key="filament_map_mode" value="[^"]*"/>',
                           lambda k: f'{k.group(1)}<metadata key="filament_map_mode" value="Manual"/>\n'
                                     f'{k.group(1)}<metadata key="filament_maps" value="{" ".join(FILAMENT_MAP)}"/>', model)
        assert n == 1, n
        new = {"Metadata/project_settings.config": json.dumps(cfg, indent=4), "Metadata/model_settings.config": model,
               "3D/3dmodel.model": model3d, **objfiles}
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                zout.writestr(item, new[item.filename] if item.filename in new else zin.read(item.filename))


# ------------------------------------------------------------------ file checks
def world_parts(path):
    """[(subtype, name, trimesh in plate mm)] for every part of the file's single object, from the 3MF's own
    meshes and transforms (component, then build item); asserts no rotation or scale anywhere."""
    with zipfile.ZipFile(path) as z:
        ms = z.read("Metadata/model_settings.config").decode()
        m3 = z.read("3D/3dmodel.model").decode()
        objs = "".join(z.read(n).decode() for n in z.namelist() if n.startswith("3D/Objects/"))
    oid = re.search(r'<object id="(\d+)">', ms).group(1)
    comps = re.search(rf'<object id="{oid}" [^>]*>\s*<components>(.*?)</components>', m3, re.S).group(1)
    tf = {i: t.split() for i, t in re.findall(r'<component [^>]*objectid="(\d+)"[^>]*transform="([^"]*)"', comps)}
    item = dict(re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', m3))[oid].split()
    out = []
    for pid, sub, body in re.findall(r'<part id="(\d+)" subtype="(\w+)"[^>]*>(.*?)</part>', ms, re.S):
        name = html.unescape(re.search(r'key="name" value="([^"]*)"', body).group(1))
        t = tf[pid]
        assert t[:9] == item[:9] == "1 0 0 0 1 0 0 0 1".split(), (name, t, item)
        ob = re.search(rf'<object id="{pid}" [^>]*>(.*?)</object>', objs, re.S).group(1)
        v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', ob), float)
        f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', ob), int)
        v += np.array([float(t[9 + i]) + float(item[9 + i]) for i in range(3)])
        out.append((sub, name, trimesh.Trimesh(v, f, process=False)))
    return out


def outside_volume(mod_mesh, body_meshes, breaks):
    """mm3 of a (prismatic) modifier mesh outside the (prismatic) body: per z slab between `breaks`, the area of
    its cross-section not covered by the body's cross-section, times the slab thickness."""
    z0, z1 = float(mod_mesh.bounds[0][2]), float(mod_mesh.bounds[1][2])
    zs = sorted({z0, z1} | {b for b in breaks if z0 < b < z1})
    vol = 0.0
    for a, b in zip(zs, zs[1:]):
        zm = (a + b) / 2
        mod = unary_union(fm.section_polys(mod_mesh, zm))
        body = unary_union([p for m in body_meshes for p in fm.section_polys(m, zm)])
        vol += mod.difference(body).area * (b - a)
    return vol


def _value(v):
    """A setting's value with its number formatting removed."""
    if isinstance(v, list):
        return tuple(_value(x) for x in v)
    try:
        return float(str(v).rstrip("%"))
    except ValueError:
        return v


def check_file(path, label, G, mods, tower):
    """Asserts on a project file (the authored one and its CLI round trip). Returns {modifier key: mm3 outside the body}."""
    assert zipfile.ZipFile(path).testzip() is None, label
    with zipfile.ZipFile(path) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        ms = z.read("Metadata/model_settings.config").decode()
        m3 = z.read("3D/3dmodel.model").decode()
    nf = len(COLOURS)
    assert cfg["printer_settings_id"] == MACHINE and cfg["print_settings_id"] == PROCESS, label
    assert cfg["filament_settings_id"] == [FILAMENT] * nf and cfg["filament_type"] == ["PETG"] * nf, label
    assert cfg["nozzle_diameter"] == [NOZZLE, NOZZLE], (label, cfg["nozzle_diameter"])
    assert (cfg["layer_height"], cfg["initial_layer_print_height"]) == ("0.12", "0.2"), (label, cfg["layer_height"])
    assert cfg["filament_colour"] == COLOURS, (label, cfg["filament_colour"])
    assert cfg["filament_map"] == FILAMENT_MAP and cfg["filament_map_mode"] == "Manual", label
    assert cfg["curr_bed_type"] == BED_TYPE and all(cfg[k] == [BED_TEMP] * nf for k in BED_KEYS), label
    assert cfg["nozzle_temperature"][0] == NOZZLE_TEMP, label
    for k, v in LOCKED.items():
        got = cfg[k]
        assert (set(got) == {v[0]} if isinstance(v, list) else got == v), f"{label}: {k} = {got}"
    assert cfg.get("detect_narrow_internal_solid_infill", "1") == "1", f"{label}: the narrow-infill key belongs on the object, not the process"
    diff = cfg["different_settings_to_system"]
    assert len(diff) == nf + 2, (label, len(diff))
    listed = set(diff[0].split(";"))
    assert set(LOCKED) <= listed, f"{label}: locked keys missing from the diff list: {sorted(set(LOCKED) - listed)}"
    # (the CLI rewrites numbers on export, "1.0" as "1" and a percent option's "100" as "100%": compare values, not text)
    changed = {k for k, v in PROCESS_SYS.items() if k in cfg and _value(cfg[k]) != _value(v)
               and k not in ("name", "from", "type", "compatible_printers", "print_settings_id")}
    assert changed <= listed, f"{label}: process keys changed from the system preset but not in the diff list: {sorted(changed - listed)}"
    assert all(set(BED_KEYS) <= set(diff[i].split(";")) for i in range(1, nf + 1)), f"{label}: bed keys missing from the filament diff slots"
    assert (cfg["wipe_tower_x"], cfg["wipe_tower_y"]) == ([f"{tower[0]:g}"], [f"{tower[1]:g}"]), (label, cfg["wipe_tower_x"], cfg["wipe_tower_y"])
    ne = len(cfg["nozzle_diameter"])
    assert cfg["flush_volumes_matrix"] == ["0" if a == b else "280" for _ in range(ne) for a in range(nf) for b in range(nf)] \
        and len(cfg["flush_volumes_matrix"]) == 18, (label, cfg["flush_volumes_matrix"])
    assert len(cfg["flush_volumes_vector"]) == ne * nf and cfg["flush_multiplier"] == ["1"] * ne, label
    assert cfg["print_sequence"] == "by layer" and cfg["enable_prime_tower"] == "1", label
    # one plate, one object: three named parts with their filaments, then the modifier parts with their keys
    objs = re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S)
    assert len(objs) == 1, (label, len(objs))
    oid, body = objs[0]
    assert html.unescape(re.search(r'<metadata key="name" value="([^"]*)"', body).group(1)) == OBJECT, label
    plates = re.findall(r"<plate>(.*?)</plate>", ms, re.S)
    assert len(plates) == 1 and f'key="plater_name" value="{html.escape(PLATE)}"' in plates[0], label
    assert re.findall(r'key="object_id" value="(\d+)"', plates[0]) == [oid], label
    assert 'key="filament_map_mode" value="Manual"' in plates[0] and f'key="filament_maps" value="{" ".join(FILAMENT_MAP)}"' in plates[0], label
    assert f'key="bed_type" value="{BED_TYPE}"' in plates[0], label
    counts = fm.check_object(body, OBJECT_KEYS, [m["keys"] for m in mods], [str(fid) for _, _, fid in PARTS], label)
    assert counts == (len(PARTS), len(mods)), (label, counts)
    comps = re.search(rf'<object id="{oid}" [^>]*>\s*<components>(.*?)</components>', m3, re.S).group(1)
    assert len(re.findall(r"<component ", comps)) == len(PARTS) + len(mods), label
    # where everything really stands, from the file's own meshes
    parts = world_parts(path)
    assert [(s, n) for s, n, _ in parts] == [("normal_part", n) for _, n, _ in PARTS] + [("modifier_part", m["name"]) for m in mods], \
        (label, [(s, n) for s, n, _ in parts])
    shift = np.array([G["pos"][0], G["pos"][1], 0.0])
    for (c, _, _), (_, name, mesh) in zip(PARTS, parts):
        assert np.abs(mesh.bounds - (G["stl_bounds"][c] + shift)).max() < 1e-3, f"{label}: {name} stands at {mesh.bounds.tolist()}"
    wb = parts[0][2].bounds
    assert np.abs((wb[0] + wb[1])[:2] / 2 - np.array(CENTER)).max() < 1e-3 and abs(wb[0][2]) < 1e-6, f"{label}: tag not centred on {CENTER}: {wb.tolist()}"
    bodies = [mesh for s, _, mesh in parts if s == "normal_part"]
    breaks = [G["tops"][k] for k in ("inlay", "base", "blue", "navy")]
    outside = {}
    for mod, (_, name, mesh) in zip(mods, parts[len(PARTS):]):
        want = np.array([[*mod["shape"].bounds[:2], mod["z0"]], [*mod["shape"].bounds[2:], mod["z1"]]]) + shift
        assert np.abs(mesh.bounds - want).max() < 1e-3, f"{label}: {name} stands at {mesh.bounds.tolist()}, expected {want.tolist()}"
        assert mesh.is_watertight, (label, name)
        outside[mod["key"]] = outside_volume(mesh, bodies, breaks)
        # the back-text modifier is wholly inside the body; a letter modifier's grown outline and overhang are not
        assert abs(outside[mod["key"]] - mod["outside"]) < max(OUTSIDE_TOL, 2e-3 * mod["outside"]), \
            f"{label}: {name}: {outside[mod['key']]:.6f} mm3 outside the body, expected {mod['outside']:.6f}"
    return outside


# ------------------------------------------------------------------ slice
def slice_3mf(src, dst):
    """Offline slice (the graft_slice.py route: the file's own settings plus the keys only the GUI adds), the CLI
    inside the memory-capped scope. Returns the parsed slice."""
    with open(gs.LIVE) as f:
        live = json.load(f)
    grafted = dst[:-4] + "-grafted.3mf"
    with zipfile.ZipFile(src) as zin:
        cfg, _ = gs.graft_config(json.loads(zin.read("Metadata/project_settings.config")), live)
        model, _ = gs.ensure_instances(zin.read("Metadata/model_settings.config").decode())
        new = {"Metadata/project_settings.config": json.dumps(cfg, indent=4), "Metadata/model_settings.config": model}
        with zipfile.ZipFile(grafted, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                zout.writestr(item, new[item.filename] if item.filename in new else zin.read(item.filename))
    for attempt in range(3):   # the CLI occasionally dies (rc -11) in its thumbnail stage after a good slice; retry
        if os.path.exists(dst):
            os.remove(dst)
        r = subprocess.run(SCOPE + ["bambu-studio", "--slice", "1", "--export-3mf", dst, grafted],
                           capture_output=True, text=True, timeout=1800, cwd=BUILD)
        with open(dst[:-4] + "-slice.log", "w") as f:
            f.write(r.stdout + "\n--- stderr ---\n" + r.stderr)
        ok = r.returncode == 0 and os.path.exists(dst) and "Metadata/plate_1.gcode" in zipfile.ZipFile(dst).namelist()
        if ok:
            break
        print(f"  slice attempt {attempt + 1} of {os.path.basename(src)} failed, rc {r.returncode}", flush=True)
    os.remove(grafted)
    assert ok, f"offline slice of {src} failed (rc {r.returncode}); log {dst[:-4]}-slice.log"
    return read_slice(dst, r.returncode)


ARC_STEP = 0.05   # mm, G2/G3 arcs are cut into chords this long (the X2D G-code is arc-fitted)
_TOOL = re.compile(r"\s*T(\d+)(\s|$)")


def parse_gcode(g):
    """Extrusion segments of a Bambu plate G-code, one parser for every proof (toolpath_voids.parse_layers plus the
    filament and E of gcode_features.parse_moves): [(z, feature, filament index, x0, y0, x1, y1, e, width, start)].
    Relative E; arcs are subdivided with E shared by length; `start` marks the first segment after a travel.
    Moves before the first layer (the start G-code's purge) are left out."""
    segs = []
    x = y = 0.0
    z, w, feat, tool, extruding = None, 0.42, "?", 0, False
    for line in g.splitlines():
        if line[:3] in ("G1 ", "G0 ", "G2 ", "G3 "):
            parts = line.split(";")[0].split()
            vals = {}
            for p in parts[1:]:
                if p[0] in "XYEIJ" and len(p) > 1:
                    try:
                        vals[p[0]] = float(p[1:])
                    except ValueError:
                        pass
            nx, ny = vals.get("X", x), vals.get("Y", y)
            e = vals.get("E", 0.0)
            moved = "X" in vals or "Y" in vals
            if e > 0 and moved and z is not None:
                pts = [(x, y), (nx, ny)]
                if parts[0] in ("G2", "G3") and ("I" in vals or "J" in vals):
                    cx, cy = x + vals.get("I", 0.0), y + vals.get("J", 0.0)
                    r = math.hypot(x - cx, y - cy)
                    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                    if parts[0] == "G2":
                        while a1 >= a0:
                            a1 -= 2 * math.pi
                    else:
                        while a1 <= a0:
                            a1 += 2 * math.pi
                    n = max(2, int(abs(a1 - a0) * r / ARC_STEP) + 1)
                    pts = [(x, y)] + [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
                                      for i in range(1, n)] + [(nx, ny)]
                for (px, py), (qx, qy) in zip(pts, pts[1:]):
                    segs.append((z, feat, tool, px, py, qx, qy, e / (len(pts) - 1), w, not extruding))
                    extruding = True
            elif moved or e < 0 or parts[0] == "G0":
                extruding = False
            x, y = nx, ny
        elif line.startswith("; Z_HEIGHT:"):
            z, extruding = round(float(line.split(":")[1]), 3), False
        elif line.startswith("; FEATURE:"):
            feat = line.split(":", 1)[1].strip()
        elif line.startswith("; LINE_WIDTH:") or line.startswith("; WIDTH:"):
            w = float(line.split(":")[1])
        else:
            m = _TOOL.match(line)
            if m and int(m.group(1)) < 16:
                tool = int(m.group(1))
    return segs


def read_slice(path, rc=0):
    with zipfile.ZipFile(path) as z:
        g = z.read("Metadata/plate_1.gcode").decode(errors="ignore")
        info = z.read("Metadata/slice_info.config").decode()
    hdr = gf.header(g)
    segs = parse_gcode(g)
    zs = sorted({s[0] for s in segs})
    assert hdr["layers"] == len(zs), (hdr["layers"], len(zs))
    by_layer = {n: [] for n in range(1, len(zs) + 1)}
    no = {z: i + 1 for i, z in enumerate(zs)}
    for s in segs:
        by_layer[no[s[0]]].append(s)
    return dict(path=path, rc=rc, g=g, hdr=hdr, zs=zs, by_layer=by_layer,
                used={int(i): float(v) for i, v in re.findall(r'<filament id="(\d+)"[^>]*?used_g="([^"]*)"', info)},
                seconds=int(re.search(r'key="prediction" value="(\d+)"', info).group(1)))


def tool_changes(g):
    """(start tool, [(z, tool)] for every filament change after the start G-code, flush lengths)."""
    is_t = lambda line: _TOOL.match(line) and int(_TOOL.match(line).group(1)) < 16   # noqa: E731
    i = g.index("; Z_HEIGHT:")
    start = [line.split()[0] for line in g[:i].splitlines() if is_t(line)]
    assert start, "no tool selected in the start G-code"
    tools, z_now, changes = [start[-1]], None, []
    for line in g[i:].splitlines():
        if line.startswith("; Z_HEIGHT:"):
            z_now = round(float(line.split(":")[1]), 3)
        elif is_t(line):
            t = line.split()[0]
            if tools[-1] != t:
                changes.append((z_now, t))
            tools.append(t)
    flush = [float(v) for v in re.findall(r"^M620\.10 A1 \S+ L([0-9.]+)", g[i:], re.M)]
    return start[-1], changes, flush


# ------------------------------------------------------------------ G-code measurements
def on_plate(G, geom):
    return translate(geom, G["pos"][0], G["pos"][1])


def part_segs(S, n, tool=None, feature=None):
    """Layer n's extrusion segments that belong to the part (not tower, skirt, custom), optionally one filament / feature."""
    return [s for s in S["by_layer"][n] if s[1] not in NOT_PART and (tool is None or s[2] == tool) and (feature is None or s[1] == feature)]


def _lines(segs):
    return shapely.linestrings(np.array([s[3:7] for s in segs], float).reshape(-1, 2, 2))


def within(segs, region):
    """Per segment: it lies inside `region` (plate mm polygon)."""
    return shapely.covers(region, _lines(segs)) if segs else np.zeros(0, bool)


def touching(segs, region):
    """Per segment: it touches `region`."""
    return shapely.intersects(region, _lines(segs)) if segs else np.zeros(0, bool)


def _tv_segs(segs):
    return [(s[3], s[4], s[5], s[6], s[8], s[1], s[9]) for s in segs]   # toolpath_voids' (x0, y0, x1, y1, width, feature, start)


def letter_metrics(S, layer_nos, letters, png=None, title=""):
    """toolpath_voids.measure for any letter outlines (plate mm) over the layers `layer_nos` (the top layers of
    their tier, top last), rasterised at tv.PX with the G-code's line widths:
      visible       mm2 uncovered in >= tv.STACK_MIN of the layers, opened with a tv.OPEN_DISK disk (the Sharks metric)
      blobs         each visible blob: area, tag-free position, distance of its centre from the outline, the share of
                    it left uncovered by the top layer, and its kind:
                      "corner" centre within CORNER_BAND of the outline: the tip of a sharp outline corner the round
                               bead end does not reach (the letter's corner prints rounded; not a hole in the face)
                      "buried" the top layer covers it (a pocket in the layers under a closed top layer)
                      "face"   open in the top layer too: the junction void the recipe exists to remove
      top_interior  mm2 of the top layer uncovered inside a tv.INSET inset
      per layer     uncovered mm2, path starts, fill direction (deg, 90 = along Y) with the length share within
                    tv.ANGLE_TOL of it, and extrusion length by feature inside the outlines."""
    b = letters.bounds
    x0, y1 = b[0] - 1.0, b[3] + 1.0
    W, H = int((b[2] - b[0] + 2.0) / tv.PX), int((b[3] - b[1] + 2.0) / tv.PX)
    lmask = tv.poly_mask(letters, x0, y1, W, H)
    imask = tv.poly_mask(letters.buffer(-tv.INSET), x0, y1, W, H)
    near = letters.buffer(0.1)
    stack = np.zeros((H, W), int)
    per_layer, top_img, top_unc = [], None, None
    for n in layer_nos:
        segs = _tv_segs(S["by_layer"][n])
        last = n == layer_nos[-1]
        cov, img = tv.rasterize(segs, x0, y1, W, H, mask_only=not (last and png))
        unc = lmask & ~cov
        stack += unc
        starts = sum(1 for s in segs if s[6] and x0 <= s[0] <= x0 + W * tv.PX and y1 - H * tv.PX <= s[1] <= y1
                     and near.contains(Point(s[0], s[1])))
        ang, frac, tot = tv.fill_direction(segs, lmask, x0, y1, W, H)
        feats = {}
        for sx, sy, ex, ey, _, sf, _ in segs:
            px, py = int(((sx + ex) / 2 - x0) / tv.PX), int((y1 - (sy + ey) / 2) / tv.PX)
            if 0 <= px < W and 0 <= py < H and lmask[py, px]:
                feats[sf] = feats.get(sf, 0.0) + math.hypot(ex - sx, ey - sy)
        per_layer.append(dict(layer=n, uncovered=round(float(unc.sum()) * tv.PX ** 2, 3), starts=starts,
                              angle=None if ang is None else round(ang, 1), along=round(frac, 3), fill_mm=round(tot, 1),
                              feats={k: round(v, 1) for k, v in sorted(feats.items())}))
        if last:
            top_img, top_unc = img, unc
    vis = ndimage.binary_opening(stack >= tv.STACK_MIN, structure=tv.disk(tv.OPEN_DISK))
    lab, nblob = ndimage.label(vis)
    blobs = []
    for i in range(1, nblob + 1):
        ys, xs = np.where(lab == i)
        c = Point(x0 + (xs.mean() + 0.5) * tv.PX, y1 - (ys.mean() + 0.5) * tv.PX)
        edge, open_top = letters.boundary.distance(c), float(top_unc[ys, xs].mean())
        kind = "corner" if edge <= CORNER_BAND else "buried" if open_top < 0.5 else "face"
        blobs.append(dict(kind=kind, mm2=round(len(xs) * tv.PX ** 2, 4), x=round(c.x, 2), y=round(c.y, 2),
                          from_outline=round(edge, 2), open_in_top_layer=round(open_top, 2)))
    area = lambda kind: round(sum(q["mm2"] for q in blobs if q["kind"] == kind), 3)   # noqa: E731
    out = dict(layers=list(layer_nos), visible=round(float(vis.sum()) * tv.PX ** 2, 3), face=area("face"), buried=area("buried"),
               corner=area("corner"), blobs=blobs, top_interior=round(float((top_unc & imask).sum()) * tv.PX ** 2, 3),
               letter_area=round(float(lmask.sum()) * tv.PX ** 2, 1), starts_top=per_layer[-1]["starts"],
               angle_top=per_layer[-1]["angle"], along_top=per_layer[-1]["along"], per_layer=per_layer)
    if png:
        tv.poly_mask(letters, x0, y1, W, H, draw_outline=ImageDraw.Draw(top_img))
        arr = np.asarray(top_img).copy()
        arr[top_unc] = (255, 120, 0)
        arr[vis] = (255, 0, 0)
        im = Image.fromarray(arr)
        ImageDraw.Draw(im).text((6, 4), f"{title}  layer {layer_nos[-1]}  visible {out['visible']:.2f} mm2 (face {out['face']:.2f})  top interior "
                                        f"{out['top_interior']:.2f} mm2  starts {out['starts_top']}  fill {out['angle_top']} deg "
                                        f"({out['along_top'] * 100:.0f}% within {tv.ANGLE_TOL:.0f})", fill=(255, 255, 255))
        im.save(png)
    return out


def fill_spread(segs):
    """(dominant direction deg, length share within tv.ANGLE_TOL of it, mm) of a set of fill segments: rectilinear
    fill is near 1.0 in one direction; concentric fill follows the outline and spreads."""
    ang = [(math.atan2(s[6] - s[4], s[5] - s[3]), math.hypot(s[5] - s[3], s[6] - s[4])) for s in segs]
    ang = [(a, L) for a, L in ang if L > 1e-6]
    tot = sum(L for _, L in ang)
    if not tot:
        return None, 0.0, 0.0
    dom = math.degrees(math.atan2(sum(L * math.sin(2 * a) for a, L in ang), sum(L * math.cos(2 * a) for a, L in ang)) / 2) % 180
    off = lambda a: min((math.degrees(a) - dom) % 180, 180 - (math.degrees(a) - dom) % 180)   # noqa: E731
    return round(dom, 1), round(sum(L for a, L in ang if off(a) <= tv.ANGLE_TOL) / tot, 3), round(tot, 1)


def _length(segs):
    return sum(math.hypot(s[5] - s[3], s[6] - s[4]) for s in segs)


def path_stats(a, b):
    """How two sets of extrusion segments differ as drawn paths. Segments both sets hold (feature, filament, end
    points to 1e-3, either direction) are dropped; of what is left: n = the larger leftover count, `apart` = the
    Hausdorff distance between the two leftover path sets (0.0 when neither side has any, None when only one side
    has), the leftover lengths and E, and the whole length and E of `a`. From one run to the next the slicer
    splits a loop at another seam point or moves a coordinate by its last digit; that leaves leftovers that are
    the same paths (thousandths of a mm apart, same length, same E)."""
    def key(s):
        p, q = (round(s[3], 3), round(s[4], 3)), (round(s[5], 3), round(s[6], 3))
        return (s[1], s[2]) + (p + q if p <= q else q + p)
    ca, cb = {}, {}
    for segs, cnt in ((a, ca), (b, cb)):
        for s in segs:
            cnt[key(s)] = cnt.get(key(s), 0) + 1
    ra = [s for s in a if ca[key(s)] > cb.get(key(s), 0)]
    rb = [s for s in b if cb[key(s)] > ca.get(key(s), 0)]
    apart = None
    if ra and rb:
        apart = float(shapely.hausdorff_distance(shapely.multilinestrings(_lines(ra)), shapely.multilinestrings(_lines(rb))))
    elif not ra and not rb:
        apart = 0.0
    return dict(n=max(len(ra), len(rb)), apart=apart, left_a=_length(ra), left_b=_length(rb), e_a=sum(s[7] for s in ra),
                e_b=sum(s[7] for s in rb), len_a=_length(a), e_all=sum(s[7] for s in a))


def verdict(d, feature):
    """"same": the same drawn paths within PATH_TOL, same length and E (to the G-code's rounding per segment).
    "relinked": solid fill only; every differing path lies within RELINK_MAX of a differing path of the other
    slice, with the same length and E to 0.1 % of the feature (the same fill lines, joined at other ends: the
    slicer redraws a whole connected fill area when any part of its outline moves). Anything else: "different"."""
    if d["apart"] is None:
        return "different"
    dl, de = abs(d["left_a"] - d["left_b"]), abs(d["e_a"] - d["e_b"])
    if d["apart"] <= PATH_TOL and dl <= 0.02 + 1e-3 * d["n"] and de <= 1e-3 + 2e-5 * d["n"]:
        return "same"
    if feature == "Internal solid infill" and d["apart"] <= RELINK_MAX and dl <= 1e-3 * d["len_a"] and de <= 1e-3 * d["e_all"]:
        return "relinked"
    return "different"


def compare_outside(G, S, B, mods):
    """The proof that the modifiers changed nothing outside their own footprints (the gcode_features.py --baseline
    idea): the slice S against the slice B of the same file without the modifier parts. On every layer, per
    filament and feature, the part's beads that do not overlap the footprint of a modifier reaching that layer
    (centre line farther than BEAD / 2 + ZONE_PAD from it) must be the "same" paths; solid fill may be "relinked",
    and only on a layer a modifier reaches. Returns the segment count and the relinked rows."""
    grow, n, relinked = BEAD / 2 + ZONE_PAD, 0, []
    for layer in S["by_layer"]:
        fps = [on_plate(G, m["shape"]) for m in mods if layer in m["reach"]]
        zone = unary_union(fps).buffer(grow) if fps else None
        a, b = part_segs(S, layer), part_segs(B, layer)
        if zone is not None:
            a = [s for s, k in zip(a, touching(a, zone)) if not k]
            b = [s for s, k in zip(b, touching(b, zone)) if not k]
        n += len(a)
        for tool, feat in sorted({(s[2], s[1]) for s in a + b}):
            d = path_stats([s for s in a if (s[2], s[1]) == (tool, feat)], [s for s in b if (s[2], s[1]) == (tool, feat)])
            v = verdict(d, feat)
            assert v == "same" or (v == "relinked" and zone is not None), \
                f"layer {layer} filament {tool + 1} {feat}: the modifiers changed toolpaths outside their footprints: {d}"
            if v == "relinked":
                relinked.append(dict(layer=layer, filament=tool + 1, feature=feat, apart_mm=round(d["apart"], 3),
                                     differing_mm=round(d["left_a"], 1), of_mm=round(d["len_a"], 1),
                                     length_diff_mm=round(abs(d["left_a"] - d["left_b"]), 3)))
    return dict(segments=n, relinked=relinked)


def tower_brim(S):
    """(x0, y0, x1, y1) of the prime tower's layer-1 footprint, brim included, from the slice."""
    a = np.array([[s[3], s[4], s[5], s[6], s[8] / 2] for s in S["by_layer"][1] if s[1] == "Prime tower"])
    assert len(a), "no prime tower on layer 1"
    return (float(min((a[:, 0] - a[:, 4]).min(), (a[:, 2] - a[:, 4]).min())), float(min((a[:, 1] - a[:, 4]).min(), (a[:, 3] - a[:, 4]).min())),
            float(max((a[:, 0] + a[:, 4]).max(), (a[:, 2] + a[:, 4]).max())), float(max((a[:, 1] + a[:, 4]).max(), (a[:, 3] + a[:, 4]).max())))


def _cfg(g, key):
    m = re.search(rf"^; {key} = (.*)$", g, re.M)
    assert m, f"{key} missing from the G-code's settings block"
    return m.group(1)


def colour_plan(G):
    """{layer: {filament index: where on the plate that colour may print}} from the model's tiers."""
    base, navy, blue, back = (on_plate(G, G[k]) for k in ("base", "navy", "blue", "back"))
    plan = {}
    for n in range(1, G["n_layers"] + 1):
        if n <= EXPECT_LAYERS["inlay"]:
            plan[n] = {0: base.difference(back), 1: back}
        elif n <= EXPECT_LAYERS["base"]:
            plan[n] = {0: base}
        elif n <= EXPECT_LAYERS["blue"]:
            plan[n] = {1: navy, 2: blue}
        else:
            plan[n] = {1: navy}
    return plan


def check_gcode(G, mods, S, B, tower):
    """Every G-code proof on the slice S of the file (B = the baseline slice, the same file without the modifier
    parts). Asserts; returns the numbers for the report. The letter-void gate itself is applied in main()."""
    g, R = S["g"], {}
    # the slice is this file's: presets, colours, temperatures, filament map, layers
    assert S["rc"] == 0 and B["rc"] == 0
    assert S["zs"] == [round(G["first"] + i * G["layer"], 3) for i in range(G["n_layers"])], S["zs"]
    assert len(S["zs"]) == S["hdr"]["layers"] == EXPECT_LAYERS["navy"] == len(B["zs"])
    assert "X2D start gcode" in g, "not the X2D machine start G-code"
    assert (_cfg(g, "printer_settings_id"), _cfg(g, "print_settings_id")) == (MACHINE, PROCESS)
    assert _cfg(g, "filament_settings_id") == ";".join(f'"{FILAMENT}"' for _ in COLOURS)
    assert _cfg(g, "filament_colour") == ";".join(COLOURS) and _cfg(g, "filament_map") == ",".join(FILAMENT_MAP)
    assert _cfg(g, "curr_bed_type") == BED_TYPE and all(_cfg(g, k) == ",".join([BED_TEMP] * len(COLOURS)) for k in BED_KEYS)
    assert _cfg(g, "nozzle_temperature") == ",".join([NOZZLE_TEMP] * len(COLOURS)) and _cfg(g, "nozzle_diameter") == f"{NOZZLE},{NOZZLE}"
    assert (_cfg(g, "layer_height"), _cfg(g, "initial_layer_print_height")) == ("0.12", "0.2")
    assert (_cfg(g, "skirt_loops"), _cfg(g, "ironing_type"), _cfg(g, "wall_generator")) == ("2", "no ironing", "arachne")
    assert (float(_cfg(g, "wipe_tower_x")), float(_cfg(g, "wipe_tower_y"))) == tuple(tower)
    assert set(re.findall(r"^\s*M190 S(\d+)", g, re.M)) == {BED_TEMP}, "bed temperature commands"
    assert f"M104 S{NOZZLE_TEMP}" in g or f"M109 S{NOZZLE_TEMP}" in g, "nozzle temperature command"
    assert any(s[1] == "Skirt" for s in S["by_layer"][1]), "no skirt on layer 1"
    assert sorted(S["used"]) == [1, 2, 3] and all(v > 0 for v in S["used"].values()), S["used"]
    # each colour only on its own layers and inside its own outline
    plan = colour_plan(G)
    for n, want in plan.items():
        segs = part_segs(S, n)
        assert {s[2] for s in segs} == set(want), f"layer {n}: filaments {sorted({s[2] + 1 for s in segs})}, expected {sorted(t + 1 for t in want)}"
        for t, region in want.items():
            mine = [s for s in segs if s[2] == t]
            ok = within(mine, region.buffer(FOOT_PAD))
            assert ok.all(), f"layer {n}: {int((~ok).sum())} of {len(mine)} {PARTS[t][1]} paths leave its outline"
    R["colour_layers"] = {PARTS[t][1]: [n for n in plan if t in plan[n]] for t in range(len(PARTS))}
    # filament changes: every layer starts with the filament already loaded, one change per further colour
    start, changes, flush = tool_changes(g)
    now, per = int(start[1:]), {}
    for z, t in changes:
        per[z] = per.get(z, 0) + 1
    for n, want in plan.items():
        got, need = per.get(S["zs"][n - 1], 0), len(want) - (1 if now in want else 0)
        assert got == need, f"layer {n}: {got} filament changes, expected {need}"
        now = [int(t[1:]) for z, t in changes if z == S["zs"][n - 1]][-1] if got else now
    assert len(flush) == len(changes), (len(flush), len(changes))
    R["filament_changes"], R["first_filament"] = len(changes), int(start[1:]) + 1
    # the letter tops
    R["letters"] = {}
    for mod in (m for m in mods if m["letters"]):
        word, band, tool = on_plate(G, MultiPolygon(mod["letters"])), mod["layers"], mod["tool"]
        M = letter_metrics(S, band, word, f"{BUILD}/letters-{mod['key']}-L{band[-1]}.png", mod["name"].split(":")[0])
        M0 = letter_metrics(B, band, word, f"{BUILD}/letters-{mod['key']}-L{band[-1]}-baseline.png", f"baseline, no {mod['key']} modifier")
        for n in band:
            assert not touching(part_segs(S, n, feature="Inner wall"), word).any(), f"{mod['key']} layer {n}: a second wall inside the letters"
            assert touching(part_segs(S, n, tool, "Outer wall"), word).any(), f"{mod['key']} layer {n}: no outer wall"
            assert touching(part_segs(B, n, feature="Inner wall"), word).any(), f"{mod['key']} layer {n}: the baseline has one wall too, the check sees nothing"
        top = M["per_layer"][-1]
        assert "Top surface" in top["feats"] and "Internal solid infill" not in top["feats"], top
        assert all("Internal solid infill" in p["feats"] for p in M["per_layer"][:-1]), M["per_layer"]
        assert abs(M["angle_top"] - 90.0) <= 0.5 and M["along_top"] >= 0.99, f"{mod['key']}: top fill at {M['angle_top']} deg, {M['along_top']} of it"
        assert M["face"] == 0.0, f"{mod['key']}: {M['face']} mm2 of stacked voids open in the letter face: {M['blobs']}"
        assert M0["face"] > 0.0 or M0["visible"] > M["visible"], f"{mod['key']}: the baseline letters are no worse; does the modifier act?"
        R["letters"][mod["key"]] = dict(M, max_stem_lean_deg=mod["lean"],
                                        baseline={k: M0[k] for k in ("visible", "face", "buried", "corner", "top_interior", "starts_top", "angle_top", "along_top")},
                                        baseline_top_feats=M0["per_layer"][-1]["feats"])
    # the back text: concentric navy fill in layers 2-4 (rectilinear without the modifier), layer 1 untouched
    back, bmod = on_plate(G, G["back"]), next(m for m in mods if m["key"] == "back")
    R["back"] = {}
    for n in bmod["layers"]:
        fs, fb = (fill_spread([s for s, k in zip(q, within(q, back.buffer(FOOT_PAD))) if k])
                  for q in (part_segs(S, n, 1, "Internal solid infill"), part_segs(B, n, 1, "Internal solid infill")))
        assert fs[2] > 0 and fs[1] <= CONCENTRIC_MAX, f"back text layer {n}: fill is not concentric: {fs}"
        assert fb[2] > 0 and fb[1] >= RECTILINEAR_MIN, f"back text layer {n}: the baseline fill is not rectilinear, the check sees nothing: {fb}"
        R["back"][n] = dict(with_modifier=dict(main_direction=fs[0], share_along=fs[1], mm=fs[2]),
                            baseline=dict(main_direction=fb[0], share_along=fb[1], mm=fb[2]))
    # nothing changed outside the modifiers
    R["outside"] = compare_outside(G, S, B, mods)
    # what the CITY modifier changes in the white under the letters (reported, inside its reach): mm of path inside the outlines
    city = on_plate(G, MultiPolygon(G["city"]))
    inside = lambda q: round(float(shapely.length(shapely.intersection(_lines(q), city)).sum()), 1) if q else 0.0   # noqa: E731
    R["white_under_city_mm"] = {n: {name: {f: inside(part_segs(X, n, 0, f)) for f in ("Sparse infill", "Internal solid infill", "Top surface")}
                                    for name, X in (("with_modifier", S), ("baseline", B))}
                                for n in range(EXPECT_LAYERS["base"] - CITY_UNDER + 1, EXPECT_LAYERS["base"] + 1)}
    return R


def hms(sec):
    return f"{sec // 3600} h {sec % 3600 // 60:02d} min {sec % 60:02d} s"


def main():
    t0 = time.time()
    say = lambda *a: print(*a, flush=True)   # noqa: E731
    say(f"model: {rebuild_model()}")
    G = load_geometry()
    mods = modifiers(G)
    body = on_plate(G, G["base"])
    assemble(G)
    cand, sliced = f"{BUILD}/{STEM}.3mf", f"{BUILD}/{STEM}-sliced.3mf"
    # tower: the free spot nearest the bed centre for the brim this file really gets
    offsets = BRIM_OFFSETS
    for attempt in (1, 2):
        tower = tower_spot(body, offsets)
        author(G, mods, tower, cand)
        S = slice_3mf(cand, sliced)
        brim = tower_brim(S)
        measured = tuple(round(brim[i] - tower[i % 2], 2) for i in range(4))
        say(f"slice {attempt}: tower {tower}, brim offsets {measured} (assumed {offsets})")
        if max(abs(m - o) for m, o in zip(measured, offsets)) <= BRIM_TOL:
            break
        offsets = measured
    else:
        raise AssertionError(f"the tower brim keeps moving: {measured} vs {offsets}")
    clear = check_tower(tower, body, measured)
    outside = check_file(cand, "authored", G, mods, tower)
    cli(["--arrange", "0", "--export-3mf", "roundtrip.3mf", "--outputdir", ".", cand], "round trip")
    rt = check_file(f"{BUILD}/roundtrip.3mf", "round trip", G, mods, tower)
    assert all(abs(rt[k] - outside[k]) < 1e-3 for k in outside), (rt, outside)
    say("file checks passed: authored and CLI round trip")
    author(G, [], tower, f"{BUILD}/baseline.3mf")
    B = slice_3mf(f"{BUILD}/baseline.3mf", f"{BUILD}/baseline-sliced.3mf")
    R = check_gcode(G, mods, S, B, tower)
    with open(cand, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    report = dict(file=OUT, candidate=cand, bytes=os.path.getsize(cand), sha256=sha, object=OBJECT, plate=PLATE,
                  layers=len(S["zs"]), seconds=S["seconds"], time=hms(S["seconds"]),
                  grams={PARTS[i - 1][1]: v for i, v in sorted(S["used"].items())}, grams_total=round(sum(S["used"].values()), 2),
                  baseline_seconds=B["seconds"], filament_changes=R["filament_changes"], tower=list(tower),
                  tower_brim=[round(v, 2) for v in brim], tower_brim_to_tag_mm=clear[0], tower_brim_to_bed_edge_mm=clear[1],
                  modifiers=[dict(key=m["key"], name=m["name"], z=[round(m["z0"], 3), round(m["z1"], 3)], layers=m["layers"],
                                  reach=m["reach"], keys=m["keys"], footprint_mm2=round(m["shape"].area, 2),
                                  outside_body_mm3=round(outside[m["key"]], 4)) for m in mods],
                  gcode=R)
    specks = {k: [b for b in v["blobs"]] for k, v in R["letters"].items() if v["visible"] > 0}
    report["letter_void_gate"] = "0.00 reached" if not specks else ("accepted by ACCEPT_LETTER_SPECKS=1" if ACCEPT_LETTER_SPECKS else "NOT PASSED")
    with open(f"{BUILD}/report.json", "w") as f:
        json.dump(report, f, indent=1)
    say(f"{OBJECT}: {report['layers']} layers, {report['time']}, " + ", ".join(f"{k} {v} g" for k, v in report["grams"].items())
        + f", {report['filament_changes']} filament changes, tower {tower} (brim {clear[0]} mm from the tag, {clear[1]} mm from the bed edge), "
        f"{report['bytes']} bytes")
    for k, v in R["letters"].items():
        say(f"  {k}: top fill {v['angle_top']} deg ({v['along_top'] * 100:.0f}%), one wall, {v['starts_top']} starts, top interior "
            f"{v['top_interior']} mm2, stacked voids {v['visible']} mm2 = face {v['face']} + buried {v['buried']} + corner {v['corner']} "
            f"(baseline {v['baseline']['visible']}, face {v['baseline']['face']})")
    say(f"  outside the modifiers: {R['outside']['segments']} segments the same; solid fill relinked on "
        f"{[(r['layer'], r['filament']) for r in R['outside']['relinked']]} (layer, filament)")
    # the letter-void gate (see the module docstring)
    if specks:
        text = "; ".join(f"{k}: {R['letters'][k]['visible']} mm2 in {len(b)} specks ({', '.join(q['kind'] + ' ' + str(q['mm2']) for q in b)})"
                         for k, b in specks.items())
        assert ACCEPT_LETTER_SPECKS, (
            f"LETTER-VOID GATE: the recipe's required result is 0.00 mm2 of visible stacked voids; measured {text}. None is "
            f"open in the letter face (that assert passed). Everything else is proven and the checked candidate is {cand}; "
            "set ACCEPT_LETTER_SPECKS=1 to accept these specks and write the deliverable.")
        for k, b in specks.items():
            assert all(q["kind"] in ("corner", "buried") and q["mm2"] <= SPECK_MAX for q in b), f"{k}: specks beyond what the flag accepts: {b}"
        say(f"  letter-void gate: ACCEPTED by ACCEPT_LETTER_SPECKS=1: {text}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(cand, OUT)
    with open(OUT, "rb") as f:
        assert hashlib.sha256(f.read()).hexdigest() == sha
    say(f"wrote {OUT} ({time.time() - t0:.0f} s); report {BUILD}/report.json")
    return report


if __name__ == "__main__":
    main()
