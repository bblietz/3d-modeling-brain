#!/usr/bin/env python3
"""Design-stage options page for the Sonos Beam wall mount -> options.html, one self-contained file.

Nothing here reads or claims a print file: the page is what Brian picks from before anything is exported.
Every number comes from beam_mount.py, concepts.py, scenes.py or the few named constants below; the pictures
come from scenes.py. The live drawing's script gets its constants as one JSON object (K) and retypes none.

Run from the vault root after concepts.py and scenes.py:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/options_page.py
"""
import base64
import json
import math
import sys
from pathlib import Path

import trimesh
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beam_mount as bm  # noqa: E402
import concepts as cx  # noqa: E402
import scenes as sc  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
IMAGES = PROJECT / "images"
OUT = PROJECT / "options.html"
FILAMENTS = Path.home() / ".config/BambuStudio/system/BBL/filament"

ROUND = "round 1 (2026-12-11)"
SPARE = 1.0                                   # mm kept in hand when a gap is sized for a plug; with it the design's own 45 mm plug needs exactly the 50 mm gap
SLIDERS = {"gap": (22, 60, 1), "plug": (25, 60, 1), "cable": (4, 8, 0.5)}   # min, max, step of the live drawing
TABLE_PLUGS = (30, 35, 40, 45, 50)
PRESETS = {"petg": "Bambu PETG Basic @BBL X2D", "asa": "Bambu ASA @BBL X2D"}
BED = 256                                     # the X2D's bed, mm
N_PER_LB = 4.448


def n(x):
    return f"{x:g}"


def mm_in(x):
    return f"{x:g} mm ({sc.inches(x)})"


def img(name, alt, cls=""):
    path = IMAGES / name
    w, h = Image.open(path).size
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} src="data:image/png;base64,{data}" alt="{alt}" width="{w}" height="{h}" loading="lazy">'


def figure(name, alt, caption):
    return f"<figure>{img(name, alt)}<figcaption>{caption}</figcaption></figure>"


def density(preset):
    """filament_density of a Bambu system preset, following `inherits`."""
    name = preset
    while name:
        d = json.loads((FILAMENTS / f"{name}.json").read_text())
        if "filament_density" in d:
            v = d["filament_density"]
            return float(v[0] if isinstance(v, list) else v)
        name = d.get("inherits")
    raise SystemExit(f"no filament_density for {preset}")


def cm3(path):
    return trimesh.load(path).volume / 1000.0


def grams(volume_cm3, preset):
    return int(round(volume_cm3 * density(preset) / 10.0) * 10)


def option(group, value, say, title, body, picture="", recommended=False, extra=""):
    """One choice card: a real radio button, its label stretched over the whole card."""
    tag = '<span class="tag">Recommended</span>' if recommended else '<span class="tag plain">Option</span>'
    return f"""<div class="card opt">
  <div class="tags">{tag}<span class="tag picked">Picked</span></div>
  <h3><input type="radio" name="{group}" id="{group}-{value}" value="{value}" data-say="{say}" autocomplete="off"{" checked" if recommended else ""}>
    <label for="{group}-{value}">{title}</label></h3>
  {picture}
  <ul>{"".join(f"<li>{line}</li>" for line in body)}</ul>{extra}
</div>"""


def slider(key, label, start):
    lo, hi, step = SLIDERS[key]
    return f"""<div class="slider">
  <label for="s-{key}"><span>{label}</span><output id="o-{key}" for="s-{key}"></output></label>
  <input type="range" id="s-{key}" min="{n(lo)}" max="{n(hi)}" step="{n(step)}" value="{n(start)}" autocomplete="off">
</div>"""


def field(key, label, design):
    return f"""<div class="field"><label for="m-{key}">{label}</label>
  <input type="number" id="m-{key}" inputmode="decimal" min="0" step="0.1" placeholder="{n(design)}" autocomplete="off"></div>"""


