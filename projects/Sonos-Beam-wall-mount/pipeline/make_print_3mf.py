#!/usr/bin/env python3
"""Bambu Studio print 3MF for the Sonos Beam wall mount: ONE project file, ONE plate, ONE object, the plate of
beam_plate.py lying as its STL has it (underside on the bed, wall flanges at the back, nothing rotated), centred on the
bed. Black PETG Basic, 0.6 nozzle, SOLID (4 walls, 100% infill), 0.25 mm layers, 2-loop skirt, no brim, no support.

    .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/make_print_3mf.py [--scratch DIR]

Writes beam-mount.3mf and beam-mount-3mf-report.json into the project folder, and only after a real slice passed every
check. Plumbing only: the STL is read, never touched, and no dimension is written here: sizes come from the STL,
positions from beam_plate.py and plate_concepts.py at run time. Run beam_plate.py first; a stale STL is refused.

The recipe is projects/Trash-can-gap-cover/pipeline/make_print_3mf.py's, on the helpers of
projects/Fishing-rod-holder/pipeline/make_print_3mf.py (imported, not copied): include-merging preset flattener,
bambu-studio --arrange 1 export, the item transform written here from the file's own geometry (the arranger turns
parts; it is not trusted), overrides into project_settings plus different_settings_to_system[0], filament pinned to
extruder 1, then a slice through projects/Sharks-nametag/pipeline/graft_slice.py (the CLI cannot slice its own export),
the whole run re-executed inside the memory-capped systemd scope (CLAUDE.md, heavy local jobs).

Why solid: the page's stress figures are for a solid section, the part holds a 2.9 kg speaker for years, and solid
makes the vault rule that every screw hole sits in 100% plastic true everywhere, with no modifier parts to keep inside
the body. sparse_infill_pattern is "zig-zag", Bambu's name for rectilinear ("monotonic" is refused as a process value
by Studio 02.08.02.61, "rectilinear" is no name at all: knowledge/learnings/nacs-wall-holder.md).

Why 0.25 mm layers: the plate top (10.0), the boss tops (12.5) and the flange tops (60.0) are whole layers, so the
bosses print 2.5 tall. At the stock 0.30 they would print 2.7 tall on a 9.9 plate.

What the slice proves, from the G-code itself: the settings; the three levels above; solid plastic in windows beside
each of the six screw holes, across both flange roots, in a gusset and in the plate (plastic per volume), and by the
filament the part takes against its volume; bridging only over the four wall-screw slots; a skirt, no brim, no
support; every toolpath on the bed; and no seam on the plate's front edge or ends. The file has not been opened in
Bambu Studio's GUI: that is still the ground truth.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
VAULT = os.path.dirname(os.path.dirname(PROJECT))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = load_module("rod_hook_3mf", f"{VAULT}/projects/Fishing-rod-holder/pipeline/make_print_3mf.py")   # also puts the Sharks-nametag pipeline on sys.path
from graft_slice import graft_slice  # noqa: E402

sys.path[:0] = [PROJECT, HERE]
import beam_mount as bm  # noqa: E402
import beam_plate as bp  # noqa: E402
import plate_concepts as pc  # noqa: E402

MACHINE = "Bambu Lab X2D 0.6 nozzle"
PROCESS = "0.30mm Standard @BBL X2D 0.6 nozzle"
FILAMENT = "Bambu PETG Basic @BBL X2D"
FILAMENT_COLOUR = "#000000"
PRINTER_NOTE = ("Printer read 2026-12-11 (scripts/x2d-status.py): the main nozzle is 0.6 mm hardened steel, set to standard flow, "
                "which is what this machine preset assumes. The AMS held only black PLA Basic: load black PETG Basic before printing.")

OBJECT = os.path.splitext(bp.STL)[0]       # the STL's stem and the object's name in Studio
OUT = "beam-mount.3mf"
REPORT = "beam-mount-3mf-report.json"
BED = 256.0
LAYER = bp.LAYER

SCALARS = {   # process scope, different_settings_to_system[0]
    "layer_height": f"{LAYER:g}",
    "initial_layer_print_height": f"{LAYER:g}",
    "curr_bed_type": "Textured PEI Plate",   # the CLI's default is Cool Plate
    "skirt_loops": "2",          # memory/feedback-keep-skirt.md, never 0
    "skirt_distance": "3",
    "skirt_height": "1",
    "brim_type": "outer_only",   # 5 mm: the first print (2026-12-13) had nothing holding the plate's ends down
    "brim_width": "5",
    "enable_support": "0",
    "seam_position": "back",     # +y of the bed is the wall face: against the wall, never seen
    "wall_loops": "4",
    "sparse_infill_density": "100%",
    "sparse_infill_pattern": "zig-zag",
    # the vault's PETG exception (knowledge/smooth-surfaces-x2d.md): no ironing, the full wall count on every top surface
    "ironing_type": "no ironing",
    "top_one_wall_type": "not apply",
}
SCOPE_MARK = "BEAM_MOUNT_3MF_IN_SCOPE"

# The plate's core (Brian 2026-12-13, "Fix this", recipe A on the page): the first print packed the whole plate solid
# and the nozzle ploughed one end rough. The object stays at 100%; ONE modifier part, wholly inside the body, sets
# the plate's core to CORE_DENSITY between solid skins, leaving solid plastic along every edge, round both speaker
# bolts and under the flanges and gussets (memory/feedback-no-large-solid-plates.md).
CORE_NAME = "MOD plate core: lighter fill"
CORE_FILE = "beam-plate-core.stl"
CORE_DENSITY = 0.40
CORE_KEYS = {"sparse_infill_density": f"{CORE_DENSITY:.0%}"}
CORE_SKIN = 1.5                  # mm of solid plate under and over the core: 6 layers
CORE_EDGE = 3.0                  # mm the core stays inside the plate's outline (the underside chamfer is 3)
CORE_CLEAR = 3.0                 # mm the core stays clear of the footprint of everything standing on the plate
CORE_FILL = (0.30, 0.48)         # plastic per volume a core window must read: 40% of the filament's 0.95
FILL_MAX = 1.05                  # a solid window over this is over-packed (the first build's check had no upper limit)
CORE_WINDOWS = ("middle of the plate", "left plate between flange and bolt", "right plate between flange and bolt")

FILL_MIN = 0.85                  # plastic per volume every window must reach: solid PETG reads about 0.95 (its flow ratio)
SOLID_MIN = 0.90                 # filament the part takes, over its volume at the filament's density
SEAM_BACK = 1.5                  # mm: a plate-outline seam counts as on the wall edge within this of it
ARC_STEP = 0.5                   # mm: G2/G3 arcs are read as chords no longer than this


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ------------------------------------------------------------------------------------------------------- the windows
def windows():
    """Plastic-per-volume windows (x0, y0, x1, y1, z0, z1) in the print frame, from the model's own constants: four
    beside each speaker-bolt slot, four beside each wall-screw slot, one across each flange root, one in each inner
    gusset, one in each strip of plate between flange and bolt, one in the middle of the plate. z0 and z1 are layer
    TOPS: a window holds the plastic from z0 - LAYER to z1."""
    gap = bm.GAP
    f, tip = pc.front(gap), gap - pc.GUSSET_BACK
    yb, xb = f - pc.y_hole(gap), bm.HOLE_SPACING / 2
    hw, hl = pc.BOLT_HOLE / 2, pc.BOLT_HOLE / 2 + pc.BOLT_SLOT       # the bolt slot's half width (y) and half length (x)
    csk = (pc.CSK_D - pc.BOLT_HOLE) / 2                              # the countersink's depth
    bz = (LAYER * (math.floor(csk / LAYER) + 3), pc.A_T - LAYER)     # above the countersink, below the plate top
    fy = (f - pc.FLANGE_T + 0.5, f - 0.5)                            # inside the flange, front to back
    zs, sh, sl = pc.A_T + pc.A_SLOT_UP, pc.SLOT_H / 2, pc.A_SLOT_L / 2
    g_in, g_out = pc.GUSSET_X[0][1] + 3.0, pc.GUSSET_X[1][0] - 3.0   # between the two gussets of a flange
    pz = (4 * LAYER, pc.A_T - 4 * LAYER)
    win = {}

    def put(name, xa, xb_, y0, y1, z0, z1):
        win[name] = (min(xa, xb_), y0, max(xa, xb_), y1, z0, z1)

    for sx, side in ((-1, "left"), (1, "right")):
        x = sx * xb
        put(f"{side} speaker bolt/front of the slot", x - 4, x + 4, yb - hw - 5.75, yb - hw - 0.75, *bz)
        put(f"{side} speaker bolt/wall side of the slot", x - 4, x + 4, yb + hw + 0.75, yb + hw + 5.75, *bz)
        for d, end in ((-1, "left"), (1, "right")):
            put(f"{side} speaker bolt/past the slot's {end} end", x + d * (hl + 0.75), x + d * (hl + 5.75), yb - 3, yb + 3, *bz)
        for xs in pc.A_SLOT_X:
            x, tag = sx * xs, f"{side} flange, wall screw at {xs:g}"
            put(f"{tag}/under the slot", x - 4, x + 4, *fy, zs - sh - 5.75, zs - sh - 0.75)
            put(f"{tag}/over the slot", x - 4, x + 4, *fy, zs + sh + 1.0, zs + sh + 6.0)
            for d, end in ((-1, "left"), (1, "right")):
                put(f"{tag}/past the slot's {end} end", x + d * (sl + 0.75), x + d * (sl + 4.75), *fy, zs - 2.5, zs + 2.5)
        put(f"{side} flange root, across the plate top", sx * g_in, sx * g_out, *fy, pc.A_T - 3.0, pc.A_T + 6.0)
        a, b = pc.GUSSET_X[0]
        put(f"{side} inner gusset", sx * (a + 0.75), sx * (b - 0.75), f - pc.FLANGE_T - 14.0, f - pc.FLANGE_T - 4.0, pc.A_T + 1.0, pc.A_T + 12.0)
        put(f"{side} plate between flange and bolt", sx * g_in, sx * g_out, f - (pc.y_hole(gap) - 15.0), f - (tip + 4.0), *pz)
    put("middle of the plate", -15.0, 15.0, 12.0, f - (pc.neck(gap) + 12.0), *pz)
    return win


def check_stl(mesh, win, cad):
    """The STL on disk is the one beam_plate.py last wrote from today's numbers, every screw hole is open on its axis,
    and every window is wholly in plastic."""
    numbers = {"socket_spacing_mm": bm.HOLE_SPACING, "socket_from_rear_face_mm": bm.HOLE_FROM_REAR, "feet_to_socket_rim_mm": bm.FOOT_STANDOFF,
               "hdmi_plug_mm": bm.PLUG_LEN}
    stale = {k: (cad["speaker_numbers"][k], v) for k, v in numbers.items() if cad["speaker_numbers"][k] != v}
    assert not stale, f"{bp.CAD} was written from other speaker numbers {stale}: run beam_plate.py again"
    assert np.allclose(mesh.extents, cad["size_mm"], atol=1e-2) and abs(mesh.volume / 1000 - cad["volume_cm3"]) < 0.06 \
        and len(mesh.faces) == cad["triangles"], f"{bp.STL} is not the mesh {bp.CAD} describes: run beam_plate.py again"
    bp.print_checks(mesh)
    f, zs = pc.front(bm.GAP), pc.A_T + pc.A_SLOT_UP
    axes = [(sx * bm.HOLE_SPACING / 2 + dx, f - pc.y_hole(bm.GAP), z) for sx in (-1, 1) for dx in (-pc.BOLT_SLOT, 0.0, pc.BOLT_SLOT)
            for z in (0.3, pc.A_T / 2, pc.A_T + bm.FOOT_STANDOFF - 0.3)]
    axes += [(sx * x, y, zs) for sx in (-1, 1) for x in pc.A_SLOT_X for y in (f - pc.FLANGE_T + 0.5, f - 0.5)]
    assert not mesh.contains(axes).any(), f"{bp.STL}: a screw hole is blocked on its axis"
    for name, w in win.items():
        assert w[0] < w[2] and w[1] < w[3] and w[4] < w[5], f"window {name} is empty: {w}"
        grid = np.array([(x, y, z) for x in np.linspace(w[0], w[2], 5) for y in np.linspace(w[1], w[3], 5)
                         for z in np.linspace(w[4] - LAYER + 0.01, w[5] - 0.01, 7)])
        assert mesh.contains(grid).all(), f"window {name} {w} is not wholly in plastic in {bp.STL}"


# ---------------------------------------------------------------------------------------------------------- the core
def core_mesh(mesh):
    """The core modifier in the STL's frame, from the STL itself: the plate's outline at mid height, CORE_EDGE inside
    it, less everything that stands on the plate grown by CORE_CLEAR; from CORE_SKIN above the bed to CORE_SKIN under
    the plate top. Proven inside the body by sampling."""
    from fillcore_mod import extrude, geoms, section_polys
    from shapely.ops import unary_union
    plate = unary_union(section_polys(mesh, pc.A_T / 2))
    above = unary_union(section_polys(mesh, pc.A_T + 0.75))
    core = plate.buffer(-CORE_EDGE).difference(above.buffer(CORE_CLEAR)).buffer(-0.5).buffer(0.5).simplify(0.05)
    z0, z1 = CORE_SKIN, pc.A_T - CORE_SKIN
    assert abs(z0 / LAYER - round(z0 / LAYER)) < 1e-9 and abs(z1 / LAYER - round(z1 / LAYER)) < 1e-9, "the core's faces are not on layer tops"
    m = extrude(core, z0, z1)
    pts = []
    for g in geoms(core.buffer(-0.02)):
        ring = [g.exterior] + list(g.interiors)
        xy = [r.interpolate(d).coords[0] for r in ring for d in np.arange(0, r.length, 0.5)]
        x0, y0, x1, y1 = g.bounds
        import shapely
        gx, gy = np.meshgrid(np.arange(x0, x1, 2.0), np.arange(y0, y1, 2.0))
        inside = shapely.contains_xy(g, gx.ravel(), gy.ravel())
        xy += list(zip(gx.ravel()[inside], gy.ravel()[inside]))
        pts += [(x, y, z) for x, y in xy for z in (z0 + 0.01, pc.A_CH_UNDER, pc.A_T / 2, z1 - 0.01)]
    pts = np.array(pts)
    outside = int((~mesh.contains(pts)).sum())
    assert outside == 0, f"the core modifier leaves the body at {outside} of {len(pts)} sample points"
    return m, {"area_mm2": round(core.area, 1), "plate_area_mm2": round(plate.area, 1), "z_mm": [z0, z1], "volume_cm3": round(core.area * (z1 - z0) / 1000, 1),
               "pieces": len(geoms(core)), "inside_body_samples": len(pts), "samples_outside": outside}


def add_core(path, mesh, d):
    """One modifier part on the object, stored centred the way the CLI stores parts (the rod holder's add_screw_pads)."""
    from fillcore_mod import centered, inject_modifier, next_object_id, object_pos
    core, info = core_mesh(mesh)
    core.export(f"{d}/{CORE_FILE}")
    entries = R.read_all(path)
    files = {i.filename: data for i, data in entries}
    model3d = files["3D/3dmodel.model"].decode()
    objfiles = {n: files[n].decode() for n in files if n.startswith("3D/Objects/")}
    settings = files["Metadata/model_settings.config"].decode()
    oid = R.object_names(settings)[OBJECT]
    block = re.search(rf'<object id="{oid}">.*?</object>', settings, re.S).group(0)
    comp = re.search(rf'<object id="{oid}" [^>]*>\s*<components>\s*<component p:path="([^"]+)" objectid="(\d+)"', model3d, re.S)
    body = re.search(rf'<object id="{comp.group(2)}"[^>]*>(.*?)</object>', objfiles[comp.group(1).lstrip("/")], re.S).group(1)
    vtx = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), dtype=float)
    stored_c = (vtx.min(axis=0) + vtx.max(axis=0)) / 2
    stl_c = (mesh.bounds[0] + mesh.bounds[1]) / 2
    pos = object_pos(model3d, oid, stl_c - stored_c)
    mesh_c, mc = centered(core)
    pid = next_object_id(model3d, objfiles)
    new_block, model3d = inject_modifier(block, model3d, objfiles, oid, pid, CORE_NAME, CORE_FILE, mesh_c, mc, pos, CORE_KEYS)
    settings = settings.replace(block, new_block)
    replace = {n: val.encode() for n, val in objfiles.items()}
    replace["3D/3dmodel.model"] = model3d.encode()
    replace["Metadata/model_settings.config"] = settings.encode()
    R.write_all(path, entries, replace)
    return info


