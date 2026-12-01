"""Design review page for the kicker (plan.html): side view, side blank
layout and rib marks, all drawn from ramp.py's geometry.

Run: .venv/bin/python projects/MTB-ramp/pipeline/plan_page.py
"""
import math
import os
import sys
from pathlib import Path

os.environ["EXPORT"] = "0"
PROJ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJ))
sys.path.insert(0, str(PROJ / "pipeline"))
import ramp as r  # noqa: E402  runs the model's checks
from options_page import CSS, frac  # noqa: E402

EXTRA_CSS = """
.part{fill:var(--wood);stroke:var(--woodline);stroke-width:1.5}
.ribo{fill:var(--rib);stroke:var(--woodline);stroke-width:1.2}
.run{fill:none;stroke:var(--woodline);stroke-width:1.5;stroke-dasharray:6 4}
.waste{fill:none;stroke:var(--mute);stroke-width:1;stroke-dasharray:3 4}
.mark{stroke:var(--fly);stroke-width:1.5}
.markt{fill:var(--fly);font-size:13px;font-weight:600}
ol{padding-left:22px}li{margin:6px 0}
"""


def path(pts, X, Y, close=True):
    d = " ".join(("M" if i == 0 else "L") + f"{X(x):.1f},{Y(z):.1f}"
                 for i, (x, z) in enumerate(pts))
    return d + (" Z" if close else "")


def hdim(x0, x1, y, text, X, above=False):
    ty = y - 6 if above else y + 16
    return (f'<line class="dim" x1="{X(x0):.1f}" y1="{y:.1f}" x2="{X(x1):.1f}" y2="{y:.1f}"/>'
            f'<line class="dim" x1="{X(x0):.1f}" y1="{y - 5:.1f}" x2="{X(x0):.1f}" y2="{y + 5:.1f}"/>'
            f'<line class="dim" x1="{X(x1):.1f}" y1="{y - 5:.1f}" x2="{X(x1):.1f}" y2="{y + 5:.1f}"/>'
            f'<text class="dimt" x="{(X(x0) + X(x1)) / 2:.1f}" y="{ty:.1f}" '
            f'text-anchor="middle">{text}</text>')


def vdim(x, z0, z1, text, Y, left=False):
    anchor, tx = ("end", x - 7) if left else ("start", x + 7)
    return (f'<line class="dim" x1="{x:.1f}" y1="{Y(z0):.1f}" x2="{x:.1f}" y2="{Y(z1):.1f}"/>'
            f'<line class="dim" x1="{x - 5:.1f}" y1="{Y(z0):.1f}" x2="{x + 5:.1f}" y2="{Y(z0):.1f}"/>'
            f'<line class="dim" x1="{x - 5:.1f}" y1="{Y(z1):.1f}" x2="{x + 5:.1f}" y2="{Y(z1):.1f}"/>'
            f'<text class="dimt" x="{tx:.1f}" y="{(Y(z0) + Y(z1)) / 2 + 5:.1f}" '
            f'text-anchor="{anchor}">{text}</text>')


def elevation():
    S, padl, top = 15.0, 4.0, 17.0
    end = r.RUNNER_X0 + r.RUNNER_L
    W, H = (padl + end + 9) * S, (top + 6) * S
    X = lambda x: (padl + x) * S        # noqa: E731
    Y = lambda z: (top - z) * S         # noqa: E731
    o = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Side view of the ramp">',
         f'<line class="ground" x1="0" y1="{Y(0):.1f}" x2="{W:.0f}" y2="{Y(0):.1f}"/>',
         f'<path class="part" d="{path(r.side_pts, X, Y)}"/>']
    for pts in r.rib_outlines.values():
        o.append(f'<path class="ribo" d="{path(pts, X, Y)}"/>')
    run = [(r.RUNNER_X0, 0), (end, 0), (end, r.TWO_BY_T), (r.RUNNER_X0, r.TWO_BY_T)]
    o.append(f'<path class="run" d="{path(run, X, Y)}"/>')
    o.append(f'<path class="deck" style="stroke-width:{r.DECK_T * S:.1f};stroke-linecap:butt" '
             f'd="{path([r.curve(r.deck_a1 * i / 60, r.R - r.DECK_T / 2) for i in range(61)], X, Y, False)}"/>')
    o.append(hdim(0, end, Y(0) + 30, f"{frac(end)} in overall", X))
    o.append(hdim(0, r.NOSE_X, Y(0) + 62, f"{frac(r.NOSE_X)} in tongue", X))
    o.append(hdim(r.SIDE_END_X, end, Y(0) + 62, f"{frac(end - r.SIDE_END_X)} in tail", X))
    o.append(vdim(X(end) + 22, 0, r.deck_top_lip, f"{frac(r.deck_top_lip)} in", Y))
    o.append(f'<text class="lbl" x="{X(20):.1f}" y="{Y(7.5):.1f}">deck: your 11/32 in sheet</text>')
    o.append(f'<text class="lbl" x="{X(49):.1f}" y="{Y(3.2):.1f}">runner (outside)</text>')
    o.append(f'<text class="lbl" x="{X(2):.1f}" y="{Y(2.2):.1f}">front of the deck rests on the ground</text>')
    o.append("</svg>")
    return "\n".join(o)