def build():
    two, one = bm.stresses(), bm.stresses(under_wall=cx.FLAT_UNDER, under_tip=cx.FLAT_UNDER)
    room = cx.bend_room(bm.GAP, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)
    slim_room = cx.bend_room(cx.SLIM_GAP, cx.SLIM_PLUG_LEN, cx.SLIM_CABLE_D, cx.SLIM_BEND_R)
    slim_short = -cx.bend_room(cx.SLIM_GAP, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)
    plug_out = bm.PLUG_LEN - bm.RECESS_DEPTH
    front, slim_front = bm.GAP + bm.BEAM_D, cx.SLIM_GAP + bm.BEAM_D
    open_wall = bm.HOLE_SPACING - bm.ARM_W
    slot_lo, slot_hi = bm.HOLE_SPACING - 2 * bm.SLOT, bm.HOLE_SPACING + 2 * bm.SLOT
    tilt = round(bm.BEAM_W / bm.HOLE_SPACING)                      # 1 mm between the arms, across the speaker's length
    need = lambda plug: plug - bm.RECESS_DEPTH + bm.BEND_R + bm.CABLE_D / 2 + SPARE
    need_mm = lambda plug: math.ceil(need(plug) - 1e-9)             # the gap to ask for, in whole millimetres
    left = lambda plug: cx.bend_room(bm.GAP, plug, bm.CABLE_D, bm.BEND_R)
    arm_size = trimesh.load(sc.ARM_PRINT).extents
    guide_size = trimesh.load(sc.GUIDE_STL).extents
    one_size = trimesh.load(sc.ONE_PIECE).extents
    volume = 2 * cm3(sc.ARM_PRINT) + cm3(sc.GUIDE_STL)             # two arms plus the guide, printed solid
    g_petg, g_asa = grams(volume, PRESETS["petg"]), grams(volume, PRESETS["asa"])
    pull = two["top_screw_tension_N"]

    K = {
        "gap": bm.GAP, "slim": cx.SLIM_GAP, "bendFactor": bm.BEND_R / bm.CABLE_D, "spare": SPARE,
        "recessDepth": bm.RECESS_DEPTH, "beamD": bm.BEAM_D, "bodyTop": sc.BODY_TOP, "recessTop": sc.RECESS_TOP,
        "portUp": sc.PORT_UP, "plugT": sc.PLUG_T, "footY": bm.FOOT_Y, "footW": bm.FOOT_W, "footH": bm.FOOT_STANDOFF,
        "plateT": bm.PLATE_T, "plateTop": bm.PLATE_TOP, "padH": bm.PAD_H, "padHalf": bm.PAD_HALF, "nose": bm.NOSE,
        "holeFromRear": bm.HOLE_FROM_REAR, "underWall": bm.UNDER_WALL, "underTip": bm.UNDER_TIP, "rInside": bm.R_INSIDE,
        "sonos": sc.SONOS_MOUNT_GAP,
    }
    assert bm.y_hole(bm.GAP) == bm.GAP + bm.HOLE_FROM_REAR and bm.y_tip(bm.GAP) == bm.y_hole(bm.GAP) + bm.PAD_HALF + bm.NOSE, "the live drawing's arm rule is out of date"

    rows = "".join(
        f'<tr><td class="num">{n(p)} mm</td><td class="num">{n(need_mm(p))} mm</td>'
        f'<td class="num">{f"{n(left(p))} mm to spare" if left(p) >= 0 else f"{n(-left(p))} mm short"}</td></tr>' for p in TABLE_PLUGS)

    gap_cards = option("gap", n(bm.GAP), n(bm.GAP), f"{mm_in(bm.GAP)} gap", [
        f"Fits an ordinary HDMI cable: a plug up to {n(bm.PLUG_LEN)} mm long on a cable {n(bm.CABLE_D)} mm thick, with {n(room)} mm to spare.",
        f"The speaker's front sits {mm_in(front)} from the wall.",
    ], img("side-50.png", f"Side view at a {n(bm.GAP)} mm gap: the speaker's front is {n(front)} mm from the wall", "tall"), recommended=True)
    gap_cards += option("gap", n(cx.SLIM_GAP), n(cx.SLIM_GAP), f"Slim: {mm_in(cx.SLIM_GAP)} gap", [
        f"The speaker's front sits {mm_in(slim_front)} from the wall, {n(front - slim_front)} mm closer.",
        f"Needs a short-plug slim cable or a right-angle adapter. The picture shows a {n(cx.SLIM_PLUG_LEN)} mm plug on a {n(cx.SLIM_CABLE_D)} mm cable, with {n(slim_room)} mm to spare.",
        f"An ordinary {n(bm.PLUG_LEN)} mm plug on a {n(bm.CABLE_D)} mm cable is {n(slim_short)} mm short here.",
    ], img("side-30.png", f"Side view at a {n(cx.SLIM_GAP)} mm gap: the speaker's front is {n(slim_front)} mm from the wall", "tall"))

    build_cards = option("build", "two", "two arms", "Two arms", [
        "The strongest print direction: the load runs along the layers.",
        "Two small prints. Low risk of warping in ASA.",
        f"The middle of the wall stays open, {n(open_wall)} mm between the wall plates.",
        "Needs the drill guide, so the two arms end up level and the right distance apart.",
    ], img("two-arms.png", "The two separate arms on the wall, the speaker drawn as glass"), recommended=True)
    build_cards += option("build", "one", "one piece", "One piece", [
        "A single part to level. No drill guide.",
        "Prints flat, so the wall plates stand up and take their load across the layers, the weak direction.",
        f"As drawn, the wall plates carry about {one['plate_at_low_screw_MPa']:.0f} MPa across the layers, where the safe limit is about 1.5 MPa.",
        f"The flat arms carry about {one['arm_max_MPa']:.0f} MPa as drawn and would need to be thicker. The two-arm design carries about {two['arm_max_MPa']:.1f} MPa, all of it along the layers, where the limit is 2 to 3 MPa.",
        f"{mm_in(float(one_size[0]))} wide. More likely to warp in ASA.",
        "The bolt pockets need a bridged ceiling.",
        "A concept model only. It has not been checked for printing.",
    ], img("one-piece.png", "The one-piece version: the same two arms joined by a crossbar"))

    material_cards = option("material", "petg", "PETG Basic black", "PETG Basic, black", [
        "Glossy.",
        "Recommended for an ordinary wall, and likely on the shelf.",
        f"About {g_petg} g, estimated from the model's volume.",
    ], recommended=True)
    material_cards += option("material", "asa", "ASA black", "ASA, black", [
        "Satin.",
        "The pick for a warm spot.",
        f"About {g_asa} g, estimated from the model's volume.",
    ])

    search = ("Design options for a 3D printed wall mount for a Sonos Beam soundbar. The page shows renders of the draft, "
              "a live side drawing with sliders to try an HDMI cable against the gap behind the speaker, and three choices "
              "as cards: the gap, two arms or one piece, and the material. A box at the end writes the picks as one sentence to copy.")
    assert len(search) < 600

    body = f"""
<header>
  <div class="eyebrow">3D print, design options</div>
  <h1>Sonos Beam wall mount: design options</h1>
  <p class="status">Design stage, {ROUND}. Nothing has been exported for printing. Pick below, paste your picks back to me, and I build the print file from them.</p>
  <p>Two printed arms and a drill guide, in black. The arms bolt to the speaker's own two sockets and leave {mm_in(bm.GAP)} behind the speaker for the HDMI plug.</p>
  <p>The pictures are renders of the draft model, drawn to scale.</p>
</header>

{figure("hero.png", "The speaker on the two arms under a wall-mounted TV, seen from a seat",
        "The draft on the wall under a 55 in TV, seen from a seat. The TV is there for scale. Only the two arms under the speaker are printed.")}

<h2 id="how">How it works</h2>
{figure("back.png", "The mount from the front with the speaker drawn as glass: wall plates, arms, pads, screws and both cables",
        "The speaker is drawn as glass so the mount shows. The M5 screws hang below the holes they go into.")}
<ul class="facts">
  <li>Each arm is one L shape, printed lying on its side. The load then runs along the layers, the strong direction of a print.</li>
  <li>The wall plate stands up behind the speaker, where it is hidden. The arm runs forward underneath.</li>
  <li>A pad {n(bm.PAD_H)} mm high lifts the speaker, so the arm clears the speaker's rear rubber foot.</li>
  <li>The speaker's weight sits on the two pads. One M5 x {n(bm.BOLT_LEN)} screw with a washer comes up through each pad from below. Its head is sunk in the arm.</li>
  <li>The bolt holes are slots, {n(bm.SLOT)} mm each way. Any socket spacing from {n(slot_lo)} to {n(slot_hi)} mm fits.</li>
  <li>Each arm hangs on two #8 screws on flat seats, in {n(bm.SCREW_HOLE)} mm holes. You can nudge an arm {n(round(bm.NUDGE, 2))} mm up or down before tightening.</li>
  <li>Why the nudge matters: two supports {n(bm.HOLE_SPACING)} mm apart turn 1 mm of height error between the arms into about {tilt} mm across the speaker's {n(bm.BEAM_W)} mm. A countersunk screw would centre the arm on the screw and leave nothing to adjust.</li>
  <li>The steady stress in the plastic is about 0.8 MPa: {two['arm_max_MPa']} in the arm and {two['plate_at_low_screw_MPa']} in the wall plate at the lower screw. That is about 2% of the material's strength. The usual rule for parts that must not fail is to stay under 5 to 10%.</li>
</ul>
{figure("under.png", "Looking up from below: two black arms under the speaker, an M5 screw head sunk in each",
        "From low and close, looking up. This is the most you will see of the mount.")}

<h2 id="hdmi">Room for the HDMI cable</h2>
<p>Most bought mounts, Sonos's own included, leave about 21 to 25 mm behind the speaker. That only works with a short plug or a right-angle adapter. Owners report kinked cables.</p>
<p>This design leaves {mm_in(bm.GAP)}. A {n(bm.PLUG_LEN)} mm plug sticks {n(plug_out)} mm out of the speaker's recess. A {n(bm.CABLE_D)} mm cable then turns up on a {n(bm.BEND_R)} mm radius with {n(room)} mm to spare. The speaker's front ends up {mm_in(front)} from the wall.</p>
<p>The middle of the wall behind the connectors stays open. Cables can go up, down, or into an in-wall outlet.</p>
{figure("top.png", "Looking straight down into the gap behind the speaker: two wall plates, two plugs, the cables turning up at the wall",
        "Straight down into the gap, with the TV taken away. The plugs sit above the arms, not against them.")}

<h3 class="choice" id="c1">Choice 1: the gap behind the speaker</h3>
<div class="cards" role="radiogroup" aria-labelledby="c1">
{gap_cards}
</div>
<p class="note custom" id="gap-custom" hidden>Custom: <span id="gap-custom-n"></span>. Neither card is picked. The slider below set this gap.</p>
<p class="note">Both pictures look along the wall, with the near side cut away beside the HDMI plug, at one scale. The power cord is left out so the HDMI cable shows. The TV is drawn {n(sc.TV_T)} mm thick and {n(sc.TV_OFF)} mm off the wall as a stand-in for yours.</p>

<div class="tablewrap"><table>
  <thead><tr><th>Plug length</th><th>Gap it needs</th><th>In the {n(bm.GAP)} mm gap</th></tr></thead>
  <tbody>{rows}</tbody>
</table></div>
<p class="note">For a {n(bm.CABLE_D)} mm cable. The gap a plug needs is its length plus {n(need_mm(0))} mm: the plug length, minus the {n(bm.RECESS_DEPTH)} mm recess, plus the {n(bm.BEND_R)} mm bend radius, plus {n(bm.CABLE_D / 2)} mm for half the cable, plus {n(SPARE)} mm spare, rounded up to a whole millimetre.</p>

<h3 id="try-h">Try your own cable</h3>
<div class="nojs">
{figure("section-gap.png", f"Side views cut through the HDMI port at a {n(bm.GAP)} mm gap and at a {n(cx.SLIM_GAP)} mm gap, drawn at one scale",
        f"The side view at {n(bm.GAP)} mm and at {n(cx.SLIM_GAP)} mm, cut through the HDMI port. With scripts on, this becomes a drawing you can move.")}
</div>
<div class="jsonly">
  <p>Move the sliders to match your cable. The drawing is a side view to scale, cut through the HDMI port.</p>
  <div class="try">
    <div class="controls">
      {slider("gap", "Gap behind the speaker", bm.GAP)}
      {slider("plug", "HDMI plug length, from the port face to the end of the stiff boot", bm.PLUG_LEN)}
      {slider("cable", "Cable thickness", bm.CABLE_D)}
      <div class="chips" aria-live="polite">
        <span class="chip" id="fit"></span>
        <span class="chip" id="front"></span>
        <span class="chip" id="need"></span>
      </div>
      <p class="note">The cable turns on a radius of {n(bm.BEND_R / bm.CABLE_D)} times its thickness, measured to its centre line. The last figure keeps {n(SPARE)} mm spare and rounds up.</p>
    </div>
    <figure class="live"><svg id="live" role="img" aria-labelledby="live-t" preserveAspectRatio="xMidYMid meet"><title id="live-t">Side view of the gap</title></svg></figure>
  </div>
</div>

<h2 id="build">One piece instead?</h2>
<p>The two arms could be joined by a crossbar into one part. It is easier to level, and weaker where it counts.</p>
<h3 class="choice" id="c2">Choice 2: the build</h3>
<div class="cards" role="radiogroup" aria-labelledby="c2">
{build_cards}
</div>

<h2 id="material">Material</h2>
<div class="tablewrap"><table>
  <thead><tr><th>Material</th><th>For</th><th>Against</th></tr></thead>
  <tbody>
    <tr><td><b>ASA</b></td><td>Best on the evidence. Lowest creep in the one side-by-side hobby test, at room temperature and after 2 hours at 46 C. Heat deflection 100 C. Satin black.</td><td>Needs the heated chamber. Gives off styrene. Weakest layer bond of the group, which is why the arms print on their side.</td></tr>
    <tr><td><b>PETG Basic</b></td><td>Tough: it bends before it breaks. Easy to print. Likely already on the shelf. Fine on an ordinary interior wall at this stress.</td><td>About twice ASA's creep in that test. Creep speeds up above about 45 C. Glossy.</td></tr>
    <tr><td><b>ABS</b></td><td>No advantage over ASA.</td><td></td></tr>
    <tr><td><b>PLA of any kind</b></td><td></td><td>Avoid. A loaded test clip collapsed after 2 hours at 46 C. It turns brittle with age, and failures are sudden.</td></tr>
  </tbody>
</table></div>
<p class="note">Sonos rates the speaker itself for 0 to 40 C.</p>
<h3 class="choice" id="c3">Choice 3: the material</h3>
<div class="cards" role="radiogroup" aria-labelledby="c3">
{material_cards}
</div>
<p class="note">The weights are for two arms and the drill guide, printed solid. Print time comes from the slice, after you pick.</p>

<h2 id="check">Check these four things on your speaker first</h2>
{figure("measure.png", "The four checks: socket spacing, socket to the rear face, the step from the feet to the socket rim, and the HDMI plug length",
        "The numbers match the list below.")}
<ol class="facts">
  <li>Socket spacing, centre to centre. The design uses {mm_in(bm.HOLE_SPACING)}. Sources give 150 to 153 mm.</li>
  <li>Socket centre to the rear face. The design uses {mm_in(bm.HOLE_FROM_REAR)}.</li>
  <li>The step from the feet down to the socket rim, with the speaker upside down. Lay a straightedge across the feet and measure down to the rim. The design assumes {mm_in(bm.FOOT_STANDOFF)}. The pad allows up to about {mm_in(5)}.</li>
  <li>The HDMI plug length, from the port face to the end of the stiff boot. The design allows {mm_in(bm.PLUG_LEN)}.</li>
</ol>
<p><b>The thread.</b> Sonos's spec sheet says 10-32, but five mount makers ship M5 x 0.8 screws. An M5 screw should run in by hand for five turns or more. If it binds, the thread is 10-32: use 10-32 x 5/8 in screws. The bracket fits either.</p>
<p><b>A free check.</b> The drill guide prints first. Laid on the speaker's underside, both sockets should show centred in the two holes of one long row.</p>

<h2 id="hang">How it will print and hang</h2>
{figure("print.png", "Two arms lying on their sides and the drill guide lying flat on the printer bed",
        f"How the parts will lie on the {BED} mm bed: both arms on their sides, the drill guide flat. This is a drawing of the layout, not a print file.")}
<p>Each arm is {n(round(float(arm_size[0])))} x {n(round(float(arm_size[1])))} x {n(round(float(arm_size[2])))} mm. The drill guide is {n(round(float(guide_size[0])))} x {n(round(float(guide_size[1])))} mm and {n(float(guide_size[2]))} mm thick. Print time comes from the slice, after you pick.</p>
<h3>Hardware to buy</h3>
<ul class="facts">
  <li>2 M5-0.8 x {n(bm.BOLT_LEN)} mm machine screws, any head up to {n(bm.WASHER_OD_MAX)} mm across, with flat washers 12 to {n(bm.WASHER_OD_MAX)} mm across.</li>
  <li>4 #8 pan-head or washer-head screws with #8 flat washers, up to 7/16 in across. Not flat-head screws.</li>
  <li>Into a stud: screws 2 in long. Into drywall: heavy-duty anchors, toggle or 50 lb self-drilling, with their own pan-head screws.</li>
  <li>The plate is {n(bm.FIX_T)} mm thick under the screw head, so 1-1/4 in screws reach.</li>
  <li>Toggle bolts up to 3/16 in fit the {n(bm.SCREW_HOLE)} mm hole. 1/4 in toggles do not.</li>
</ul>
<h3>Hanging it</h3>
{figure("guide-on-wall.png", "The drill guide taped to the wall on a level pencil line, the speaker's outline dashed around it",
        "The drill guide on the wall. Its long edges are the speaker's top and bottom lines. The notches mark the centre line. The four holes are the wall screws.")}
<ol class="facts">
  <li>Print the drill guide and check the sockets with it.</li>
  <li>Draw a level line where the TOP of the speaker goes.</li>
  <li>Tape the guide to the wall with its top edge on the line and a notch on your centre mark. Mark the four holes.</li>
  <li>Put the anchors in.</li>
  <li>Screw on the two arms, plates up. Leave the screws just snug. The lower screw on each arm needs a hand screwdriver or a 6 in bit: a short drill-driver has to tilt about 6 degrees to clear the pad.</li>
  <li>Lay a small level across the two pads. Nudge an arm up or down until the bubble is centred, then tighten. If the nudge runs out, a washer between a pad and the speaker shims that side. The M5 screw has about 1.5 mm of thread to spare.</li>
  <li>Plug in HDMI and power.</li>
  <li>Set the speaker on the pads. Start both M5 screws by hand from below, then snug them.</li>
  <li>Check the screws again after a week. Plastic relaxes a little under a screw.</li>
</ol>
<p class="note">The steady pull on each top wall screw is about {pull:.0f} N ({pull / N_PER_LB:.1f} lb).</p>

<h2 id="picks">My picks</h2>
<div class="picks">
  <p class="nojs">Scripts are off, so this box cannot follow the cards. Tell me your picks in your own words: the gap, two arms or one piece, the material, the four measurements and the thread.</p>
  <div class="jsonly">
    <p>The three choices above are already in the sentence below. Add what you measured, if you have it. Empty boxes read as not measured yet.</p>
    <div class="fields">
      {field("spacing", "1. Socket spacing, mm", bm.HOLE_SPACING)}
      {field("rear", "2. Socket to the rear face, mm", bm.HOLE_FROM_REAR)}
      {field("step", "3. Step from the feet to the socket rim, mm", bm.FOOT_STANDOFF)}
      {field("plug", "4. HDMI plug length, mm", bm.PLUG_LEN)}
      <div class="field"><label for="m-thread">The thread</label>
        <select id="m-thread" autocomplete="off"><option value="not tested yet" selected>Not tested yet</option><option value="M5">M5</option><option value="10-32">10-32</option></select></div>
    </div>
    <label class="outlabel" for="out">Paste this back to me</label>
    <textarea id="out" rows="4" readonly></textarea>
    <div class="copyrow"><button type="button" id="copy">Copy my picks</button><span id="copied" role="status" aria-live="polite"></span></div>
  </div>
</div>

<footer>Design stage, {ROUND}. Nothing has been exported for printing.</footer>
"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sonos Beam wall mount: design options</title>
<meta name="claude:search" content="{search}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{CSS}</style>
</head>
<body>
<main>{body}</main>
<script type="application/json" id="k">{json.dumps(K).replace("</", "<\\/")}</script>
<script>{JS}</script>
</body>
</html>
"""
    for bad in (chr(0x2014), chr(0x2013), "http://", "https://"):     # no em or en dash, nothing fetched
        assert bad not in html, f"{bad!r} is on the page"
    OUT.write_text(html)
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.2f} MB): about {g_petg} g PETG Basic, {g_asa} g ASA from {volume:.1f} cm3")


