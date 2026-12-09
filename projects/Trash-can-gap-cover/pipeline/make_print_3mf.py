#!/usr/bin/env python3
"""Bambu Studio print 3MF for the trash can gap cover: ONE project file, ONE plate, the two halves (half 1 with the dovetail
tab, half 2 with the socket) lying flat as gap_cover.py exports them (cap on the bed, fins up, length along y, nothing
rotated), side by side GAP apart and centred on the bed, skirt and no brim, verified by a real slice. Half 1 is 230.84 mm
long: the slice check asserts that every toolpath, the skirt included, stays on the 256 mm bed and reports the y margin.

    .venv/bin/python projects/Trash-can-gap-cover/pipeline/make_print_3mf.py [--scratch DIR]

Writes gap-cover.3mf and gap-cover-3mf-report.json beside the STLs. Plumbing only: the STLs are not touched.

The recipe is projects/Fishing-rod-holder/pipeline/make_print_3mf.py's (its helpers are imported, not copied), minus the
screw pads, variants and copies: include-merging preset flattener, bambu-studio --arrange 1 export, item transforms
written here from the file's own geometry, overrides into project_settings plus different_settings_to_system[0], filament
pinned to extruder 1, then a slice through projects/Sharks-nametag/pipeline/graft_slice.py (the CLI cannot slice its own
export), re-executed inside the memory-capped systemd scope (CLAUDE.md, heavy local jobs).
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
VAULT = os.path.dirname(os.path.dirname(PROJECT))
_spec = importlib.util.spec_from_file_location("rod_hook_3mf", f"{VAULT}/projects/Fishing-rod-holder/pipeline/make_print_3mf.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)      # also puts the Sharks-nametag pipeline on sys.path
from graft_slice import graft_slice  # noqa: E402

MACHINE = "Bambu Lab X2D 0.6 nozzle"
PROCESS = "0.30mm Standard @BBL X2D 0.6 nozzle"
FILAMENT = "Bambu PETG Basic @BBL X2D"
STEMS = ("gap-cover-half1", "gap-cover-half2")
OUT = "gap-cover.3mf"
REPORT = "gap-cover-3mf-report.json"
LAYER = 0.3
BED = 256.0
HEIGHT = 17.22                   # cap on the bed, fins up
CAP = 1.6                        # the cap; everything above it is fins
GAP = 15.0                       # between neighbouring pieces, face to face along x
SCALARS = {   # process scope, different_settings_to_system[0]
    "curr_bed_type": "Textured PEI Plate",
    "skirt_loops": "2",          # memory/feedback-keep-skirt.md, never 0
    "skirt_distance": "3",
    "skirt_height": "1",
    "brim_type": "no_brim",      # flat parts
    "wall_loops": "2",
    "enable_support": "0",
}
SCOPE_MARK = "GAP_COVER_3MF_IN_SCOPE"


def write_presets(d):
    process = R.flatten("process", PROCESS)
    process.update(SCALARS)
    for fn, preset in (("machine.json", R.flatten("machine", MACHINE)), ("process.json", process), ("filament.json", R.flatten("filament", FILAMENT))):
        with open(f"{d}/{fn}", "w") as f:
            json.dump(preset, f)


def author(src, dst):
    """Place the objects (identity rotation, floor on z 0, GAP apart in x, the row centred on the bed), name them,
    apply the overrides and pin the filament to extruder 1."""
    entries = R.read_all(src)
    files = {i.filename: data for i, data in entries}
    model = files["3D/3dmodel.model"].decode()
    msc = files["Metadata/model_settings.config"].decode()
    names = R.object_names(msc)
    assert set(names) == {f"{s}.stl" for s in STEMS}, f"objects in the export: {sorted(names)}"
    bounds = R.object_bounds(files)
    width = [bounds[names[f"{s}.stl"]][1][0] - bounds[names[f"{s}.stl"]][0][0] for s in STEMS]
    x, centre = BED / 2 - (sum(width) + GAP * (len(STEMS) - 1)) / 2, {}
    for s, w in zip(STEMS, width):
        centre[names[f"{s}.stl"]] = x + w / 2
        x += w + GAP

    def move(m):
        oid = re.search(r'objectid="(\d+)"', m.group(1)).group(1)
        lo, hi = bounds[oid]
        return m.group(1) + 'transform="1 0 0 0 1 0 0 0 1 %.6g %.6g %.6g"' % (centre[oid] - (lo[0] + hi[0]) / 2, BED / 2 - (lo[1] + hi[1]) / 2, -lo[2])
    model, moved = re.subn(r'(<item [^>]*?)transform="([^"]*)"', move, model)
    assert moved == len(STEMS), moved

    msc = msc.replace('key="filament_map_mode" value="Auto For Flush"', 'key="filament_map_mode" value="Manual"')
    for s in STEMS:
        msc = msc.replace(f'key="name" value="{s}.stl"', f'key="name" value="{s}"')

    cfg = json.loads(files["Metadata/project_settings.config"])
    cfg.update(SCALARS)
    # any key changed in a project 3MF must be listed here or Studio's GUI resets it on open: [0] process, [1] filament, [2] machine
    assert len(cfg["filament_settings_id"]) == 1, cfg["filament_settings_id"]
    diff = cfg.get("different_settings_to_system") or []
    diff += [""] * (3 - len(diff))
    diff[0] = ";".join(sorted(set(x for x in diff[0].split(";") if x) | set(SCALARS)))
    cfg["different_settings_to_system"] = diff
    cfg["filament_map_mode"], cfg["filament_map"], cfg["filament_nozzle_map"] = "Manual", ["1"], ["1"]
    R.write_all(dst, entries, {"3D/3dmodel.model": model.encode(), "Metadata/model_settings.config": msc.encode(),
                               "Metadata/project_settings.config": json.dumps(cfg, indent=4).encode()})


def check(path):
    """Re-open the 3MF: presets, overrides, 2 objects on 1 plate, both unrotated, GAP apart, centred, inside the bed."""
    files = dict((i.filename, d) for i, d in R.read_all(path))
    cfg = json.loads(files["Metadata/project_settings.config"])
    for k, v in SCALARS.items():
        assert cfg[k] == v, f"{k} did not stick: {cfg[k]}"
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 3 and set(SCALARS) <= set(diff[0].split(";")), f"different_settings_to_system: {diff}"
    assert (cfg["printer_settings_id"], cfg["print_settings_id"], cfg["filament_settings_id"]) == (MACHINE, PROCESS, [FILAMENT]), \
        (cfg["printer_settings_id"], cfg["print_settings_id"], cfg["filament_settings_id"])
    assert cfg["nozzle_diameter"][0] == "0.6" and cfg["layer_height"] == f"{LAYER:g}", (cfg["nozzle_diameter"], cfg["layer_height"])
    assert (cfg["filament_map_mode"], cfg["filament_map"], cfg["filament_nozzle_map"]) == ("Manual", ["1"], ["1"]), "not pinned to extruder 1"

    msc = files["Metadata/model_settings.config"].decode()
    names = R.object_names(msc)
    assert set(names) == set(STEMS), f"object names {sorted(names)}"
    plates = R.plate_members(msc)
    assert len(plates) == 1 and sorted(plates[0][1]) == sorted(names.values()), f"plates {plates}, objects {names}"
    assert 'key="filament_map_mode" value="Manual"' in msc, "plate filament map mode"

    R.object_bounds(files)       # asserts no component is rotated
    main = files["3D/3dmodel.model"].decode()
    for tr in re.findall(r'<item objectid="\d+"[^>]*?transform="([^"]*)"', main):
        assert np.allclose(R.matrix(tr)[:3, :3], np.eye(3)), f"an item is rotated: {tr}"
    world = R.world_components(files)
    boxes = {}
    for s in STEMS:
        parts = world[names[s]]
        assert len(parts) == 1, f"{s}: {len(parts)} components"
        lo, hi = parts[0][1], parts[0][2]
        assert abs(lo[2]) < 0.01 and abs(hi[2] - HEIGHT) < 0.05, f"{s}: z {lo[2]:.3f}..{hi[2]:.3f}, expected 0..{HEIGHT}"
        assert abs((lo[1] + hi[1]) / 2 - BED / 2) < 0.01, f"{s} is centred on y {(lo[1] + hi[1]) / 2:.2f}"
        assert lo[0] >= 0 and lo[1] >= 0 and hi[0] <= BED and hi[1] <= BED, f"{s} leaves the bed: {lo} {hi}"
        boxes[s] = (lo, hi)
    for a, b in zip(STEMS, STEMS[1:]):
        got = boxes[b][0][0] - boxes[a][1][0]
        assert abs(got - GAP) < 0.01, f"{a} and {b} are {got:.2f} mm apart, expected {GAP}"
    mid = (boxes[STEMS[0]][0][0] + boxes[STEMS[-1]][1][0]) / 2
    assert abs(mid - BED / 2) < 0.01, f"the row is centred on x {mid:.2f}"
    return {s: {"min_mm": [round(float(v), 2) for v in lo], "max_mm": [round(float(v), 2) for v in hi]} for s, (lo, hi) in boxes.items()}


def slice_check(path, tmp):
    """A real slice of the plate through graft_slice: time and grams from slice_info.config, the layer count, the
    settings read back from the G-code, whatever the slicer warned about, and the bridge / overhang / floating
    extrusion (mm of filament) per layer height, with what of it lies above the cap, on the fins."""
    out = f"{tmp}/sliced.3mf"
    res = graft_slice(path, out, plate=1)
    log = open(res["log"]).read() if res.get("log") and os.path.exists(res["log"]) else ""
    assert res.get("rc") == 0 and os.path.exists(out) and res.get("gcode"), f"slice failed rc={res.get('rc')}\n{log[-3000:]}"
    assert res["instances_added"] == 0, res["instances_added"]
    zs = zipfile.ZipFile(out)
    info = zs.read("Metadata/slice_info.config").decode()
    grab = lambda k: re.search(rf'key="{k}" value="([^"]*)"', info).group(1)
    fils = re.findall(r'<filament id="(\d+)"[^>]*/>', info)
    assert fils == ["1"], f"filaments used {fils}, expected filament 1 only"
    seconds, grams = int(grab("prediction")), float(grab("weight"))
    warnings = re.findall(r"<warning [^>]*/>", info) + sorted({l.strip() for l in log.splitlines() if re.search(r"warn|floating|cantilever|overhang|unstable|collapse", l, re.I)})

    gcode = zs.read(res["gcode"]).decode(errors="replace")
    assert "X2D start gcode" in gcode, "the X2D start G-code is missing: the machine include templates did not merge"
    assert re.search(r"^; filament_map = 1$", gcode, re.M), "the G-code does not print from extruder 1"
    assert re.search(r"^; nozzle_diameter = 0\.6(,0\.6)*$", gcode, re.M), "nozzle_diameter is not 0.6 in the G-code"
    for k, v in {**SCALARS, "layer_height": f"{LAYER:g}"}.items():
        assert re.search(rf"^; {k} = {re.escape(v)}$", gcode, re.M), f"{k} = {v} is not in the sliced G-code"
    feature_mm, xy, z_top, first = R.gcode_stats(gcode)
    assert "Brim" not in feature_mm and "Skirt" in feature_mm and not any("upport" in f for f in feature_mm), f"expected a skirt, no brim, no support: {feature_mm}"
    risky, z, feat = {}, 0.0, ""
    for line in gcode.splitlines():
        if line.startswith("; Z_HEIGHT:"):
            z = float(line.split(":")[1])
        elif line.startswith("; FEATURE:"):
            feat = line.split(":", 1)[1].strip()
        elif line[:3] in ("G1 ", "G2 ", "G3 ") and re.search(r"bridge|overhang|floating", feat, re.I):
            me = re.search(r" E([-0-9.]+)", line)
            if me and float(me.group(1)) > 0:
                risky.setdefault(feat, {}).setdefault(f"{z:g}", 0.0)
                risky[feat][f"{z:g}"] += float(me.group(1))
    risky = {f: {k: round(v, 2) for k, v in zs_.items()} for f, zs_ in risky.items()}
    on_fins = {f: {k: v for k, v in zs_.items() if float(k) > CAP + LAYER} for f, zs_ in risky.items()}
    on_fins = {f: v for f, v in on_fins.items() if v}
    sk = np.array([s[:4] for s in first if s[4] == "Skirt"]).reshape(-1, 2)
    skirt_y = [round(float(sk[:, 1].min()), 2), round(float(sk[:, 1].max()), 2)]
    assert skirt_y[0] >= 0 and skirt_y[1] <= BED, f"the skirt leaves the bed in y: {skirt_y}"
    assert xy[0] >= 0 and xy[1] >= 0 and xy[2] <= BED and xy[3] <= BED, f"toolpaths leave the bed: {xy}"
    assert abs(z_top - HEIGHT) <= LAYER + 0.05, f"the sliced top is at z {z_top}, the halves are {HEIGHT} mm tall"
    return {"time": R.hhmm(seconds), "seconds": seconds, "gcode_estimate": res["time"], "grams": round(grams, 1), "layers": res["layers"],
            "top_z": z_top, "toolpath_xy_mm": xy, "skirt_y_mm": skirt_y,
            "skirt_margin_y_mm": [skirt_y[0], round(BED - skirt_y[1], 2)], "feature_mm": feature_mm,
            "bridge_overhang_floating_mm_by_z": risky, "bridge_overhang_floating_on_fins": on_fins, "slicer_warnings": warnings, "slice_log": res["log"]}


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

    scratch = os.path.abspath(args.scratch) if args.scratch else tempfile.mkdtemp(prefix="gap-cover-3mf-")
    os.makedirs(scratch, exist_ok=True)
    final = f"{PROJECT}/{OUT}"
    write_presets(scratch)
    for s in STEMS:
        shutil.copy(f"{PROJECT}/{s}.stl", f"{scratch}/{s}.stl")
    # --export-3mf must be a bare filename; --arrange 1 makes the CLI write the plate block, its transforms are rewritten in author()
    cmd = ["bambu-studio", "--arrange", "1", "--load-settings", "machine.json;process.json", "--load-filaments", "filament.json",
           "--export-3mf", "raw.3mf", "--outputdir", ".", *(f"{s}.stl" for s in STEMS)]
    r = subprocess.run(cmd, cwd=scratch, capture_output=True, text=True, timeout=600)
    assert os.path.exists(f"{scratch}/raw.3mf"), f"CLI export failed rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    author(f"{scratch}/raw.3mf", final)

    result = {"file": final, "presets": {"machine": MACHINE, "process": PROCESS, "filament": FILAMENT}, "overrides": SCALARS,
              "objects": len(STEMS), "plates": 1, "gap_mm": GAP, "placement_mm": check(final)}
    result["slice"] = slice_check(final, scratch)
    with open(f"{PROJECT}/{REPORT}", "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