def blank():
    S, padl, top = 20.0, 7.0, 15.5
    L, Hb = r.side_len, r.side_blank_h
    W, H = (padl + L + 7) * S, (top + 5) * S
    X = lambda x: (padl + x - r.NOSE_X) * S     # noqa: E731  x measured in ramp coords
    Y = lambda z: (top - z) * S                 # noqa: E731
    box = [(r.NOSE_X, 0), (r.SIDE_END_X, 0), (r.SIDE_END_X, Hb), (r.NOSE_X, Hb)]
    o = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Side blank layout">',
         f'<path class="waste" d="{path(box, X, Y)}"/>',
         f'<path class="part" d="{path(r.side_pts, X, Y)}"/>']
    back_h = r.LIP_H - r.rake_drop
    o.append(hdim(r.NOSE_X, r.SIDE_END_X, Y(0) + 28, f"{frac(L)} in", X))
    o.append(vdim(X(r.SIDE_END_X) + 60, 0, Hb, f"{frac(Hb)} in", Y))
    o.append(vdim(X(r.SIDE_END_X) + 18, 0, back_h, f"{frac(back_h)}", Y))
    o.append(vdim(X(r.NOSE_X) - 16, 0, 0.75, "3/4 in", Y, left=True))
    o.append(hdim(r.LIP_X, r.SIDE_END_X, Y(Hb) - 16, f"{frac(r.SIDE_END_X - r.LIP_X)} in", X, above=True))
    # rib center marks along the curve
    for name, from_lip, width, depth in r.RIBS:
        a = (r.LIP_S - from_lip) / r.R
        px, pz = r.curve(a)
        nx, nz = math.sin(a), -math.cos(a)
        o.append(f'<line class="mark" x1="{X(px):.1f}" y1="{Y(pz):.1f}" '
                 f'x2="{X(px + 1.2 * nx):.1f}" y2="{Y(pz + 1.2 * nz):.1f}"/>')
        o.append(f'<text class="markt" x="{X(px - 0.4):.1f}" y="{Y(pz + 0.7):.1f}" '
                 f'text-anchor="end">{frac(from_lip)}</text>')
    o.append(f'<text class="lbl" x="{X(r.NOSE_X + 2):.1f}" y="{Y(Hb - 1.6):.1f}">'
             f'offcut: the nose cleat comes out of here</text>')
    o.append("</svg>")
    return "\n".join(o)


def offsets():
    rows = []
    for d in range(0, int(r.LIP_X - r.NOSE_X) + 1, 4):
        x = r.NOSE_X + d
        rows.append((frac(d), frac(r.R - math.sqrt(r.R ** 2 - x ** 2))))
    d = r.LIP_X - r.NOSE_X
    rows.append((frac(d) + " (lip)", frac(r.LIP_H)))
    head = "".join(f"<th>{a}</th>" for a, _ in rows)
    body = "".join(f"<td>{b}</td>" for _, b in rows)
    return (f'<div class="scroll"><table><tr><th>From the nose (in)</th>{head}</tr>'
            f'<tr><th>Curve height (in)</th>{body}</tr></table></div>')