# ---------------------------------------------------------------------------------------------------------- the build
def write_presets(d):
    process = R.flatten("process", PROCESS)
    process.update(SCALARS)
    filament = R.flatten("filament", FILAMENT)
    for fn, preset in (("machine.json", R.flatten("machine", MACHINE)), ("process.json", process), ("filament.json", filament)):
        with open(f"{d}/{fn}", "w") as f:
            json.dump(preset, f)
    return float(filament["filament_density"][0])


def author(src, dst):
    """Place the object (identity rotation, floor on z 0, centred on the bed), name it, apply the overrides, pin the
    filament to extruder 1 and colour it black."""
    entries = R.read_all(src)
    files = {i.filename: data for i, data in entries}
    model = files["3D/3dmodel.model"].decode()
    msc = files["Metadata/model_settings.config"].decode()
    names = R.object_names(msc)
    assert set(names) == {f"{OBJECT}.stl"}, f"objects in the export: {sorted(names)}"
    lo, hi = R.object_bounds(files)[names[f"{OBJECT}.stl"]]
    move = 'transform="1 0 0 0 1 0 0 0 1 %.9g %.9g %.9g"' % (BED / 2 - (lo[0] + hi[0]) / 2, BED / 2 - (lo[1] + hi[1]) / 2, -lo[2])
    model, moved = re.subn(r'(<item [^>]*?)transform="[^"]*"', lambda m: m.group(1) + move, model)
    assert moved == 1, moved

    msc = msc.replace('key="filament_map_mode" value="Auto For Flush"', 'key="filament_map_mode" value="Manual"')
    msc = msc.replace(f'key="name" value="{OBJECT}.stl"', f'key="name" value="{OBJECT}"')

    cfg = json.loads(files["Metadata/project_settings.config"])
    cfg.update(SCALARS)
    # any key changed in a project 3MF must be listed here or Studio's GUI resets it on open: [0] process, [1] filament, [2] machine
    assert len(cfg["filament_settings_id"]) == 1, cfg["filament_settings_id"]
    diff = cfg.get("different_settings_to_system") or []
    diff += [""] * (3 - len(diff))
    diff[0] = ";".join(sorted(set(x for x in diff[0].split(";") if x) | set(SCALARS)))
    cfg["different_settings_to_system"] = diff
    cfg["filament_map_mode"], cfg["filament_map"], cfg["filament_nozzle_map"] = "Manual", ["1"], ["1"]
    cfg["filament_colour"] = cfg["filament_multi_colour"] = [FILAMENT_COLOUR]
    R.write_all(dst, entries, {"3D/3dmodel.model": model.encode(), "Metadata/model_settings.config": msc.encode(),
                               "Metadata/project_settings.config": json.dumps(cfg, indent=4).encode()})


