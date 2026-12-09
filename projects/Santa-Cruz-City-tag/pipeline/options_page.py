"""Tag shape / size options page for the Santa Cruz City crest tag.

Draws the real crest (the raster in images/, masked to the shield) at true
scale inside three candidate tag outlines, with the Sharks 3 in disc ghosted
behind each for size, and writes tag-options.html beside the project brief.

Run from the vault root:
    .venv/bin/python projects/Santa-Cruz-City-tag/pipeline/options_page.py
"""
import base64
import io
import pathlib

import numpy as np
from contourpy import contour_generator
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
SRC = PROJ / "images" / "logo-source-desktop.jpeg"
OUT = PROJ / "tag-options.html"

IN = 25.4
SHARKS_D = 76.2            # the Sharks tag disc, for size
HOLE_D = 5.2               # Sharks hang hole (5 mm + shrink)
LOBE_R = 6.5               # eyelet lobe radius (Logodude tag)
PX_PER_MM = 3.6            # screen scale of the drawings

# feature widths measured in source px (2 x max distance transform per shape)
FEATURES_PX = {"SANTA CRUZ letter strokes": 10.0, "bird bodies": 4.2,
               "bird wing tips and ball seams": 2.0, "navy border": 9.0}


def shield_mask():
    im = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
    lum = im.sum(axis=2) / 3
    dark = lum < 110
    rows = np.zeros_like(dark)
    rows[100:496] = True                      # between the screenshot's black bars
    lab, _ = ndi.label(~dark & rows)
    edge = set(lab[100, :]) | set(lab[495, :]) | set(lab[100:496, 0]) | set(lab[100:496, -1])
    edge.discard(0)
    sh = ndi.binary_fill_holes(rows & ~np.isin(lab, list(edge)))
    lab2, n = ndi.label(sh)
    sh = lab2 == 1 + int(np.argmax(ndi.sum(sh, lab2, range(1, n + 1))))
    return im, sh


def outline_px(sh):
    z = ndi.gaussian_filter(sh.astype(float), 1.0)
    lines = contour_generator(z=z).lines(0.5)
    ring = max(lines, key=len)
    return Polygon(ring).buffer(0).simplify(0.25)