def chord_rows():
    """Stations every 4 in from the nose along the bottom edge, and how far
    the curve sits straight below a line joining its two ends."""
    x0, x1 = r.NOSE_X, r.LIP_X
    z = lambda x: r.R - math.sqrt(r.R ** 2 - x ** 2)       # noqa: E731
    z0, z1 = z(x0), r.LIP_H
    line = lambda x: z0 + (z1 - z0) * (x - x0) / (x1 - x0)  # noqa: E731
    rows = [(float(d), line(x0 + d) - z(x0 + d)) for d in range(4, int(x1 - x0), 4)]
    assert all(0 < o < 2.0 for _, o in rows)
    return x0, x1, z0, z1, z, line, rows


def chord_text():
    x0, x1, z0, z1, _, _, _ = chord_rows()
    return (f"<p><b>Easier: offsets from a straight line.</b> Mark the curve's two ends on the blank: at the "
            f"nose, {frac(z0)} in up the front edge; at the lip, {frac(x1 - x0)} in back from the nose and "
            f"{frac(z1)} in up. Join them with a straight edge. Square pencil lines up from the bottom edge every "
            f"4 in from the nose, measure straight down each one from the line by the orange number, then bend a "
            f"thin strip through the points and draw along it.</p>")


def chord_offsets():
    x0, x1, z0, z1, z, line, rows = chord_rows()
    S, padl, top = 20.0, 9.0, 14.0
    W, H = (padl + (x1 - x0) + 4) * S, (top + 3.2) * S
    X = lambda x: (padl + x - x0) * S                      # noqa: E731
    Y = lambda h: (top - h) * S                            # noqa: E731
    o = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Curve offsets from a straight line">',
         f'<path class="part" d="{path(r.side_pts, X, Y)}"/>',
         f'<line class="dim" style="stroke-dasharray:8 5;stroke-width:1.6" x1="{X(x0):.1f}" y1="{Y(z0):.1f}" '
         f'x2="{X(x1):.1f}" y2="{Y(z1):.1f}"/>']
    for d, off in rows:
        x = x0 + d
        o.append(f'<line class="mark" x1="{X(x):.1f}" y1="{Y(line(x)):.1f}" x2="{X(x):.1f}" y2="{Y(z(x)):.1f}"/>')
        o.append(f'<line class="waste" x1="{X(x):.1f}" y1="{Y(z(x)):.1f}" x2="{X(x):.1f}" y2="{Y(0):.1f}"/>')
        o.append(f'<text class="markt" x="{X(x) - 5:.1f}" y="{Y(line(x)) - 6:.1f}" '
                 f'text-anchor="end">{frac(off)}</text>')
        o.append(f'<text class="dimt" x="{X(x):.1f}" y="{Y(0) + 18:.1f}" text-anchor="middle">{frac(d)}</text>')
    o.append(f'<text class="dimt" x="{X(x0):.1f}" y="{Y(0) + 18:.1f}" text-anchor="middle">0</text>')
    o.append(f'<text class="lbl" x="{X(x0) - 8:.1f}" y="{Y(z0) + 4:.1f}" text-anchor="end">nose end, {frac(z0)} up</text>')
    o.append(f'<text class="lbl" x="{X(x1) - 4:.1f}" y="{Y(z1) - 10:.1f}" text-anchor="end">'
             f'lip end, {frac(z1)} up</text>')
    o.append("</svg>")
    head = "".join(f"<th>{frac(d)}</th>" for d, _ in rows)
    body = "".join(f"<td>{frac(off)}</td>" for _, off in rows)
    return ("\n".join(o) + f'<div class="scroll"><table><tr><th>From the nose (in)</th>{head}</tr>'
            f'<tr><th>Down from the line (in)</th>{body}</tr></table></div>')


def apex():
    """Deepest point of the arc below the straight line joining its ends:
    square to the line at its midpoint (a circle's sagitta)."""
    x0, x1, z0, z1, z, _, _ = chord_rows()
    dx, dz = x1 - x0, z1 - z0
    c = math.hypot(dx, dz)
    ux, uz = dx / c, dz / c
    nx, nz = uz, -ux                                # square to the line, toward the curve
    sag = r.R - math.sqrt(r.R ** 2 - (c / 2) ** 2)
    mx, mz = x0 + dx / 2, z0 + dz / 2
    ax, az = mx + sag * nx, mz + sag * nz
    assert abs(math.hypot(ax, az - r.R) - r.R) < 1e-6, "apex not on the arc"
    return dict(x0=x0, x1=x1, z0=z0, z1=z1, c=c, half=c / 2, sag=sag, ux=ux, uz=uz, nx=nx, nz=nz,
                mx=mx, mz=mz, ax=ax, az=az, deg=math.degrees(math.atan2(dz, dx)))


