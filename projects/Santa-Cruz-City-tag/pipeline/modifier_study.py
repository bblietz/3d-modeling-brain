"""Modifier study for the Santa Cruz City tag (2026-12-08): the evidence behind modifiers() in make_print_3mf.py.

Builds variants of the print file from the SAME CLI export (only the modifier parts differ), slices each one
offline (one at a time, memory-capped) and prints, per variant, the letter-top metrics and how its toolpaths
differ from another variant's. Questions it answers:
  1. SANTA CRUZ band: the top five letter layers (33-37, the Sharks band) or all ten (28-37)?
  2. Does a modifier kept inside the body (the letter outlines exactly) give the same toolpaths as the validated
     one buffered 0.3 mm outward with z overhang?  (A5 against I5, A5-CA0 against I5-C0.)
  3. Does CITY (strokes about 2.4 mm, top on layer 32) need the fill-core treatment, and with which infill_direction?
  4. How much does the slicer vary from one run of the same file to the next?  (Slice a variant again under
     another name by hand; on 2026-12-08 two runs of I5 and of A5 differed on 4 segments by 0.001 mm.)

Usage (from the vault root; needs the model's STLs and pipeline/build/study/raw.3mf, which main() makes when absent):
    .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/modifier_study.py [variant ...]
Intermediates in pipeline/build/study/ (a slice is reused when its 3MF is already there).
"""
import json
import os
import sys

from shapely.geometry import MultiPolygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_print_3mf as mp  # noqa: E402

mp.BUILD = f"{mp.PIPE}/build/study"
BUF = 0.3            # the Sharks letter modifier: outlines grown by this
ABOVE = 0.08        # and its z overhang over the letter top (the band starts on the layer boundary under it)
INSIDE_TOP = 0.02    # an inside-the-body modifier stops this far under the letter top (4 hundredths over the top slice plane)


def letters_mod(G, key, word, polys, top, n_layers, direction, buffered, above=ABOVE):
    """A fill-core letter modifier over the top `n_layers` layers of a word whose letters top out at z `top`."""
    z0 = top - n_layers * G["layer"]
    z1 = top + above if buffered else top - INSIDE_TOP
    shape = unary_union([p.buffer(BUF) for p in polys]) if buffered else MultiPolygon(polys)
    keys = dict(mp.C7_KEYS, infill_direction=str(direction))
    top_layer = 1 + round((top - G["first"]) / G["layer"])
    return mp.make_modifier(G, key, f"MOD {word} letters C7: {mp.keys_text(keys)}", f"mod-{key}.stl", shape, z0, z1, keys,
                            list(range(top_layer - n_layers + 1, top_layer + 1)))


def back_mod(G):
    z0, z1 = G["first"] - 0.04, G["tops"]["inlay"]
    return mp.make_modifier(G, "back", f"MOD back text: {mp.keys_text(mp.BACK_KEYS)}", "mod-back-text.stl",
                            G["back"].buffer(mp.BACK_BUFFER), z0, z1, mp.BACK_KEYS, [2, 3, 4])


def variants(G):
    navy_top, blue_top = G["tops"]["navy"], G["tops"]["blue"]
    s = lambda n, buffered: letters_mod(G, "santa-cruz", "SANTA CRUZ", G["santa"], navy_top, n, 90, buffered)   # noqa: E731
    # (buffered CITY: 0.02 over its top, 0.08 would reach the slice plane of layer 33)
    c = lambda d, buffered: letters_mod(G, "city", "CITY", G["city"], blue_top, 5, d, buffered, 0.02)           # noqa: E731
    b = back_mod(G)
    return {
        "V0": [],                                   # object key only
        "B": [b],                                   # back text only
        "A5": [s(5, True), b],                      # the Sharks form: buffered, top five layers
        "I5": [s(5, False), b],                     # inside the body, top five
        "A10": [s(10, True), b],                    # buffered, all ten letter layers
        "I10": [s(10, False), b],                   # inside the body, all ten
        "I5-C0": [s(5, False), c(0, False), b],     # + CITY inside, infill_direction 0
        "I5-C90": [s(5, False), c(90, False), b],   # + CITY inside, infill_direction 90
        "A5-CA0": [s(5, True), c(0, True), b],      # both buffered (the Sharks form), CITY direction 0
        "I10-C0": [s(10, False), c(0, False), b],
    }


