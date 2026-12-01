"""Draw the kicker shape options to scale as one HTML page (options.html).

Every option bends the same deck: the 11/32 in handy panel, 47-3/4 in long.
Run: .venv/bin/python projects/MTB-ramp/pipeline/options_page.py
"""
import math
from pathlib import Path

DECK_LEN = 47.75      # in, measured along the curve (actual handy panel length)
DECK_T = 0.322        # in, actual 11/32 panel
RIB_OC = 6.0          # in, rib spacing along the deck
G = 386.1             # in/s^2
MPH = 17.6            # in/s per mph
WHEEL_D = 24.0        # 24 in wheel kids bike
WHEELBASE = 38.0

OPTIONS = [
    dict(key="A", name="Low and mellow", radius=120.0, entry=0.0,
         note="Gentlest curve, easiest bend for the plywood. A first-jump ramp; "
              "confident kids may outgrow it in a season."),
    dict(key="B", name="Middle (recommended)", radius=96.0, entry=0.0,
         note="The size class of the Ninja Turbo Kicker and MTB Hopper Intro. "
              "Real air without a steep lip. The 8 ft curve is close to the tightest "
              "this plywood bends dry, so it goes on slowly, screwed rib by rib."),
    dict(key="C", name="Tall, Hopper style", radius=138.0, entry=10.0,
         note="Same lip angle as B but 4 in taller, because the deck leaves the "
              "ground at 10 degrees instead of flush. That kink at the bottom is a "
              "bump at kid speeds, and the extra height asks for more commitment."),
]


def profile(radius, entry_deg, n=60):
    """Deck top surface points (x, y) from the leading edge to the lip."""
    a0 = math.radians(entry_deg)
    pts = []
    for i in range(n + 1):
        s = DECK_LEN * i / n
        a = a0 + s / radius
        x = radius * (math.sin(a) - math.sin(a0))
        y = radius * (math.cos(a0) - math.cos(a))
        pts.append((x, y, a))
    return pts


def flight(h, lip, mph):
    v = mph * MPH
    vx, vy = v * math.cos(lip), v * math.sin(lip)
    t = (vy + math.sqrt(vy * vy + 2 * G * h)) / G
    return vx, vy, t


def frac(x):
    """Inches to the nearest 1/8 as text."""
    e = round(x * 8)
    w, r = divmod(e, 8)
    if r == 0:
        return f"{w}"
    g = math.gcd(r, 8)
    return f"{w}-{r // g}/{8 // g}" if w else f"{r // g}/{8 // g}"


