#!/usr/bin/env python
"""Build cutlist.html, the shop page: hero image from the CAD viewer, side
view, cut list with a drawing per row, shopping list, then the assembly
order with a viewer image per step. Inches only. Then make_pdf.py.

Re-run after ramp.py and pipeline/shots.py (viewer open).
Usage: .venv/bin/python projects/MTB-ramp/pipeline/make_shop_page.py
"""
import html
import sys
from datetime import date
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJ / "pipeline"))
import plan_page as pp  # noqa: E402  imports ramp (runs its checks)
from options_page import CSS, frac  # noqa: E402
from shots import STEPS  # noqa: E402

r = pp.r

PAGE_CSS = """
.hero img,.step img,.exp img{width:100%;height:auto;display:block;background:#fff;border-radius:8px}
.row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);gap:8px 20px;
padding:14px 0;border-top:1px solid var(--line);align-items:start}
.row:first-of-type{border-top:0}
.row h3{margin:0;font-size:1.05rem}
.size{font-size:1.15rem;font-weight:700;font-variant-numeric:tabular-nums}
.row label{display:flex;gap:10px;align-items:flex-start;cursor:pointer}
.row input{width:20px;height:20px;margin-top:3px;flex:none}
.note{color:var(--mute);font-size:.95rem}
.step{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:8px 20px;
padding:16px 0;border-top:1px solid var(--line);align-items:start}
.step h3{margin:0 0 4px;font-size:1.05rem}
.warn{border-left:4px solid var(--fly);padding:2px 0 2px 12px}
@media (max-width:640px){.row,.step{grid-template-columns:1fr}}
@media print{
  @page{size:letter;margin:.5in .5in .6in}
  :root{--bg:#fff;--ink:#000;--mute:#444;--card:#fff;--line:#bbb;--wood:#e3c08a;
  --woodline:#8a6a3a;--rib:#c79a5b;--deck:#3b2a14;--accent:#0a6b5c;--fly:#c2410c}
  body{font-size:11pt}
  main{max-width:none;padding:0}
  .card{border:0;padding:0;margin:0 0 14px}
  .row input,.pdf{display:none!important}
  .row,.step,.keep{break-inside:avoid}
  .big{break-before:page}
  .hero img{max-height:4.2in;width:auto;margin:0 auto}
  .step img{max-height:2.9in;width:auto}
  .exp img{max-height:4in;width:auto;margin:0 auto}
}
"""


def rect_svg(length, width, len_text, wid_text):
    S = 420 / max(length, 24)
    w, h = length * S, max(width * S, 10)
    return (f'<svg viewBox="-70 -14 {w + 90:.0f} {h + 46:.0f}" role="img" aria-label="blank">'
            f'<rect class="part" x="0" y="0" width="{w:.1f}" height="{h:.1f}"/>'
            f'<line class="dim" x1="0" y1="{h + 12:.1f}" x2="{w:.1f}" y2="{h + 12:.1f}"/>'
            f'<text class="dimt" x="{w / 2:.1f}" y="{h + 29:.1f}" text-anchor="middle">{len_text}</text>'
            f'<text class="dimt" x="-8" y="{h / 2 + 5:.1f}" text-anchor="end">{wid_text}</text></svg>')


# (id, qty, name, size text, note, drawing) grouped by material in cutting order
RIB = frac(r.RIB_L)
GROUPS = [
    ("3/4 in plywood, one 2 ft x 4 ft panel (measure its thickness)", [
        ("side", 2, "Side", f"3/4 x {frac(r.side_blank_h)} x {frac(r.side_len)}",
         "Blank size. Rip the panel in half lengthwise first, then cut the curve and the raked back corner "
         "through both blanks stacked. Orange marks are the cross piece centers, measured along the curve "
         "from the lip.", pp.blank()),
        ("cleat", 1, "Nose cleat", f"3/4 x 1-1/2 x about {RIB} (measure)",
         "From the offcut. Length is the deck width less the two sides.",
         rect_svg(r.RIB_L, 1.5, f"about {RIB} (measure)", "1-1/2")),
    ]),
    ("2x4, two 8 ft boards", [
        ("rib", 6, "Rib", f"1-1/2 x 3-1/2 x about {RIB} (measure)",
         "Same length as the cleat. Five go in on edge, one on the flat. Three ribs and one runner come out "
         "of each board.", rect_svg(r.RIB_L, 3.5, f"about {RIB} (measure)", "3-1/2")),
        ("runner", 2, "Runner", f"1-1/2 x 3-1/2 x {frac(r.RUNNER_L)}",
         "Flat on the ground outside each side.", rect_svg(r.RUNNER_L, 3.5, frac(r.RUNNER_L), "3-1/2")),
    ]),
    ("11/32 in plywood, your 2 ft x 4 ft sheet", [
        ("deck", 1, "Deck", "the whole sheet, no cuts",
         "Bent along its length, good face up. Check its stamp for an exterior rating before the ramp "
         "lives outside.", rect_svg(r.DECK_L, r.DECK_W, "4 ft (bends this way)", "2 ft")),
    ]),
]
SHOP = [
    ("3/4 in plywood", "one 2 ft x 4 ft panel, exterior grade"),
    ("2x4", "two 8 ft boards, straight and dry"),
    ("#8 x 1-5/8 in exterior screws", "about 60: deck to ribs and sides"),
    ("#8 x 2-1/2 in exterior screws", "about 40: sides into rib ends and runners"),
    ("#8 x 1 in exterior screws", "6: deck into the nose cleat"),
    ("Exterior wood glue", "rib ends and runners"),
    ("Exterior paint or sealer, with grit", "1 quart; every face and edge"),
    ("Old bike inner tube", "cut into strips for under the runners and sides"),
]