def check(path, mesh):
    """Re-open the 3MF: presets, overrides, different_settings_to_system, one named object on one plate on filament 1,
    unrotated, on z 0, centred, inside the bed, and its mesh is the STL's, moved. Returns the STL origin's bed position
    and the placement report."""
    files = dict((i.filename, d) for i, d in R.read_all(path))
    cfg = json.loads(files["Metadata/project_settings.config"])
    for k, v in SCALARS.items():
        assert cfg[k] == v, f"{k} did not stick: {cfg[k]}"
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 3 and set(SCALARS) <= set(diff[0].split(";")), f"different_settings_to_system: {diff}"
    assert (cfg["printer_settings_id"], cfg["print_settings_id"], cfg["filament_settings_id"]) == (MACHINE, PROCESS, [FILAMENT]), \
        (cfg["printer_settings_id"], cfg["print_settings_id"], cfg["filament_settings_id"])
    assert cfg["nozzle_diameter"][0] == "0.6", cfg["nozzle_diameter"]
    assert (cfg["filament_map_mode"], cfg["filament_map"], cfg["filament_nozzle_map"]) == ("Manual", ["1"], ["1"]), "not pinned to extruder 1"
    assert cfg["filament_colour"] == [FILAMENT_COLOUR] and cfg["filament_multi_colour"] == [FILAMENT_COLOUR], \
        (cfg["filament_colour"], cfg["filament_multi_colour"])

    msc = files["Metadata/model_settings.config"].decode()
    names = R.object_names(msc)
    assert set(names) == {OBJECT}, f"object names {sorted(names)}"
    plates = R.plate_members(msc)
    assert len(plates) == 1 and plates[0][1] == [names[OBJECT]], f"plates {plates}, objects {names}"
    assert 'key="filament_map_mode" value="Manual"' in msc, "plate filament map mode"
    assert re.findall(r'<metadata key="extruder" value="(\d+)"/>', msc) == ["1"], "the object is not on filament 1"

    R.object_bounds(files)       # asserts no component is rotated
    (tr, parts), = R.components(files).values()
    t = R.matrix(tr)
    assert np.allclose(t[:3, :3], np.eye(3)), f"the object is rotated in the 3MF: {tr}"
    (_, lo, hi), (_, clo, chi) = R.world_components(files)[names[OBJECT]]
    assert len(parts) == 2, f"{len(parts)} components"
    mods = re.findall(r'<part [^>]*subtype="modifier_part".*?</part>', msc, re.S)
    assert len(mods) == 1 and f'value="{CORE_NAME}"' in mods[0], f"{len(mods)} modifier parts"
    for k, v in CORE_KEYS.items():
        assert f'<metadata key="{k}" value="{v}"/>' in mods[0].split("<mesh_stat")[0], f"the core modifier lost {k}"
    assert (clo >= lo + [CORE_EDGE - 0.01, CORE_EDGE - 0.01, CORE_SKIN - 0.01]).all() and (chi[:2] <= hi[:2] - CORE_EDGE + 0.01).all() \
        and abs(clo[2] - CORE_SKIN) < 0.01 and abs(chi[2] - (pc.A_T - CORE_SKIN)) < 0.01, f"the core modifier sits at {clo} {chi}, the body at {lo} {hi}"
    slo, shi = mesh.bounds
    assert np.allclose(t[:3, 3] + slo, lo, atol=2e-3) and np.allclose(t[:3, 3] + shi, hi, atol=2e-3), \
        f"the item transform does not carry {bp.STL} onto the mesh in the file: {t[:3, 3] + slo} {lo}"
    assert abs(lo[2]) < 0.01 and abs(hi[2] - shi[2]) < 0.01, f"z {lo[2]:.3f}..{hi[2]:.3f}, the STL is {shi[2]:.3f} tall"
    assert abs((lo[0] + hi[0]) / 2 - BED / 2) < 0.01 and abs((lo[1] + hi[1]) / 2 - BED / 2) < 0.01, f"centred on {(lo + hi) / 2}"
    assert lo[0] >= 0 and lo[1] >= 0 and hi[0] <= BED and hi[1] <= BED, f"the part leaves the bed: {lo} {hi}"
    r2 = lambda v: [round(float(x), 2) for x in v]
    return t[:3, 3], {"min_mm": r2(lo), "max_mm": r2(hi), "stl_origin_on_bed_mm": r2(t[:3, 3]),
                      "bed_margin_mm": {"left": round(float(lo[0]), 2), "front": round(float(lo[1]), 2),
                                        "right": round(float(BED - hi[0]), 2), "back": round(float(BED - hi[1]), 2)}}


