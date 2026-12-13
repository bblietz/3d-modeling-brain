#!/usr/bin/env python3
"""Trial slices of the print recipes offered on the options page after the first print was stopped (2026-12-13).

NOT print files: each recipe is the shipped beam-mount.3mf with a few process settings changed, sliced in a scratch
folder so the page can quote a real time and weight before Brian picks. Nothing is written into the project except
build/recipe-trials.json (the page's numbers).

  first   the file as printed: 100% solid, no brim (a control: it must give the report's time and grams again)
  core    a 40% core between 1.5 mm solid skins, everywhere (the base of recipe A, before its solid zones)
  dense   90% everywhere (recipe B)

Recipe A keeps solid plastic where the part is loaded (round every screw, under the flanges and gussets, in the
flanges). Those zones are modifier parts that only exist once the print file is rebuilt, so their plastic is added
here from their volume, at the seconds per gram the two trial slices differ by.

Run from the vault root:  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/trial_recipes.py --scratch <dir>
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import zipfile

from shapely.geometry import Point, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_print_3mf as mk  # noqa: E402

R, pc, bm, bp = mk.R, mk.pc, mk.bm, mk.bp
OUT = f"{mk.PROJECT}/build/recipe-trials.json"
BRIM = {"brim_type": "outer_only", "brim_width": "5"}
SKIN = 1.5                       # mm of solid top and bottom skin in recipe A: 6 layers of 0.25
CORE = 0.40                      # recipe A's core density
PAD_R = 12.5                     # solid round each speaker bolt, to this radius (the boss base is 24 across)
MARGIN = 3.0                     # the solid zones reach this far past the flange and gusset footprints
RECIPES = {
    "first": {},
    "core": {"sparse_infill_density": f"{CORE:.0%}", "top_shell_layers": f"{SKIN / mk.LAYER:g}", "bottom_shell_layers": f"{SKIN / mk.LAYER:g}",
             "top_shell_thickness": f"{SKIN:g}", "bottom_shell_thickness": f"{SKIN:g}", **BRIM},
    "dense": {"sparse_infill_density": "90%", **BRIM},
}


def trial(name, changes, scratch):
    src = f"{mk.PROJECT}/{mk.OUT}"
    path, out = f"{scratch}/{name}.3mf", f"{scratch}/{name}-sliced.3mf"
    entries = R.read_all(src)
    cfg = json.loads(dict((i.filename, d) for i, d in entries)["Metadata/project_settings.config"])
    cfg.update(changes)
    diff = cfg["different_settings_to_system"]
    diff[0] = ";".join(sorted(set(diff[0].split(";")) | set(changes)))
    R.write_all(path, entries, {"Metadata/project_settings.config": json.dumps(cfg, indent=4).encode()})
    for f in (out,):
        if os.path.exists(f):
            os.remove(f)
    res = mk.graft_slice(path, out, plate=1)
    log = open(res["log"]).read() if res.get("log") and os.path.exists(res["log"]) else ""
    assert res.get("rc") == 0 and os.path.exists(out) and res.get("gcode"), f"{name}: slice failed rc={res.get('rc')}\n{log[-3000:]}"
    zs = zipfile.ZipFile(out)
    info = zs.read("Metadata/slice_info.config").decode()
    grab = lambda k: re.search(rf'key="{k}" value="([^"]*)"', info).group(1)
    gcode = zs.read(res["gcode"]).decode(errors="replace")
    for k, v in {**mk.SCALARS, **changes}.items():
        assert re.search(rf"^; {k} = {re.escape(v)}$", gcode, re.M), f"{name}: {k} = {v} is not in the sliced G-code"
    feature_mm, xy, z_top, _ = R.gcode_stats(gcode)
    assert xy[0] >= 0 and xy[1] >= 0 and xy[2] <= mk.BED and xy[3] <= mk.BED, f"{name}: toolpaths leave the bed: {xy}"
    assert ("Brim" in feature_mm) == ("brim_type" in changes) and "Skirt" in feature_mm, f"{name}: {sorted(feature_mm)}"
    warnings = re.findall(r"<warning [^>]*/>", info)
    seconds = int(grab("prediction"))
    return {"changes": changes, "seconds": seconds, "time": "%d:%02d" % divmod(round(seconds / 60), 60), "grams": float(grab("weight")),
            "layers": res["layers"], "toolpath_xy_mm": [round(float(v), 2) for v in xy], "slicer_warnings": warnings,
            "feature_mm": {k: round(v, 1) for k, v in sorted(feature_mm.items(), key=lambda kv: -kv[1])}}


def solid_zones(gap):
    """Recipe A's solid zones inside the plate, in the use frame (X along the wall, Y out from it): a disc round each
    speaker bolt, a strip under each flange, a strip under each gusset. Returns their union and the three groups."""
    tip = gap - pc.GUSSET_BACK
    pads = [Point(sx * bm.HOLE_SPACING / 2, pc.y_hole(gap)).buffer(PAD_R, 64) for sx in (-1, 1)]
    flange = [box(min(sx * pc.NOTCH_HALF, sx * pc.A_HALF), 0, max(sx * pc.NOTCH_HALF, sx * pc.A_HALF), pc.FLANGE_T + MARGIN) for sx in (-1, 1)]
    gussets = [box(min(sx * (a - MARGIN), sx * min(b + MARGIN, pc.A_HALF)), 0, max(sx * (a - MARGIN), sx * min(b + MARGIN, pc.A_HALF)), tip + MARGIN)
               for sx in (-1, 1) for a, b in pc.GUSSET_X]
    return unary_union(pads + flange + gussets), pads, flange, gussets


def recipe_a(first, core, density, gap):
    """Recipe A's time and weight: the 40% trial plus the plastic that makes its solid zones solid."""
    wall = float(mk.SCALARS["wall_loops"]) * 0.62
    zones = solid_zones(gap)[0]
    tabs = [box(min(sx * pc.NOTCH_HALF, sx * pc.A_HALF), 0, max(sx * pc.NOTCH_HALF, sx * pc.A_HALF), pc.front(gap)) for sx in (-1, 1)]
    plate = unary_union(tabs + [box(-pc.A_HALF, pc.neck(gap), pc.A_HALF, pc.front(gap))])          # the footprint, near enough: square corners and notch
    hx, hy = pc.BOLT_HOLE / 2 + pc.BOLT_SLOT, pc.BOLT_HOLE / 2
    slots = unary_union([box(sx * bm.HOLE_SPACING / 2 - hx, pc.y_hole(gap) - hy, sx * bm.HOLE_SPACING / 2 + hx, pc.y_hole(gap) + hy) for sx in (-1, 1)])
    area = zones.intersection(plate.buffer(-wall)).difference(slots.buffer(wall)).area             # mm2 of core that becomes solid
    in_plate = area * (pc.A_T - 2 * SKIN)
    flange_len = pc.A_HALF - pc.NOTCH_HALF
    in_flange = 2 * max(0.0, pc.FLANGE_T - 2 * wall) * (flange_len - 2 * wall) * pc.FLANGE_UP       # the strip between each flange's walls
    extra_g = (in_plate + in_flange) * (1 - CORE) * 0.95 * density / 1000                            # 0.95: the filament's flow ratio
    rate = (first["seconds"] - core["seconds"]) / (first["grams"] - core["grams"])                   # seconds per gram of infill
    seconds = core["seconds"] + extra_g * rate
    return {"from": "the 40% trial slice plus the solid zones' plastic, by volume", "solid_zone_area_in_plate_mm2": round(area),
            "extra_g": round(extra_g, 1), "seconds_per_gram": round(rate, 1), "seconds": round(seconds), "time": "%d:%02d" % divmod(round(seconds / 60), 60),
            "grams": round(core["grams"] + extra_g, 1), "skin_mm": SKIN, "core": CORE, "pad_radius_mm": PAD_R, "zone_margin_mm": MARGIN}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scratch", required=True, help="work dir for the trial files and slices")
    args = ap.parse_args()
    os.environ["PATH"] = f"{os.path.expanduser('~/.local/bin')}:{os.environ.get('PATH', '')}"
    if mk.SCOPE_MARK not in os.environ and shutil.which("systemd-run"):
        probe = subprocess.run(R.SCOPE + ["true"], capture_output=True, text=True)
        if probe.returncode == 0:
            os.environ[mk.SCOPE_MARK] = "1"
            os.execvp(R.SCOPE[0], R.SCOPE + [sys.executable] + sys.argv)
        print(f"warning: systemd-run scope unavailable ({probe.stderr.strip()}); slicing without a memory cap", file=sys.stderr)
    scratch = os.path.abspath(args.scratch)
    os.makedirs(scratch, exist_ok=True)
    with open(f"{mk.PROJECT}/{mk.REPORT}") as f:
        report = json.load(f)
    density = float(R.flatten("filament", mk.FILAMENT)["filament_density"][0])
    gap = bm.GAP

    trials = {name: trial(name, changes, scratch) for name, changes in RECIPES.items()}       # one after another, never in parallel
    first = trials["first"]
    assert abs(first["grams"] - report["slice"]["grams"]) < 0.05 and abs(first["seconds"] - report["slice"]["seconds"]) < 120, \
        f"the control does not repeat the report: {first['time']} / {first['grams']} g against {report['slice']['time']} / {report['slice']['grams']} g"
    result = {"note": "Trial slices for the options page, not print files. See pipeline/trial_recipes.py.", "source": mk.OUT,
              "source_sha256": mk.sha256(f"{mk.PROJECT}/{mk.OUT}"), "trials": trials, "recipe_a": recipe_a(first, trials["core"], density, gap)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(result, f, indent=1)
    for name, t in trials.items():
        print(f"{name:6s} {t['time']}  {t['grams']:6.1f} g  warnings {len(t['slicer_warnings'])}  box {t['toolpath_xy_mm']}")
    a = result["recipe_a"]
    print(f"recipe A {a['time']}  {a['grams']} g  (solid zones add {a['extra_g']} g at {a['seconds_per_gram']} s/g)")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