CSS = r"""
/* One column of sections; each choice is a row of cards that are real radio buttons. */
:root {
  --bg: #f4f5f7; --surface: #ffffff; --fg: #1b2430; --muted: #5d6675; --line: #d9dde3;
  --accent: #2f6fe4; --accent-ink: #1f4fa8; --warn: #c2410c; --tag: #e3ecfc; --pick: #f1f6ff;
  --ok-bg: #e4f4e8; --ok-fg: #14602b; --ok-line: #9fd3ae; --bad-bg: #fde8e8; --bad-fg: #a11616; --bad-line: #efaaaa;
  --display: "Barlow Condensed", "Roboto Condensed", "Arial Narrow", "Helvetica Neue", Arial, sans-serif;
  --body: "IBM Plex Sans", "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #11161d; --surface: #1a212b; --fg: #e7ebf1; --muted: #a2acba; --line: #2c3640;
    --accent: #78a4ff; --accent-ink: #a9c4ff; --warn: #ff8a5b; --tag: #22304a; --pick: #1c2636;
    --ok-bg: #15301e; --ok-fg: #8fe0a6; --ok-line: #2c6b3d; --bad-bg: #3a1717; --bad-fg: #ffb0b0; --bad-line: #7a2a2a; color-scheme: dark;
  }
}
:root[data-theme="dark"] {
  --bg: #11161d; --surface: #1a212b; --fg: #e7ebf1; --muted: #a2acba; --line: #2c3640;
  --accent: #78a4ff; --accent-ink: #a9c4ff; --warn: #ff8a5b; --tag: #22304a; --pick: #1c2636;
  --ok-bg: #15301e; --ok-fg: #8fe0a6; --ok-line: #2c6b3d; --bad-bg: #3a1717; --bad-fg: #ffb0b0; --bad-line: #7a2a2a; color-scheme: dark;
}
*, *::before, *::after { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; background: var(--bg); color: var(--fg); font-family: var(--body); font-size: 16px; line-height: 1.5; padding: 0 16px 48px; }
main { max-width: 1080px; margin: 0 auto; }
h1, h2, h3 { font-family: var(--display); text-wrap: balance; letter-spacing: 0.01em; margin: 0; }
h1 { font-size: clamp(34px, 7vw, 60px); line-height: 1.02; font-weight: 700; }
h2 { font-size: 30px; font-weight: 700; margin-top: 56px; margin-bottom: 8px; }
h3 { font-size: 22px; font-weight: 700; margin-top: 28px; }
h3.choice { color: var(--accent-ink); }
.eyebrow { font-family: var(--mono); font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }
header { padding-block: 36px 8px; display: grid; gap: 10px; }
header p { margin: 0; }
p { max-width: 70ch; }
.status { max-width: none; background: var(--tag); border-left: 4px solid var(--accent); border-radius: 4px; padding: 10px 14px; font-weight: 600; }
.note { font-size: 14px; color: var(--muted); }
.note.custom { color: var(--warn); font-weight: 600; font-size: 16px; }
figure { margin: 16px 0 0; background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 8px; min-width: 0; }
img { display: block; max-width: 100%; height: auto; border-radius: 3px; }
figure img { width: 100%; }
figcaption { font-size: 14px; color: var(--muted); padding: 8px 4px 2px; }
ul, ol { padding-left: 22px; margin: 12px 0 0; max-width: 78ch; }
li { margin: 6px 0; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin-top: 12px; }
.card { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px 16px; display: grid; gap: 10px; align-content: start; min-width: 0; }
.opt { position: relative; cursor: pointer; border-width: 2px; }
.opt h3 { margin: 0; display: flex; gap: 10px; align-items: center; font-size: 24px; }
.opt input { flex: none; width: 22px; height: 22px; margin: 0; accent-color: var(--accent); }
.opt label { cursor: pointer; }
.opt label::after { content: ""; position: absolute; inset: 0; border-radius: 6px; }
.opt ul { margin: 0; font-size: 15px; }
.opt img.tall { width: auto; max-height: 560px; margin-inline: auto; }
.opt.on, .opt:has(input:checked) { border-color: var(--accent); background: var(--pick); box-shadow: 0 0 0 2px var(--accent); }
.opt:has(input:focus-visible) { outline: 3px solid var(--accent); outline-offset: 4px; }
.tags { display: flex; gap: 8px; min-height: 22px; }
.tag { display: inline-block; font-family: var(--mono); font-size: 11px; letter-spacing: 0.06em; text-transform: uppercase; background: var(--tag); color: var(--accent-ink); padding: 2px 8px; border-radius: 3px; }
.tag.plain { background: transparent; color: var(--muted); border: 1px solid var(--line); }
.tag.picked { display: none; background: var(--accent); color: #fff; }
.opt.on .tag.picked, .opt:has(input:checked) .tag.picked { display: inline-block; }
table { border-collapse: collapse; width: 100%; font-size: 15px; margin-top: 16px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-family: var(--mono); font-size: 12px; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); font-weight: 500; }
td.num { font-family: var(--mono); white-space: nowrap; }
.tablewrap { overflow-x: auto; }
.jsonly { display: none; }
html.js .jsonly { display: block; }
html.js .nojs { display: none; }
.try { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.55fr); gap: 20px; align-items: start; }
.try figure { margin: 0; }
.controls { display: grid; gap: 16px; min-width: 0; }
.slider label { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 12px; font-weight: 600; }
.slider output { font-family: var(--mono); font-weight: 500; color: var(--accent-ink); }
input[type="range"] { display: block; width: 100%; margin: 6px 0 0; min-height: 30px; accent-color: var(--accent); }
.chips { display: grid; gap: 8px; justify-items: start; }
.chip { display: inline-block; padding: 6px 12px; border-radius: 16px; border: 1px solid var(--line); background: var(--surface); font-weight: 600; }
.chip.ok { background: var(--ok-bg); color: var(--ok-fg); border-color: var(--ok-line); }
.chip.bad { background: var(--bad-bg); color: var(--bad-fg); border-color: var(--bad-line); }
.live { background: #f6f5f1; }
.live svg { display: block; width: 100%; height: auto; }
.live text { font-family: var(--body); font-size: 6.2px; font-weight: 600; fill: #1b2430; paint-order: stroke; stroke: #f6f5f1; stroke-width: 2.4px; stroke-linejoin: round; }
.picks { background: var(--surface); border: 2px solid var(--accent); border-radius: 6px; padding: 16px 18px 18px; margin-top: 12px; }
.picks p { margin: 0 0 12px; }
.fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px 16px; align-items: end; }
.field label, .outlabel { display: block; font-weight: 600; font-size: 14px; margin-bottom: 4px; }
.field input, .field select, textarea { width: 100%; font: inherit; color: var(--fg); background: var(--bg); border: 1px solid var(--line); border-radius: 4px; padding: 8px 10px; }
.outlabel { margin-top: 16px; }
textarea { font-family: var(--mono); font-size: 14px; resize: vertical; }
.copyrow { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 10px; }
button { font: inherit; font-weight: 600; background: var(--accent); color: #fff; border: 0; border-radius: 4px; padding: 10px 16px; cursor: pointer; }
button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
#copied { font-weight: 600; color: var(--accent-ink); }
footer { margin-top: 56px; font-size: 14px; color: var(--muted); border-top: 1px solid var(--line); padding-top: 16px; }
@media (max-width: 760px) {
  .try { grid-template-columns: minmax(0, 1fr); }
  .try .live { order: -1; position: sticky; top: 6px; z-index: 2; box-shadow: 0 6px 14px rgba(0, 0, 0, 0.16); }
  h2 { margin-top: 40px; }
}
"""