# ------------------------------------------------------------------------------------------------------------- G-code
def read_moves(gcode):
    """Every extruding xy move of the print, one row each: x0, y0, x1, y1, E (mm of filament), layer z, feature index,
    run index. G2/G3 arcs are cut into chords of at most ARC_STEP, their E shared out: an arc taken as ONE chord puts
    the plastic of a wall that goes round a slot's end across the hole instead (it read 0.73 solid there). A run is a
    chain of extruding moves with no travel in between: one wall loop, one stretch of infill. Returns the feature
    names and the rows."""
    feats, rows = [], []
    feat, fid, x, y, z, run, chained = "", -1, 0.0, 0.0, 0.0, 0, False
    num = lambda letter, line: re.search(rf" {letter}([-0-9.]+)", line)
    for line in gcode.splitlines():
        if line.startswith("; FEATURE:"):
            feat = line.split(":", 1)[1].strip()
            if feat not in feats:
                feats.append(feat)
            fid = feats.index(feat)
        elif line.startswith("; Z_HEIGHT:"):
            z = float(line.split(":")[1])
        elif line[:3] in ("G0 ", "G1 ", "G2 ", "G3 "):
            mx, my, me = num("X", line), num("Y", line), num("E", line)
            nx, ny = (float(mx.group(1)) if mx else x), (float(my.group(1)) if my else y)
            if mx or my:
                if feat and me and float(me.group(1)) > 0:
                    if not chained:
                        run += 1
                    chained = True
                    pts = [(x, y), (nx, ny)]
                    if line[1] in "23":
                        mi, mj = num("I", line), num("J", line)
                        ci, cj = (float(mi.group(1)) if mi else 0.0), (float(mj.group(1)) if mj else 0.0)
                        cx, cy, rad = x + ci, y + cj, math.hypot(ci, cj)
                        a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                        turn = -1 if line[1] == "2" else 1                       # G2 runs clockwise
                        sweep = (turn * (a1 - a0)) % (2 * math.pi) or 2 * math.pi
                        n = max(1, math.ceil(sweep * rad / ARC_STEP))
                        pts = [(cx + rad * math.cos(a0 + turn * sweep * i / n), cy + rad * math.sin(a0 + turn * sweep * i / n)) for i in range(n)]
                        pts.append((nx, ny))
                    e = float(me.group(1)) / (len(pts) - 1)
                    rows.extend((a[0], a[1], b[0], b[1], e, z, fid, run) for a, b in zip(pts, pts[1:]))
                else:
                    chained = False
            x, y = nx, ny
    return feats, np.array(rows)