def svg(opt):
    pts = profile(opt["radius"], opt["entry"])
    run, h, lip = pts[-1]
    S = 5.0                                  # px per inch
    lead = 56.0                              # ground shown before the ramp
    vx, vy, t = flight(h, lip, 10)
    land = run + vx * t
    width = lead + 150.0                     # fixed, so every option shares one scale
    top = 44.0                               # in of headroom above ground
    W, H = width * S, (top + 9) * S

    def X(x):
        return (lead + x) * S

    def Y(y):
        return (top - y) * S

    out = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" '
           f'aria-label="Side view of option {opt["key"]}">']
    # ground
    out.append(f'<line class="ground" x1="0" y1="{Y(0):.1f}" x2="{W:.0f}" y2="{Y(0):.1f}"/>')
    # side panel
    d = f'M{X(0):.1f},{Y(0):.1f} ' + " ".join(f'L{X(x):.1f},{Y(y):.1f}' for x, y, _ in pts)
    d += f' L{X(run):.1f},{Y(0):.1f} Z'
    out.append(f'<path class="side" d="{d}"/>')
    # ribs: 2x4 on edge, top face on the underside of the deck
    s = 1.5
    ribs = []
    while s < DECK_LEN - 1.0:
        ribs.append(s)
        s += RIB_OC
    ribs.append(DECK_LEN - 0.75)
    a0 = math.radians(opt["entry"])
    R = opt["radius"]
    for s in ribs:
        a = a0 + s / R
        cx = R * (math.sin(a) - math.sin(a0))
        cy = R * (math.cos(a0) - math.cos(a))
        # rectangle 1.5 along the deck, 3.5 deep, below the deck
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = math.sin(a), -math.cos(a)
        depth = min(3.5, max(0.0, cy / max(math.cos(a), 0.2)))
        if depth < 0.7:
            continue
        c = [(cx - 0.75 * ux, cy - 0.75 * uy),
             (cx + 0.75 * ux, cy + 0.75 * uy),
             (cx + 0.75 * ux + depth * nx, cy + 0.75 * uy + depth * ny),
             (cx - 0.75 * ux + depth * nx, cy - 0.75 * uy + depth * ny)]
        out.append('<polygon class="rib" points="' +
                   " ".join(f'{X(x):.1f},{Y(y):.1f}' for x, y in c) + '"/>')
    # deck
    d = " ".join(("M" if i == 0 else "L") + f'{X(x):.1f},{Y(y):.1f}'
                 for i, (x, y, _) in enumerate(pts))
    out.append(f'<path class="deck" d="{d}"/>')
    # flight path of a wheel contact point at 10 mph
    fp = []
    for i in range(41):
        tt = t * i / 40
        fp.append((run + vx * tt, h + vy * tt - 0.5 * G * tt * tt))
    d = " ".join(("M" if i == 0 else "L") + f'{X(x):.1f},{Y(y):.1f}'
                 for i, (x, y) in enumerate(fp))
    out.append(f'<path class="flight" d="{d}"/>')
    out.append(f'<text class="lbl" x="{X(run + vx * t * 0.55):.1f}" '
               f'y="{Y(h + vy * vy / (2 * G) + 4):.1f}" text-anchor="middle">'
               f'wheel path at 10 mph, about {vx * t / 12:.0f} ft</text>')
    # bike: 24 in wheels approaching
    r = WHEEL_D / 2
    bx = -lead + r + 4
    for wx in (bx, bx + WHEELBASE):
        out.append(f'<circle class="wheel" cx="{X(wx):.1f}" cy="{Y(r):.1f}" r="{r * S:.1f}"/>')
    bb = (bx + 16, r - 1)                    # bottom bracket
    seat = (bx + 11, r + 15)
    head = (bx + WHEELBASE - 7, r + 14)
    frame = [((bx, r), bb), (bb, seat), (seat, head), (head, bb),
             ((bx, r), seat), (head, (bx + WHEELBASE, r)),
             (head, (head[0] - 2, head[1] + 5)), (seat, (seat[0] - 1.5, seat[1] + 4))]
    for (x1, y1), (x2, y2) in frame:
        out.append(f'<line class="frame" x1="{X(x1):.1f}" y1="{Y(y1):.1f}" '
                   f'x2="{X(x2):.1f}" y2="{Y(y2):.1f}"/>')
    out.append(f'<text class="lbl" x="{X(bx + WHEELBASE / 2):.1f}" y="{Y(r + 23):.1f}" '
               f'text-anchor="middle">24 in wheel bike</text>')
    # height dimension
    hx = X(run) + 16
    out.append(f'<line class="dim" x1="{hx:.1f}" y1="{Y(0):.1f}" x2="{hx:.1f}" y2="{Y(h):.1f}"/>')
    out.append(f'<text class="dimt" x="{hx + 6:.1f}" y="{Y(h / 2) + 4:.1f}">{frac(h)} in</text>')
    # run dimension
    ry = Y(0) + 22
    out.append(f'<line class="dim" x1="{X(0):.1f}" y1="{ry:.1f}" x2="{X(run):.1f}" y2="{ry:.1f}"/>')
    out.append(f'<text class="dimt" x="{X(run / 2):.1f}" y="{ry + 16:.1f}" '
               f'text-anchor="middle">{frac(run)} in on the ground</text>')
    out.append('</svg>')
    stats = dict(h=h, run=run, lip=math.degrees(lip), dist=vx * t / 12,
                 peak=(h + vy * vy / (2 * G)))
    return "\n".join(out), stats