def apex_text():
    a = apex()
    return (f"<p><b>Three points for a flexible strip.</b> Draw the straight line between the curve's two ends "
            f"as above; it is {frac(a['c'])} in long. Mark its middle, {frac(a['half'])} in from either end. "
            f"From that mark, square off the line toward the bottom edge and measure {frac(a['sag'])} in: that "
            f"is the apex, the deepest point of the arc. Bend the strip through the nose end, the apex and the "
            f"lip end, and check it against the 4 in offsets above.</p>")


def apex_drawing():
    a = apex()
    S, padl, top = 20.0, 9.0, 14.0
    W, H = (padl + (a["x1"] - a["x0"]) + 4) * S, (top + 1.5) * S
    X = lambda x: (padl + x - a["x0"]) * S                 # noqa: E731
    Y = lambda h: (top - h) * S                            # noqa: E731
    x0, z0, x1, z1 = a["x0"], a["z0"], a["x1"], a["z1"]
    o = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Apex of the arc from the straight line">',
         f'<path class="part" d="{path(r.side_pts, X, Y)}"/>',
         f'<line class="dim" style="stroke-dasharray:8 5;stroke-width:1.6" x1="{X(x0):.1f}" y1="{Y(z0):.1f}" '
         f'x2="{X(x1):.1f}" y2="{Y(z1):.1f}"/>',
         f'<line class="mark" style="stroke-width:2.2" x1="{X(a["mx"]):.1f}" y1="{Y(a["mz"]):.1f}" '
         f'x2="{X(a["ax"]):.1f}" y2="{Y(a["az"]):.1f}"/>']
    for px, pz in ((x0, z0), (a["ax"], a["az"]), (x1, z1)):
        o.append(f'<circle cx="{X(px):.1f}" cy="{Y(pz):.1f}" r="5" fill="var(--fly)"/>')
    # dimension along the line, offset 1.3 in above it: nose end to the middle
    off = 1.3
    p0 = (x0 - off * a["nx"], z0 - off * a["nz"])
    p1 = (a["mx"] - off * a["nx"], a["mz"] - off * a["nz"])
    o.append(f'<line class="dim" x1="{X(p0[0]):.1f}" y1="{Y(p0[1]):.1f}" x2="{X(p1[0]):.1f}" y2="{Y(p1[1]):.1f}"/>')
    for (qx, qz), (bx, bz) in ((p0, (x0, z0)), (p1, (a["mx"], a["mz"]))):
        o.append(f'<line class="dim" x1="{X(qx):.1f}" y1="{Y(qz):.1f}" x2="{X(bx):.1f}" y2="{Y(bz):.1f}"/>')
    tx, tz = (p0[0] + p1[0]) / 2 - 0.3 * a["nx"], (p0[1] + p1[1]) / 2 - 0.3 * a["nz"]
    o.append(f'<text class="dimt" text-anchor="middle" transform="translate({X(tx):.1f},{Y(tz):.1f}) '
             f'rotate({-a["deg"]:.1f})">{frac(a["half"])} in along the line (the middle)</text>')
    o.append(f'<text class="markt" x="{X(a["ax"]) + 10:.1f}" y="{Y(a["az"]) + 22:.1f}">apex: {frac(a["sag"])} in, '
             f'square to the line</text>')
    o.append(f'<text class="lbl" x="{X(x0) - 8:.1f}" y="{Y(z0) + 4:.1f}" text-anchor="end">nose end, {frac(z0)} up</text>')
    o.append(f'<text class="lbl" x="{X(x1) - 4:.1f}" y="{Y(z1) - 12:.1f}" text-anchor="end">'
             f'lip end, {frac(z1)} up</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    s = r.SUMMARY
    L, Wd, Hh = s["overall L x W x H (in)"]
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kicker ramp plan</title><style>{CSS}{EXTRA_CSS}</style></head><body><main>
<h1>Kicker ramp: the design</h1>
<p class="sub">Option B, built around your 2 ft x 4 ft sheet of 11/32 in plywood. Drawn from the CAD model.</p>
<section class="card">
  <div class="nums">
    <div><b>{frac(r.deck_top_lip)} in</b><span>lip height</span></div>
    <div><b>{s["takeoff angle (deg)"]:.0f} degrees</b><span>takeoff angle</span></div>
    <div><b>{frac(L)} x {frac(Wd)} x {frac(Hh)} in</b><span>overall, with runners</span></div>
    <div><b>about {s["weight (lb)"]:.0f} lb</b><span>estimated weight</span></div>
  </div>
  {elevation()}
  <p>The deck is the whole sheet, uncut. Two 3/4 in plywood sides carry seven cross pieces; the deck
  never spans more than {frac(s["max deck span (in)"])} in between them. The first 12 in of the deck is a
  tongue that rests on the ground, so there is no thin wooden point to break off.</p>
  <p>Two 2x4 runners lie flat outside the sides and stick out behind. They are there because a wheel
  on the lip pushes down and back along a line that lands about {frac(r.push_x - r.SIDE_END_X)} in behind
  the sides; without the runners the ramp would flip backward. The runners reach
  {frac(s["tip margin (in)"])} in past that point.</p>
</section>
<section class="card">
  <h2>Side blank: cut two, {frac(r.side_len)} x {frac(r.side_blank_h)} in, from 3/4 in plywood</h2>
  {blank()}
  <p><b>Curve:</b> an 8 ft radius. Easiest with a trammel: a strip of wood with a nail and a pencil
  hole 96 in apart. Put the nail 96 in straight above the bottom edge line, at a point
  {frac(r.NOSE_X)} in in front of the nose, and swing the pencil across the blank. Or plot these heights
  above the bottom edge and join them with a bent strip:</p>
  {offsets()}
  {chord_text()}
  {chord_offsets()}
  {apex_text()}
  {apex_drawing()}
  <p><b>Back corner:</b> from the lip, cut down to a point {frac(r.SIDE_END_X - r.LIP_X)} in back and
  {frac(r.LIP_H - r.rake_drop)} in up from the bottom, so the last rib is fully covered.</p>
  <p><b>Orange marks:</b> the center of each cross piece, measured along the curve from the lip with a
  tape bent to the edge. The five nearest the lip are 2x4s on edge, the next is a 2x4 on the flat, the
  last is the 3/4 in plywood cleat. Each one sits square to the curve with its top flush with it.</p>
</section>
<section class="card">
  <h2>How it goes together</h2>
  <ol>
    <li>Cut the two side blanks, screw them together face to face, cut the curve and the back corner
    through both at once, and sand the curve fair. Mark the cross piece centers on both.</li>
    <li>Cut six 2x4 ribs and the plywood cleat to the deck width less the two sides (about 22-1/4 in;
    measure your sheet and your plywood). Cut two 27 in runners.</li>
    <li>Glue and screw the cross pieces between the sides, tops flush with the curve: two 2-1/2 in
    screws through the side into each end, pilot holes first.</li>
    <li>Glue and screw a runner flat against the outside of each side, flush with the ground, starting
    17-1/2 in forward of the back edge. Drive the 2-1/2 in screws from inside, between the ribs.</li>
    <li>Lay the sheet on with its back edge at the lip. Screw it down starting at the lip and working
    toward the nose, one cross piece at a time, so the bend goes in gradually: 1-5/8 in screws every
    6 in, countersunk, and 1 in screws into the cleat. Run a row into each side edge as well, from the lip down to the 2x4 on the flat; below that the side
    is too low to take a screw.</li>
    <li>Sand a long bevel on the top front edge of the deck. Paint or seal every face and edge; add
    grit to the deck coat. Glue rubber under the runners and sides so it cannot slide on pavement.</li>
  </ol>
</section>
<section class="card">
  <h2>Shopping, beyond your sheet</h2>
  <div class="scroll"><table>
  <tr><th>3/4 in plywood</th><td>One 2 ft x 4 ft panel, exterior grade: both sides and the cleat.</td></tr>
  <tr><th>2x4</th><td>Two 8 ft boards: three ribs and one runner from each.</td></tr>
  <tr><th>Screws</th><td>#8 exterior: about 60 at 1-5/8 in, 40 at 2-1/2 in, 6 at 1 in.</td></tr>
  <tr><th>Other</th><td>Exterior wood glue, exterior paint with grit, an old inner tube for the rubber.</td></tr>
  </table></div>
</section>
</main></body></html>"""
    out = PROJ / "plan.html"
    out.write_text(html)
    print("wrote", out)


if __name__ == "__main__":
    main()