def plastic_density(rows, windows):
    """Plastic per volume (mm3 of filament per mm3 of window) in each bed-frame window (x0, y0, x1, y1, z0, z1), over
    the layers whose top lies in z0..z1: every move is clipped to the window and its E split by the clipped fraction
    (a midpoint test fails on long solid lines: knowledge/learnings/nacs-wall-holder.md)."""
    area = math.pi * (1.75 / 2) ** 2
    lo_x, hi_x = np.minimum(rows[:, 0], rows[:, 2]), np.maximum(rows[:, 0], rows[:, 2])
    lo_y, hi_y = np.minimum(rows[:, 1], rows[:, 3]), np.maximum(rows[:, 1], rows[:, 3])
    fill, layers = {}, {}
    for k, w in windows.items():
        level = (rows[:, 5] >= w[4] - 1e-6) & (rows[:, 5] <= w[5] + 1e-6)
        n = len(np.unique(rows[level, 5]))
        assert n, f"window {k} has no layers"
        near = level & (hi_x >= w[0]) & (lo_x <= w[2]) & (hi_y >= w[1]) & (lo_y <= w[3])
        used = sum(r[4] * R.clip_fraction(r[0], r[1], r[2], r[3], w) for r in rows[near])
        fill[k] = round(float(used * area / ((w[2] - w[0]) * (w[3] - w[1]) * LAYER * n)), 3)
        layers[k] = n
    return fill, layers