def crest_png(im, sh, box):
    x0, y0, x1, y1 = box
    a = ndi.gaussian_filter(sh.astype(float), 0.7)
    rgba = np.dstack([im, (a * 255).clip(0, 255)]).astype(np.uint8)[y0:y1, x0:x1]
    img = Image.fromarray(rgba, "RGBA")
    img = img.resize((img.width * 4, img.height * 4), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def path_d(poly, ox, oy):
    """shapely polygon in mm (y up) -> SVG path in screen px."""
    out = []
    for ring in [poly.exterior, *poly.interiors]:
        pts = [f"{(x - ox) * PX_PER_MM:.1f},{(oy - y) * PX_PER_MM:.1f}" for x, y in ring.coords]
        out.append("M" + " L".join(pts) + "Z")
    return " ".join(out)


def to_mm(poly_px, k, cx, cy):
    """px (y down) -> mm (y up), crest centred on the origin."""
    return Polygon([((x - cx) * k, (cy - y) * k) for x, y in poly_px.exterior.coords])


def eyelet_body(shield, hole_y):
    lobe = Point(0, hole_y).buffer(LOBE_R, 64)
    body = unary_union([shield, lobe])
    return body.buffer(3.0, 32).buffer(-3.0, 32)       # blend the lobe into the top edge


def main():
    im, sh = shield_mask()
    ys, xs = np.where(sh)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    w_px, h_px = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ring = outline_px(sh)
    png = crest_png(im, sh, (x0, y0, x1, y1))

    # C: the largest crest that sits in the Sharks disc under its hang hole
    hole_c = (0.0, 32.4)
    disc = Point(0, 0).buffer(SHARKS_D / 2 - 1.5, 128)
    k_c, off_c = 0.0, 0.0
    for k in np.arange(0.12, 0.22, 0.0005):
        for off in np.arange(-6, 1, 0.25):
            s = to_mm(ring, k, cx, cy - off / k)        # crest shifted down by `off` mm
            s = Polygon([(x, y) for x, y in s.exterior.coords])
            if disc.contains(s) and s.bounds[3] < hole_c[1] - HOLE_D / 2 - 1.5 and k > k_c:
                k_c, off_c = k, off
    options = []
    for key, title, k, kind in [
        ("A", "Die-cut shield, 3 in tall", 3 * IN / h_px, "shield"),
        ("B", "Die-cut shield, 3 in wide", 3 * IN / w_px, "shield"),
        ("C", "Crest on the Sharks 3 in disc", k_c, "disc"),
    ]:
        if kind == "shield":
            s = to_mm(ring, k, cx, cy)
            hole_y = s.bounds[3] + LOBE_R - 2.2          # lobe overlaps the top border
            body = eyelet_body(s, hole_y)
            hole, dy = (0.0, hole_y), 0.0
        else:
            dy = off_c
            body, hole = Point(0, 0).buffer(SHARKS_D / 2, 128), hole_c
        bx0, by0, bx1, by1 = body.bounds
        options.append(dict(key=key, title=title, k=k, body=body, hole=hole, dy=dy,
                            crest_w=w_px * k, crest_h=h_px * k,
                            w=bx1 - bx0, h=by1 - by0, area=body.area))

    pad = 6.0
    half_w = max(max(o["w"] for o in options), SHARKS_D) / 2 + pad
    top = max(max(o["body"].bounds[3] for o in options), SHARKS_D / 2) + pad
    bot = min(min(o["body"].bounds[1] for o in options), -SHARKS_D / 2) - pad
    W, H = 2 * half_w * PX_PER_MM, (top - bot) * PX_PER_MM

    def sx(x):
        return (x + half_w) * PX_PER_MM

    def sy(y):
        return (top - y) * PX_PER_MM

    def svg(o, back=False):
        body_d = path_d(o["body"], -half_w, top)
        hx, hy = o["hole"]
        parts = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" role="img" '
                 f'aria-label="Option {o["key"]} {"back" if back else "front"}">']
        if o["key"] != "C":
            parts.append(f'<circle class="ghost" cx="{sx(0):.1f}" cy="{sy(0):.1f}" r="{SHARKS_D / 2 * PX_PER_MM:.1f}"/>')
        parts.append(f'<path class="body" d="{body_d}"/>')
        if back:
            cyb = o["dy"] - (2.0 if o["key"] != "C" else 0.0)
            f = o["crest_w"] / 61.0 if o["key"] != "C" else 1.0
            parts.append(f'<g class="backtext" text-anchor="middle">'
                         f'<text x="{sx(0):.1f}" y="{sy(cyb + 15 * f):.1f}" font-size="{10 * f * PX_PER_MM:.0f}">MAX</text>'
                         f'<text x="{sx(0):.1f}" y="{sy(cyb - 9 * f):.1f}" font-size="{26 * f * PX_PER_MM:.0f}">18</text>'
                         f'<text x="{sx(0):.1f}" y="{sy(cyb - 18 * f):.1f}" font-size="{6 * f * PX_PER_MM:.0f}">2015-2016</text></g>')
        else:
            cw, ch = o["crest_w"], o["crest_h"]
            parts.append(f'<use href="#crest" transform="translate({sx(-cw / 2):.1f} {sy(ch / 2 + o["dy"]):.1f}) '
                         f'scale({cw * PX_PER_MM:.2f} {ch * PX_PER_MM:.2f})"/>')
        parts.append(f'<circle class="hole" cx="{sx(hx):.1f}" cy="{sy(hy):.1f}" r="{HOLE_D / 2 * PX_PER_MM:.1f}"/>')
        parts.append("</svg>")
        return "".join(parts)

    def feat_rows(o):
        rows = []
        for name, px in FEATURES_PX.items():
            mm = px * o["k"]
            cls = "ok" if mm >= 1.5 else ("thin" if mm >= 0.5 else "hair")
            note = {"ok": "prints solid", "thin": "one or two thin beads", "hair": "hairline, may drop out"}[cls]
            rows.append(f'<tr><td>{name}</td><td class="num">{mm:.1f} mm</td><td class="{cls}">{note}</td></tr>')
        return "".join(rows)

    sharks_area = np.pi * (SHARKS_D / 2) ** 2
    blurbs = {
        "A": "The tag is the crest. Round eyelet on top so the hole stays out of the artwork. "
             "A little smaller in area than the Sharks disc.",
        "B": "Same die-cut shape, one size up: the crest is as wide as the Sharks disc. "
             "The birds and the ball seams gain about a quarter in width.",
        "C": "Same blank as the 14 Sharks tags, hole at the top of the disc. "
             "The crest has to shrink to fit under the hole, so the fine detail is the smallest of the three.",
    }
    cards = []
    for o in options:
        cards.append(f"""
<section class="card">
  <h2><span class="key">{o["key"]}</span> {o["title"]}</h2>
  <div class="views">
    <figure>{svg(o)}<figcaption>Front (printed face up)</figcaption></figure>
    <figure>{svg(o, back=True)}<figcaption>Back (inlaid flush, example text)</figcaption></figure>
  </div>
  <p>{blurbs[o["key"]]}</p>
  <dl>
    <dt>Overall</dt><dd>{o["w"] / IN:.2f} x {o["h"] / IN:.2f} in ({o["w"]:.0f} x {o["h"]:.0f} mm)</dd>
    <dt>Crest</dt><dd>{o["crest_w"] / IN:.2f} x {o["crest_h"] / IN:.2f} in</dd>
    <dt>Area vs Sharks disc</dt><dd>{o["area"] / sharks_area * 100:.0f}%</dd>
  </dl>
  <table><thead><tr><th>Detail</th><th>Width</th><th>On the 0.4 nozzle</th></tr></thead>
  <tbody>{feat_rows(o)}</tbody></table>
</section>""")

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Santa Cruz City tag: shape and size options</title>
<style>
:root {{ --bg:#f4f5f7; --card:#fff; --ink:#16202c; --mute:#5c6875; --line:#d6dbe1; --tag:#fbfbfb;
        --navy:#0b2545; --ok:#1d7a46; --thin:#a36a00; --hair:#b3261e; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#12161b; --card:#1b2129; --ink:#e8edf2; --mute:#9aa6b2; --line:#303946; --tag:#f3f3f3;
          --ok:#5fd08e; --thin:#f0b545; --hair:#ff8a80; }} }}
* {{ box-sizing:border-box; }}
body {{ margin:0; padding:24px; background:var(--bg); color:var(--ink);
       font:15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }}
h1 {{ font-size:22px; margin:0 0 4px; }}
.lede {{ color:var(--mute); margin:0 0 20px; max-width:70ch; }}
.grid {{ display:grid; gap:18px; grid-template-columns:repeat(auto-fit, minmax(440px, 1fr)); }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }}
.card h2 {{ font-size:17px; margin:0 0 10px; display:flex; gap:10px; align-items:center; }}
.key {{ display:inline-grid; place-items:center; width:28px; height:28px; border-radius:50%;
        background:var(--navy); color:#fff; font-weight:700; }}
.views {{ display:flex; gap:8px; flex-wrap:wrap; justify-content:center; }}
figure {{ margin:0; text-align:center; }}
figure svg {{ max-width:100%; height:auto; width:{W * 0.62:.0f}px; }}
figcaption {{ font-size:12px; color:var(--mute); }}
.body {{ fill:var(--tag); stroke:#8a94a0; stroke-width:1.2; }}
.ghost {{ fill:none; stroke:var(--mute); stroke-width:1.2; stroke-dasharray:6 5; }}
.hole {{ fill:var(--card); stroke:#8a94a0; stroke-width:1.2; }}
.backtext text {{ fill:var(--navy); font-family:"Arial Black", Impact, system-ui, sans-serif; font-weight:900; }}
dl {{ display:grid; grid-template-columns:auto 1fr; gap:2px 14px; margin:10px 0; }}
dt {{ color:var(--mute); }} dd {{ margin:0; font-variant-numeric:tabular-nums; }}
table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
th, td {{ text-align:left; padding:4px 6px; border-top:1px solid var(--line); }}
th {{ color:var(--mute); font-weight:600; }} .num {{ font-variant-numeric:tabular-nums; white-space:nowrap; }}
.ok {{ color:var(--ok); }} .thin {{ color:var(--thin); }} .hair {{ color:var(--hair); }}
.notes {{ margin-top:20px; color:var(--mute); max-width:80ch; }}
.notes li {{ margin:4px 0; }}
</style></head><body>
<h1>Santa Cruz City tag: shape and size</h1>
<p class="lede">All three are drawn at one scale. The dashed circle is the 3 in Sharks tag, for size.
Build is the Sharks recipe: white PETG base, navy and light blue raised on top, name and number inlaid flush in the back,
0.4 nozzle.</p>
<svg width="0" height="0" style="position:absolute"><defs>
<image id="crest" href="{png}" width="1" height="1" preserveAspectRatio="none"/></defs></svg>
<div class="grid">{"".join(cards)}</div>
<ul class="notes">
<li>Widths come from the Desktop screenshot, where the crest is only 302 px wide, so they are good to about 0.2 mm.
A sharper copy of the logo tightens them and the trace.</li>
<li>The crest is traced as drawn. Details in the hairline row are left as they are and the slicer prints what it can,
the same call as the Sharks tag.</li>
<li>The back shows MAX 18 2015-2016 only as an example of the layout.</li>
</ul>
</body></html>"""
    OUT.write_text(html)
    for o in options:
        print(f'{o["key"]}: overall {o["w"]:.1f} x {o["h"]:.1f} mm, crest {o["crest_w"]:.1f} x {o["crest_h"]:.1f}, '
              f'k {o["k"]:.4f} mm/px, area {o["area"] / sharks_area * 100:.0f}% of Sharks')
    print("wrote", OUT, f"{OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