def run(G, name, mods, tower):
    out, sliced = f"{mp.BUILD}/{name}.3mf", f"{mp.BUILD}/{name}-sliced.3mf"
    if not os.path.exists(sliced):
        mp.author(G, mods, tower, out)
        return mp.slice_3mf(out, sliced)
    return mp.read_slice(sliced)


def brief(M):
    rows = []
    for p in M["per_layer"]:
        f = "  ".join(f"{k} {v:.0f}" for k, v in p["feats"].items())
        rows.append(f"      L{p['layer']}: uncovered {p['uncovered']:.2f}  starts {p['starts']:3d}  fill {p['angle']} deg "
                    f"{p['along'] * 100:.0f}% {p['fill_mm']:.0f} mm | {f}")
    return (f"stacked voids {M['visible']:.3f} mm2 (face {M['face']}, buried {M['buried']}, corner {M['corner']}), top interior "
            f"{M['top_interior']:.2f} mm2, starts {M['starts_top']}, top fill {M['angle_top']} deg {M['along_top'] * 100:.0f}%\n" + "\n".join(rows))


def differences(A, B):
    """Per layer where two slices are not the same paths: (layer, leftover segments, mm apart, length difference)."""
    rows = []
    for n in A["by_layer"]:
        d = mp.path_stats(mp.part_segs(A, n), mp.part_segs(B, n))
        if d["apart"] is None or d["apart"] > mp.PATH_TOL:
            rows.append(f"L{n} ({d['n']} segments, {'one side only' if d['apart'] is None else format(d['apart'], '.3f') + ' mm apart'}, "
                        f"length {abs(d['left_a'] - d['left_b']):.3f} mm)")
    return rows


def main():
    G = mp.load_geometry()
    body = mp.on_plate(G, G["base"])
    tower = mp.tower_spot(body, mp.BRIM_OFFSETS)
    os.makedirs(mp.BUILD, exist_ok=True)
    if not os.path.exists(f"{mp.BUILD}/raw.3mf"):
        mp.assemble(G)
    V = variants(G)
    names = sys.argv[1:] or list(V)
    santa, city, back = (mp.on_plate(G, g) for g in (MultiPolygon(G["santa"]), MultiPolygon(G["city"]), G["back"]))
    print(f"tower {tower}; stem lean SANTA CRUZ {G['lean_santa']}, CITY {G['lean_city']}")
    S, res = {}, {}
    for name in names:
        S[name] = run(G, name, V[name], tower)
        s = S[name]
        spread = {n: mp.fill_spread([q for q, k in zip(f, mp.within(f, back.buffer(mp.FOOT_PAD))) if k])
                  for n in (1, 2, 3, 4) for f in [mp.part_segs(s, n, 1, "Internal solid infill")]}
        res[name] = {"time_s": s["seconds"], "grams": s["used"],
                     "santa_top5": mp.letter_metrics(s, [33, 34, 35, 36, 37], santa, f"{mp.BUILD}/{name}-santa-L37.png", name),
                     "santa_low5": mp.letter_metrics(s, [28, 29, 30, 31, 32], santa),
                     "city": mp.letter_metrics(s, [28, 29, 30, 31, 32], city, f"{mp.BUILD}/{name}-city-L32.png", name),
                     "back": spread}
        print(f"\n=== {name}: {[m['key'] + ' L' + str(m['layers'][0]) + '-' + str(m['layers'][-1]) for m in V[name]]}  "
              f"{s['seconds'] // 60} min {s['seconds'] % 60} s  grams {s['used']}")
        print("  SANTA CRUZ top five  " + brief(res[name]["santa_top5"]))
        print("  SANTA CRUZ low five  " + brief(res[name]["santa_low5"]))
        print("  CITY                 " + brief(res[name]["city"]))
        print(f"  back inlay navy solid fill by layer (main direction deg, share within 15 deg of it, mm): {spread}")
    for a, b in (("A5", "I5"), ("A10", "I10"), ("A5-CA0", "I5-C0"), ("I5", "B"), ("B", "V0"), ("I5-C0", "I5"), ("I10", "I5")):
        if a in S and b in S:
            rows = differences(S[a], S[b])
            print(f"\n{a} vs {b}: " + ("layers that are not the same paths: " + "; ".join(rows) if rows else "the same paths on every layer"))
    with open(f"{mp.BUILD}/study.json", "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
