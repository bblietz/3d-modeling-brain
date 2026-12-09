"""Coloured renders of the per-colour STLs (OpenSCAD, Manifold) -> images/render-*.png.

Run from the vault root after an EXPORT=1 build (or with STL_DIR=<dir> for a scratch build):
    .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/renders.py
"""
import os
import pathlib
import subprocess

PROJ = pathlib.Path(__file__).resolve().parent.parent
STL = pathlib.Path(os.environ.get("STL_DIR", PROJ))
OUT = pathlib.Path(os.environ.get("OUT_DIR", PROJ / "images"))
NAME = "santa-cruz-city-tag"
COLOURS = {"white": "#f2f2f2", "navy": "#0b2545", "blue": "#4aa3df"}

front = "".join(f'color("{c}") import("{STL}/{NAME}-{k}.stl");\n' for k, c in COLOURS.items())
back = "rotate([0, 180, 0]) {\n" + front + "}\n"
# name: (scad, camera eye + centre, frame the whole part)
VIEWS = {
    "top": (front, "0,5,260,0,5,0", True),
    "iso": (front, "40,-150,150,0,5,2", True),
    "side": (front, "0,-260,30,0,5,2", True),
    "back": (back, "0,5,260,0,5,0", True),
    "close-sky": (front, "-6,-2,62,-6,22,4", False),
    "close-letters": (front, "0,-25,60,0,2,4", False),
    "close-ball": (front, "0,-48,34,0,-27,4", False),
}
scad = OUT / "render-view.scad"
for name, (src, cam, frame) in VIEWS.items():
    scad.write_text(src)
    png = OUT / f"render-{name}.png"
    subprocess.run(["openscad", "--backend=Manifold", "--preview", "--colorscheme=Tomorrow",
                    *(["--viewall", "--autocenter"] if frame else []),
                    f"--camera={cam}", "--imgsize=1400,1100", "-o", str(png), str(scad)],
                   check=True, capture_output=True)
    print(png.name)
scad.unlink()