CSS = """
:root{--bg:#f6f4ef;--ink:#1f2328;--mute:#5d6570;--card:#fff;--line:#d9d4c8;
--wood:#e3c08a;--woodline:#8a6a3a;--rib:#c79a5b;--deck:#3b2a14;--accent:#0a6b5c;--fly:#c2410c}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e8e6e1;--mute:#a0a7b0;
--card:#1e2125;--line:#33383f;--wood:#6b5330;--woodline:#c9a56b;--rib:#8a6a3a;
--deck:#f0d9b0;--accent:#4fd1b8;--fly:#fb923c}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1000px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:1.6rem;margin:0 0 4px}
h2{font-size:1.15rem;margin:0}
p{margin:8px 0}
.sub{color:var(--mute)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:16px;margin:18px 0}
.card.rec{border:2px solid var(--accent)}
.head{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:baseline}
.key{font-weight:700;color:var(--accent)}
.nums{display:flex;flex-wrap:wrap;gap:6px 22px;margin:8px 0 2px;font-variant-numeric:tabular-nums}
.nums b{font-size:1.1rem}
.nums span{color:var(--mute);font-size:.9rem;display:block}
svg{width:100%;height:auto;display:block;margin-top:8px}
.ground{stroke:var(--mute);stroke-width:2}
.side{fill:var(--wood);stroke:var(--woodline);stroke-width:1.5}
.rib{fill:var(--rib);stroke:var(--woodline);stroke-width:1}
.deck{fill:none;stroke:var(--deck);stroke-width:4;stroke-linecap:round}
.flight{fill:none;stroke:var(--fly);stroke-width:2;stroke-dasharray:7 6}
.wheel{fill:none;stroke:var(--ink);stroke-width:2.5}
.frame{stroke:var(--ink);stroke-width:2.5;stroke-linecap:round}
.dim{stroke:var(--accent);stroke-width:1.5}
.dimt{fill:var(--accent);font-size:15px;font-weight:600}
.lbl{fill:var(--mute);font-size:14px}
table{border-collapse:collapse;width:100%;font-size:.95rem}
td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
.scroll{overflow-x:auto}
"""


def main():
    cards = []
    for o in OPTIONS:
        drawing, st = svg(o)
        rec = " rec" if "recommended" in o["name"] else ""
        entry = "flush with the ground" if o["entry"] == 0 else f'{o["entry"]:.0f} degree kink'
        cards.append(f"""
<section class="card{rec}">
  <div class="head"><h2><span class="key">Option {o["key"]}</span> {o["name"]}</h2></div>
  <div class="nums">
    <div><b>{frac(st["h"])} in</b><span>lip height</span></div>
    <div><b>{st["lip"]:.0f} degrees</b><span>takeoff angle</span></div>
    <div><b>{o["radius"] / 12:.1f} ft</b><span>curve radius</span></div>
    <div><b>{entry}</b><span>bottom edge</span></div>
    <div><b>about {st["dist"]:.0f} ft</b><span>jump at 10 mph</span></div>
  </div>
  {drawing}
  <p>{o["note"]}</p>
</section>""")
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kicker ramp options</title><style>{CSS}</style></head><body><main>
<h1>Kicker ramp: pick a shape</h1>
<p class="sub">Three shapes for the same deck, your 2 ft x 4 ft sheet of 11/32 in plywood bent
along its length. All drawn at one scale with a 24 in wheel kids bike. The dashed line is a rough
wheel path at 10 mph onto flat ground; real jumps vary with the rider.</p>
{"".join(cards)}
<section class="card">
  <h2>The same on every option</h2>
  <div class="scroll"><table>
  <tr><th>Deck</th><td>Your 11/32 in sheet, one layer, 24 in wide. Enough for kids on ribs 6 in apart
  (a published single 9 mm deck build uses ribs about 5 in apart).</td></tr>
  <tr><th>Sides</th><td>Two curved sides cut from 3/4 in plywood (a 2 ft x 4 ft panel makes both).</td></tr>
  <tr><th>Ribs</th><td>2x4s on edge between the sides, 6 in apart, doubled at the lip, one right behind the bottom edge.</td></tr>
  <tr><th>Bottom edge</th><td>Fully backed and capped with a metal threshold strip so the thin plywood does not chip.</td></tr>
  <tr><th>Tipping</th><td>A kicker this short wants to flip backward as the bike leaves. The base gets a brace or a foot behind the lip.</td></tr>
  <tr><th>Carrying</th><td>Rigid, not folding. A hand slot in each side.</td></tr>
  </table></div>
</section>
</main></body></html>"""
    out = Path(__file__).resolve().parents[1] / "options.html"
    out.write_text(html)
    for o in OPTIONS:
        _, st = svg(o)
        print(o["key"], {k: round(v, 2) for k, v in st.items()})
    print("wrote", out)


if __name__ == "__main__":
    main()