JS = r"""
(function () {
  "use strict";
  var K = JSON.parse(document.getElementById("k").textContent);
  var $ = function (id) { return document.getElementById(id); };
  var gapIn = $("s-gap"), plugIn = $("s-plug"), cableIn = $("s-cable"), svg = $("live"), out = $("out");
  var VIEW = { left: -52, right: 176, top: 112, bottom: -55 };          // the drawing's window, in mm from the wall and from the pad tops

  function fmt(x) { return String(Math.round(x * 10) / 10); }
  function gcd(a, b) { return b ? gcd(b, a % b) : a; }
  function inches(mm) {                    // the simplest tape fraction within about 1/32 in, else the nearest 1/16
    var x = mm / 25.4, steps = [1, 2, 4, 8, 16], n = 16, i;
    if (x < 0.5) { n = 32; } else {
      for (i = 0; i < steps.length; i++) { if (Math.abs(Math.round(x * steps[i]) / steps[i] - x) <= 0.035) { n = steps[i]; break; } }
    }
    var num = Math.round(x * n), whole = Math.floor(num / n), part = num - whole * n, g = gcd(part, n) || 1;
    var frac = part ? (part / g) + "/" + (n / g) : "";
    return (whole && frac ? whole + "-" + frac : (whole ? String(whole) : (frac || "0"))) + " in";
  }
  function radios(name) { return Array.prototype.slice.call(document.querySelectorAll('input[name="' + name + '"]')); }

  function state() {
    var gap = +gapIn.value, plug = +plugIn.value, t = +cableIn.value, r = K.bendFactor * t;
    var past = plug - K.recessDepth;                                    // the plug's end past the speaker's rear face
    return { gap: gap, plug: plug, t: t, r: r, past: past, spare: gap - past - (r + t / 2),
             need: Math.ceil(past + r + t / 2 + K.spare - 1e-9), front: gap + K.beamD };
  }

  // A closed outline through the points, corner i rounded to radii[i]. Screen coordinates: x from the wall, y down.
  function outline(pts, radii) {
    var d = "", n = pts.length;
    function unit(a, b) { var x = a[0] - b[0], y = a[1] - b[1], l = Math.sqrt(x * x + y * y); return [x / l, y / l]; }
    pts.forEach(function (p, i) {
      var r = radii[i], go = i ? "L" : "M";
      if (!r) { d += go + p[0] + " " + p[1]; return; }
      var u = unit(pts[(i + n - 1) % n], p), v = unit(pts[(i + 1) % n], p);
      var cut = r / Math.tan(Math.acos(u[0] * v[0] + u[1] * v[1]) / 2), turn = u[0] * v[1] - u[1] * v[0];
      d += go + (p[0] + u[0] * cut) + " " + (p[1] + u[1] * cut) + "A" + r + " " + r + " 0 0 " + (turn < 0 ? 1 : 0) + " " + (p[0] + v[0] * cut) + " " + (p[1] + v[1] * cut);
    });
    return d + "Z";
  }
  function tick(x, y) { return '<line x1="' + x + '" y1="' + (y - 2.5) + '" x2="' + x + '" y2="' + (y + 2.5) + '"/>'; }

  function draw(s, ok) {
    var rear = s.gap, front = s.front, port = s.gap + K.recessDepth, end = port - s.plug;
    var hole = s.gap + K.holeFromRear, pad = hole - K.padHalf, tip = hole + K.padHalf + K.nose;     // the same rule as beam_mount.arm()
    var arm = outline([[0, -K.plateTop], [K.plateT, -K.plateTop], [K.plateT, K.padH], [pad, K.padH], [pad, 0], [tip, 0], [tip, -K.underTip], [0, -K.underWall]],
                      [0, 0, K.rInside, 0, 0, K.nose, K.nose, 0]);
    var up = end - s.r, cable = ok ? "#ee7a45" : "#c62828", ink = ok ? "#14602b" : "#a11616";
    var zGap = -(K.bodyTop + 13), zFront = 40, h = VIEW.top - VIEW.bottom, w = VIEW.right - VIEW.left;
    svg.setAttribute("viewBox", VIEW.left + " " + (-VIEW.top) + " " + w + " " + h);
    $("live-t").textContent = "Side view: gap " + fmt(s.gap) + " mm, plug " + fmt(s.plug) + " mm, cable " + fmt(s.t) + " mm. " +
      (ok ? "Fits, " + fmt(s.spare) + " mm to spare." : "Does not fit: " + fmt(-s.spare) + " mm short.");
    var g = "";
    g += '<defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="5" stroke="#a9a395" stroke-width="1.1"/></pattern></defs>';
    g += '<rect x="' + VIEW.left + '" y="' + (-VIEW.top) + '" width="' + (-VIEW.left) + '" height="' + h + '" fill="#d8d3c8"/>';
    g += '<rect x="' + VIEW.left + '" y="' + (-VIEW.top) + '" width="' + (-VIEW.left) + '" height="' + h + '" fill="url(#hatch)"/>';
    g += '<line x1="0" y1="' + (-VIEW.top) + '" x2="0" y2="' + (-VIEW.bottom) + '" stroke="#5d584e" stroke-width="1.2"/>';
    g += '<text x="' + (VIEW.left + 6) + '" y="' + (-VIEW.top + 12) + '" style="fill:#4a4539;stroke:#d8d3c8">wall</text>';
    g += '<line x1="' + K.sonos + '" y1="' + (-VIEW.top + 15) + '" x2="' + K.sonos + '" y2="' + (-VIEW.bottom - 2) + '" stroke="#8a1f1f" stroke-width="0.7" stroke-dasharray="1.5 2"/>';
    g += '<text x="' + (K.sonos + 2.5) + '" y="' + (-VIEW.bottom - 3.5) + '" style="fill:#8a1f1f">Sonos\'s own mount: the rear face at ' + fmt(K.sonos) + ' mm</text>';
    g += '<path d="' + arm + '" fill="#8fb1e2" stroke="#1f4fa8" stroke-width="0.9"/>';
    g += '<text x="' + (pad + K.padHalf) + '" y="' + (K.padH + 6.5) + '" text-anchor="middle" style="fill:#12356f;stroke:none">arm</text>';
    g += '<path d="M' + rear + " " + (-K.recessTop) + "V" + (-K.bodyTop) + "H" + front + "V0H" + port + "V" + (-K.recessTop) + 'Z" fill="#3b3c41" stroke="#15161a" stroke-width="0.9"/>';
    g += '<path d="M' + rear + " " + (-K.recessTop) + "V0H" + port + '" fill="none" stroke="#3b3c41" stroke-width="0.6" stroke-dasharray="2.5 2"/>';
    [rear + K.footY, front - K.footY].forEach(function (y) { g += '<rect x="' + (y - K.footW / 2) + '" y="0" width="' + K.footW + '" height="' + K.footH + '" fill="#15161a"/>'; });
    g += '<text x="' + (rear + 62) + '" y="' + (-K.bodyTop + 16) + '" text-anchor="middle" style="fill:#fff;stroke:none">speaker</text>';
    g += '<path d="M' + end + " " + (-K.portUp) + "A" + s.r + " " + s.r + " 0 0 1 " + up + " " + (-(K.portUp + s.r)) + "V" + (-VIEW.top) + '" fill="none" stroke="' + cable + '" stroke-width="' + s.t + '"/>';
    g += '<rect x="' + end + '" y="' + (-(K.portUp + K.plugT / 2)) + '" width="' + s.plug + '" height="' + K.plugT + '" fill="#e2632a" stroke="#b03a10" stroke-width="0.7"/>';
    g += '<text x="' + (end + s.plug / 2) + '" y="' + (-K.portUp + 2.1) + '" text-anchor="middle" style="fill:#fff;stroke:none;font-size:5.4px">plug ' + fmt(s.plug) + '</text>';
    g += '<g stroke="#1b2430" stroke-width="0.7">';
    g += '<line x1="0" y1="' + zGap + '" x2="' + rear + '" y2="' + zGap + '"/>' + tick(0, zGap) + tick(rear, zGap);
    g += '<line x1="0" y1="' + zFront + '" x2="' + front + '" y2="' + zFront + '"/>' + tick(0, zFront) + tick(front, zFront);
    g += '<line x1="' + front + '" y1="3" x2="' + front + '" y2="' + zFront + '" stroke-width="0.4"/></g>';
    g += '<text x="' + (rear + 3) + '" y="' + (zGap + 2.2) + '">gap ' + fmt(s.gap) + ' mm</text>';
    g += '<text x="' + (front / 2) + '" y="' + (zFront - 3) + '" text-anchor="middle">' + fmt(front) + ' mm to the speaker\'s front</text>';
    g += '<text x="' + (Math.max(up + s.t / 2, 0) + 4) + '" y="' + (-VIEW.top + 10) + '" style="fill:' + ink + '">' +
      (ok ? fmt(s.spare) + " mm to spare" : fmt(-s.spare) + " mm short: the cable is in the wall") + "</text>";
    svg.innerHTML = '<title id="live-t">' + $("live-t").textContent + "</title>" + g;
  }

  function said(name) { var r = document.querySelector('input[name="' + name + '"]:checked'); return r ? r.getAttribute("data-say") : ""; }
  function measured(id, what) {
    var v = $(id).value.trim();
    return what + " " + (v === "" || isNaN(+v) ? "not measured yet" : (+v) + " mm");
  }
  function update() {
    var s = state(), ok = s.spare >= 0, custom = true;
    $("o-gap").textContent = fmt(s.gap) + " mm (" + inches(s.gap) + ")";
    $("o-plug").textContent = fmt(s.plug) + " mm";
    $("o-cable").textContent = fmt(s.t) + " mm, bend radius " + fmt(s.r) + " mm";
    $("fit").textContent = ok ? "Fits, " + fmt(s.spare) + " mm to spare" : "Does not fit: " + fmt(-s.spare) + " mm short";
    $("fit").className = "chip " + (ok ? "ok" : "bad");
    $("front").textContent = "Speaker front " + fmt(s.front) + " mm (" + inches(s.front) + ") from the wall";
    $("need").textContent = "This plug and cable need a gap of " + s.need + " mm";
    draw(s, ok);
    radios("gap").forEach(function (r) { r.checked = (+r.value === s.gap); if (r.checked) { custom = false; } });
    $("gap-custom").hidden = !custom;
    $("gap-custom-n").textContent = fmt(s.gap) + " mm";
    Array.prototype.forEach.call(document.querySelectorAll(".opt"), function (card) {
      card.classList.toggle("on", card.querySelector("input").checked);
    });
    out.value = "Sonos Beam mount picks: gap " + fmt(s.gap) + " mm" + (custom ? " (custom)" : "") + ", " + said("build") + ", " + said("material") +
      ". My speaker: " + [measured("m-spacing", "socket spacing"), measured("m-rear", "socket to rear face"), measured("m-step", "foot step"),
      measured("m-plug", "HDMI plug")].join(", ") + ", thread " + $("m-thread").value + ".";
    $("copied").textContent = "";
    size();
  }
  function size() { out.style.height = "auto"; out.style.height = (out.scrollHeight + 2) + "px"; }   // the whole sentence in sight

  radios("gap").forEach(function (r) { r.addEventListener("change", function () { gapIn.value = r.value; update(); }); });
  radios("build").concat(radios("material")).forEach(function (r) { r.addEventListener("change", update); });
  [gapIn, plugIn, cableIn, $("m-spacing"), $("m-rear"), $("m-step"), $("m-plug")].forEach(function (el) { el.addEventListener("input", update); });
  $("m-thread").addEventListener("change", update);
  $("copy").addEventListener("click", function () {
    var note = $("copied");
    function byHand() { out.focus(); out.select(); note.textContent = "Press Ctrl+C to copy"; }
    try { navigator.clipboard.writeText(out.value).then(function () { note.textContent = "Copied"; }, byHand); } catch (e) { byHand(); }
  });
  update();
  document.documentElement.classList.add("js");
  size();
  window.addEventListener("resize", size);
})();
"""

if __name__ == "__main__":
    build()