def slice_check(path, tmp, mesh, origin, win, density):
    """A real slice of the plate through graft_slice, and everything read back from it."""
    out = f"{tmp}/sliced.3mf"
    res = graft_slice(path, out, plate=1)
    log = open(res["log"]).read() if res.get("log") and os.path.exists(res["log"]) else ""
    assert res.get("rc") == 0 and os.path.exists(out) and res.get("gcode"), f"slice failed rc={res.get('rc')}\n{log[-3000:]}"
    assert res["instances_added"] == 0, res["instances_added"]
    zs = zipfile.ZipFile(out)
    info = zs.read("Metadata/slice_info.config").decode()
    grab = lambda k: re.search(rf'key="{k}" value="([^"]*)"', info).group(1)
    assert re.findall(r'<filament id="(\d+)"[^>]*/>', info) == ["1"], "expected filament 1 only"
    seconds, grams = int(grab("prediction")), float(grab("weight"))
    warnings = re.findall(r"<warning [^>]*/>", info) + sorted({l.strip() for l in log.splitlines() if re.search(r"warn|floating|cantilever|unstable|collapse", l, re.I)})

    gcode = zs.read(res["gcode"]).decode(errors="replace")
    assert "X2D start gcode" in gcode, "the X2D start G-code is missing: the machine include templates did not merge"
    assert re.search(r"^; filament_map = 1$", gcode, re.M), "the G-code does not print from extruder 1"
    assert re.search(r"^; nozzle_diameter = 0\.6(,0\.6)*$", gcode, re.M), "nozzle_diameter is not 0.6 in the G-code"
    for k, v in SCALARS.items():
        assert re.search(rf"^; {k} = {re.escape(v)}$", gcode, re.M), f"{k} = {v} is not in the sliced G-code"
    feature_mm, xy, z_top, first = R.gcode_stats(gcode)
    assert "Brim" in feature_mm and "Skirt" in feature_mm and not any("upport" in f for f in feature_mm), f"expected a skirt, a brim, no support: {feature_mm}"
    sk = np.array([s[:4] for s in first if s[4] == "Skirt"]).reshape(-1, 2)
    skirt = [round(float(v), 2) for v in (*sk.min(axis=0), *sk.max(axis=0))]
    assert min(skirt[0], skirt[1]) >= 0 and max(skirt[2], skirt[3]) <= BED, f"the skirt leaves the bed: {skirt}"
    assert xy[0] >= 0 and xy[1] >= 0 and xy[2] <= BED and xy[3] <= BED, f"toolpaths leave the bed: {xy}"
    top = float(mesh.bounds[1][2])
    assert abs(z_top - top) < 1e-6 and res["layers"] == round(top / LAYER), f"sliced top z {z_top}, {res['layers']} layers; the part is {top} tall"

    feats, rows = read_moves(gcode)
    z, fid, e = rows[:, 5], rows[:, 6].astype(int), rows[:, 4]
    name = np.array(feats)

    # the model's levels are layer tops: the highest plastic over the open plate and over each boss is exactly on them
    f = pc.front(bm.GAP)
    yb, xb = f - pc.y_hole(bm.GAP), bm.HOLE_SPACING / 2
    spots = {"plate top": (win["middle of the plate"][:4], pc.A_T),
             "left boss top": ((-xb - 1.5, yb + 4.5, -xb + 1.5, yb + 7.5), pc.A_T + bm.FOOT_STANDOFF),
             "right boss top": ((xb - 1.5, yb + 4.5, xb + 1.5, yb + 7.5), pc.A_T + bm.FOOT_STANDOFF)}
    levels = {"flange tops": {"model_z": top, "printed_z": z_top}}
    for what, (w, lv) in spots.items():
        w = (w[0] + origin[0], w[1] + origin[1], w[2] + origin[0], w[3] + origin[1])
        box = (np.maximum(rows[:, 0], rows[:, 2]) >= w[0]) & (np.minimum(rows[:, 0], rows[:, 2]) <= w[2]) & \
              (np.maximum(rows[:, 1], rows[:, 3]) >= w[1]) & (np.minimum(rows[:, 1], rows[:, 3]) <= w[3])
        hit = [r[5] for r in rows[box] if R.clip_fraction(r[0], r[1], r[2], r[3], w) > 0]
        assert hit and abs(max(hit) - lv) < 1e-6, f"the {what} prints at z {max(hit) if hit else None}, the model has it at {lv:g}"
        levels[what] = {"model_z": lv, "printed_z": float(max(hit))}

    # solid everywhere it is asked for
    assert re.search(r"^; use_relative_e_distances = 1$", gcode, re.M), "E is not relative, the per-move E sums are meaningless"
    bed_win = {k: (w[0] + origin[0], w[1] + origin[1], w[2] + origin[0], w[3] + origin[1], w[4], w[5]) for k, w in win.items()}
    # solid where it is asked for and not over-packed; the core windows light in the core and solid in both skins
    core_win, skin_win = {}, {}
    for k in CORE_WINDOWS:
        w = bed_win.pop(k)
        core_win[k] = (*w[:4], CORE_SKIN + LAYER, pc.A_T - CORE_SKIN)
        skin_win[f"{k}/bottom skin"] = (*w[:4], 2 * LAYER, CORE_SKIN)
        skin_win[f"{k}/top skin"] = (*w[:4], pc.A_T - CORE_SKIN + LAYER, pc.A_T - LAYER)
    bed_win.update(skin_win)
    fill, n_layers = plastic_density(rows, bed_win)
    thin = {k: v for k, v in fill.items() if v < FILL_MIN}
    assert not thin, f"not solid (under {FILL_MIN} plastic per volume): {thin}"
    packed = {k: v for k, v in fill.items() if v > FILL_MAX}
    assert not packed, f"over-packed (over {FILL_MAX} plastic per volume): {packed}"
    core_fill, core_layers = plastic_density(rows, core_win)
    off = {k: v for k, v in core_fill.items() if not CORE_FILL[0] <= v <= CORE_FILL[1]}
    assert not off and set(core_layers.values()) == {round((pc.A_T - 2 * CORE_SKIN) / LAYER)}, f"the core is not at {CORE_DENSITY:.0%}: {core_fill} over {core_layers} layers"
    solid = grams / (mesh.volume / 1000 * density)
    assert 0.6 <= solid <= SOLID_MIN, f"the part takes {grams} g, {solid:.2f} of its volume at {density} g/cm3: the core is not lighter"

    # bridging only over the four wall-screw slots
    slot_top = pc.A_T + pc.A_SLOT_UP + pc.SLOT_H / 2
    bridge = np.array([bool(re.search(r"bridge", n, re.I)) for n in name])[fid]
    bridge_z = {float(v): round(float(e[bridge & (z == v)].sum()), 2) for v in np.unique(z[bridge])}
    stray = {k: v for k, v in bridge_z.items() if not slot_top <= k <= slot_top + 2 * LAYER + 1e-6}
    assert bridge_z and not stray, f"bridging away from the wall-screw slot ceilings (z {slot_top:g}): {stray or bridge_z}"
    span = rows[bridge]
    long_ = float(np.hypot(span[:, 2] - span[:, 0], span[:, 3] - span[:, 1]).max())
    assert long_ <= pc.A_SLOT_L + 2.0, f"a {long_:.1f} mm bridge line: the slots are {pc.A_SLOT_L:g} long"

    # no seam on the plate's front edge or ends: every outer-wall loop of the plate starts on the wall edge or inside a bolt slot
    band = (z > pc.A_CH_UNDER + LAYER) & (z < pc.A_T - pc.A_CH_TOP) & (fid == feats.index("Outer wall"))
    starts, seen = [], set()
    for row in rows[band]:
        key = (row[5], row[7])
        if key not in seen:
            seen.add(key)
            starts.append((row[0] - origin[0], row[1] - origin[1]))
    starts = np.array(starts)
    on_wall = starts[:, 1] >= f - SEAM_BACK
    in_slot = (np.abs(np.abs(starts[:, 0]) - xb) <= pc.BOLT_HOLE / 2 + pc.BOLT_SLOT + 1.0) & (np.abs(starts[:, 1] - yb) <= pc.BOLT_HOLE / 2 + 1.0)
    assert (on_wall | in_slot).all(), f"an outer-wall loop of the plate starts away from the wall edge: {starts[~(on_wall | in_slot)][:5]}"

    return {"rc": res["rc"], "time": R.hhmm(seconds), "seconds": seconds, "gcode_estimate": res["time"], "grams": round(grams, 1),
            "filament_density_g_cm3": density, "solid_fraction_by_weight": round(solid, 3), "layers": res["layers"], "top_z": z_top,
            "levels": levels, "plastic_per_volume": fill, "plastic_per_volume_min": min(fill.values()), "plastic_per_volume_max": max(fill.values()),
            "window_layers": n_layers, "core_plastic_per_volume": core_fill, "core_layers": core_layers,
            "bridge_mm_by_z": bridge_z, "longest_bridge_line_mm": round(long_, 1),
            "plate_outline_seams": {"loops": len(starts), "on_the_wall_edge": int(on_wall.sum()), "inside_a_bolt_slot": int((in_slot & ~on_wall).sum())},
            "toolpath_xy_mm": xy, "skirt_xy_mm": skirt,
            "skirt_margin_mm": {"left": skirt[0], "front": skirt[1], "right": round(BED - skirt[2], 2), "back": round(BED - skirt[3], 2)},
            "feature_mm": feature_mm, "slicer_warnings": warnings, "slice_log": res["log"]}