def main():
    s = r.SUMMARY
    L, Wd, Hh = s["overall L x W x H (in)"]
    groups = ""
    for title, rows in GROUPS:
        body = ""
        for pid, qty, name, size, note, dwg in rows:
            wide = ' style="grid-template-columns:1fr"' if pid == "side" else ""
            body += (f'<div class="row"{wide}><div><label><input type="checkbox" data-k="{pid}">'
                     f'<span><h3>{qty} x {name}</h3><div class="size">{size}</div></span></label>'
                     f'<p class="note">{html.escape(note)}</p></div><div>{dwg}</div></div>')
        groups += f'<section class="card keep"><h2>{title}</h2>{body}</section>'
    shop = "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in SHOP)
    steps = ""
    for i, (stem, title, _, text) in enumerate(STEPS, 1):
        steps += (f'<div class="step"><div><h3>{i}. {title}</h3><p>{html.escape(text)}</p></div>'
                  f'<div><img src="images/assembly/{stem}.png" alt="step {i}: {title}"></div></div>')
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kicker ramp shop page</title><style>{CSS}{pp.EXTRA_CSS}{PAGE_CSS}</style></head><body><main>
<h1>Kids' kicker ramp</h1>
<p class="sub">Portable mountain bike kicker built around a 2 ft x 4 ft sheet of 11/32 in plywood. All sizes
in inches. {date.today().isoformat()}. <a class="pdf" href="cutlist.pdf">PDF</a></p>
<section class="card hero"><img src="images/hero.png" alt="the finished ramp, from the CAD viewer"></section>
<section class="card keep">
  <div class="nums">
    <div><b>{frac(r.deck_top_lip)} in</b><span>lip height</span></div>
    <div><b>{s["takeoff angle (deg)"]:.0f} degrees</b><span>takeoff angle</span></div>
    <div><b>{frac(L)} x {frac(Wd)} x {frac(Hh)} in</b><span>overall, with runners</span></div>
    <div><b>about {s["weight (lb)"]:.0f} lb</b><span>estimated weight</span></div>
  </div>
  {pp.elevation()}
  <p class="warn">Sized for kids. One layer of 11/32 in plywood on ribs about 5 in apart is not rated for an
  adult rider. Use it on level ground with a clear, flat run-out.</p>
</section>
<h2 class="big">Cut list</h2>
{groups}
<section class="card keep">
  <h2>Laying out the side curve</h2>
  <p>An 8 ft radius. Easiest with a trammel: a strip of wood with a nail and a pencil hole 96 in apart. Put
  the nail 96 in straight above the bottom edge line, at a point {frac(r.NOSE_X)} in in front of the nose,
  and swing the pencil across the blank. Or plot these heights above the bottom edge and join them with a
  bent strip:</p>
  {pp.offsets()}
  {pp.chord_text()}
  {pp.chord_offsets()}
  {pp.apex_text()}
  {pp.apex_drawing()}
  <p>Back corner: from the lip, cut down to a point {frac(r.SIDE_END_X - r.LIP_X)} in back and
  {frac(r.LIP_H - r.rake_drop)} in up from the bottom.</p>
</section>
<section class="card keep"><h2>Shopping, beyond your sheet</h2>
<div class="scroll"><table>{shop}</table></div></section>
<h2 class="big">Assembly</h2>
<section class="card exp keep"><img src="images/assembly/exploded.png" alt="the ramp pulled apart">
<p class="note">Pulled apart: the deck lifted, the sides and runners moved outward, the seven cross pieces
in between.</p></section>
<section class="card">{steps}</section>
</main>
<script>
document.querySelectorAll('input[data-k]').forEach(function(b){{
  var k='mtb-ramp-'+b.dataset.k;
  try{{b.checked=localStorage.getItem(k)==='1'}}catch(e){{}}
  b.addEventListener('change',function(){{try{{localStorage.setItem(k,b.checked?'1':'0')}}catch(e){{}}}});
}});
</script></body></html>"""
    out = PROJ / "cutlist.html"
    out.write_text(page)
    print("wrote", out)


if __name__ == "__main__":
    main()