# -------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scratch", default=None, help="work dir for presets, the raw export and the slice (default: a fresh temp dir)")
    args = ap.parse_args()

    os.environ["PATH"] = f"{os.path.expanduser('~/.local/bin')}:{os.environ.get('PATH', '')}"   # bambu-studio is called by name
    if SCOPE_MARK not in os.environ and shutil.which("systemd-run"):
        probe = subprocess.run(R.SCOPE + ["true"], capture_output=True, text=True)
        if probe.returncode == 0:
            os.environ[SCOPE_MARK] = "1"
            os.execvp(R.SCOPE[0], R.SCOPE + [sys.executable] + sys.argv)
        print(f"warning: systemd-run scope unavailable ({probe.stderr.strip()}); slicing without a memory cap", file=sys.stderr)

    scratch = os.path.abspath(args.scratch) if args.scratch else tempfile.mkdtemp(prefix="beam-mount-3mf-")
    os.makedirs(scratch, exist_ok=True)
    stl = f"{PROJECT}/{bp.STL}"
    mesh = trimesh.load(stl)
    with open(f"{PROJECT}/{bp.CAD}") as f:
        cad = json.load(f)
    win = windows()
    check_stl(mesh, win, cad)

    density = write_presets(scratch)
    shutil.copy(stl, f"{scratch}/{OBJECT}.stl")
    if os.path.exists(f"{scratch}/raw.3mf"):
        os.remove(f"{scratch}/raw.3mf")
    # --export-3mf must be a bare filename; --arrange 1 makes the CLI write the plate block, its transform is rewritten in author()
    cmd = ["bambu-studio", "--arrange", "1", "--load-settings", "machine.json;process.json", "--load-filaments", "filament.json",
           "--export-3mf", "raw.3mf", "--outputdir", ".", f"{OBJECT}.stl"]
    r = subprocess.run(cmd, cwd=scratch, capture_output=True, text=True, timeout=600)
    assert os.path.exists(f"{scratch}/raw.3mf"), f"CLI export failed rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    built = f"{scratch}/{OUT}"
    author(f"{scratch}/raw.3mf", built)
    core = add_core(built, mesh, scratch)
    origin, placement = check(built, mesh)

    result = {"file": OUT, "source_stl": bp.STL, "source_stl_sha256": sha256(stl), "speaker_numbers": cad["speaker_numbers"],
              "presets": {"machine": MACHINE, "process": PROCESS, "filament": FILAMENT}, "overrides": SCALARS,
              "filament_colour": FILAMENT_COLOUR, "printer": PRINTER_NOTE, "objects": 1, "plates": 1, "placement": placement,
              "core_modifier": {"name": CORE_NAME, "keys": CORE_KEYS, "skin_mm": CORE_SKIN, "edge_mm": CORE_EDGE, "clear_of_what_stands_on_the_plate_mm": CORE_CLEAR, **core}}
    result["slice"] = slice_check(built, scratch, mesh, origin, win, density)
    shutil.copy(built, f"{PROJECT}/{OUT}")          # only now: every check passed
    result["sha256"] = sha256(f"{PROJECT}/{OUT}")
    with open(f"{PROJECT}/{REPORT}", "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
