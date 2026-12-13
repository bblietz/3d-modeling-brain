#!/usr/bin/env python3
"""Design-stage options page, ROUND 2, for the Sonos Beam wall mount -> options.html, one self-contained file.

Brian's direction for this round (2026-12-11): "device should be a single piece", and with a photo of Sonos's own
Beam wall mount, "Use this design and recreate it ... this is metal, so adjust accordingly for stregth". He then
asked whether it fits printed vertically. This page answers that to scale and offers the shortened single piece.

Nothing here reads or claims a print file. The numbers come from beam_mount.py (the speaker) and plate_concepts.py
(the concept models: their dimensions by import, their checked figures through build/plate-concepts.json); the
pictures come from plate_scenes.py. The helpers and the style sheet are round 1's (options_page.py). The live drawing's script gets
its constants as one JSON object (K) and retypes none.

Run from the vault root after plate_concepts.py and plate_scenes.py:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/options_page2.py
"""
import base64
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beam_mount as bm  # noqa: E402
import concepts as cx  # noqa: E402
import options_page as r1  # noqa: E402
import plate_concepts as pc  # noqa: E402
import scenes as sc  # noqa: E402
from options_page import field, figure, grams, img, mm_in, n, option, slider  # noqa: E402
from PIL import Image  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / "options.html"
J = json.loads((PROJECT / "build" / "plate-concepts.json").read_text())
A, A30, B = J["A"], J["A30"], J["B"]
REPORT = PROJECT / "beam-mount-3mf-report.json"                 # written by make_print_3mf.py once Brian has picked
BUILT = json.loads(REPORT.read_text()) if REPORT.exists() else None
PICKED = "2026-12-11"                                           # Brian: "Yes, recommended"
TRIALS = PROJECT / "build" / "recipe-trials.json"               # written by trial_recipes.py after the first print was stopped
FIRST_PRINT = "2026-12-13"                                      # Brian sent a photo of the stopped print
PHOTO = PROJECT / "images" / "first-print-2026-12-13.jpg"

ROUND = "round 2 (2026-12-11)"
SPARE = r1.SPARE
TABLE_PLUGS = r1.TABLE_PLUGS
PRESETS = r1.PRESETS
N_PER_LB = r1.N_PER_LB
ALONG, ACROSS = pc.ALONG, pc.ACROSS           # MPa, sustained: knowledge/sustained-load-materials-x2d.md

# ---- the flat concept's plan: plate_concepts.py's own numbers, so the drawing here cannot drift from the model
LEN_A, LEN_B = 2 * pc.A_HALF, 2 * pc.B_HALF
A_FLANGE_L = pc.A_HALF - pc.NOTCH_HALF        # each flange, from the notch to the end
PLATE_T, FLANGE_T, FLANGE_UP = pc.A_T, pc.FLANGE_T, pc.FLANGE_UP
FRONT_SETBACK = pc.FRONT_SETBACK              # plate front edge back from the speaker's front face
NOTCH_HALF, NOTCH_STRAIGHT = pc.NOTCH_HALF, pc.NOTCH_STRAIGHT
GUSSET_X = pc.GUSSET_X                        # each side of centre
GUSSET_BACK, GUSSET_UP = pc.GUSSET_BACK, pc.GUSSET_UP
SLOT_X, SLOT_L, SLOT_H = pc.A_SLOT_X, pc.A_SLOT_L, pc.SLOT_H
SCREW_D, WASHER = pc.SCREW_D, pc.WASHER_D     # #8 screw, 7/16 in washer
BOSS_BASE, BOSS_TOP = pc.A_BOSS_BASE, pc.BOSS_TOP
BOLT_SLOT = pc.BOLT_SLOT                      # each way along the wall
BOLT_LEN = pc.BOLT_LEN
FOOT_X1 = sc.FOOT_X1
STEEL_E, PLASTIC_E, STEEL_T = 200000.0, pc.E_NEW, 2.0   # MPa, MPa, mm: the stiffness comparison in the text


def notch_edge(x, gap):
    """Where the plate begins, measured from the wall, on a line x from the centre (inside the notch)."""
    return gap + NOTCH_STRAIGHT + (NOTCH_HALF - x) if x > NOTCH_HALF - (bm.RECESS_DEPTH - NOTCH_STRAIGHT) else gap + bm.RECESS_DEPTH


def bars(rows):
    """Lengths drawn to one scale as plain boxes: the widest row is the full width."""
    full = max(v for _, v, _ in rows)
    out = ""
    for label, v, cls in rows:
        out += (f'<div class="bar-row"><div class="bar-label">{label}<span>{n(round(v))} mm ({sc.inches(v)})</span></div>'
                f'<div class="bar-track"><div class="bar {cls}" style="width:{100 * v / full:.2f}%"></div></div></div>')
    return f'<div class="bars">{out}</div>'


def photo(path, alt, caption):
    w, h = Image.open(path).size
    data = base64.b64encode(path.read_bytes()).decode()
    return (f'<figure><img class="tall" src="data:image/jpeg;base64,{data}" alt="{alt}" width="{w}" height="{h}">'
            f"<figcaption>{caption}</figcaption></figure>")


def fill_svg(gap, zones):
    """Looking down on the plate: where the lighter recipe stays solid (dark) and where the core is lighter (pale)."""
    front, hole, half = gap + bm.BEAM_D - FRONT_SETBACK, gap + bm.HOLE_FROM_REAR, LEN_A / 2
    ny, nn = gap + NOTCH_STRAIGHT, NOTCH_HALF - (bm.RECESS_DEPTH - NOTCH_STRAIGHT)
    plate = (f"M{-half} 0H{-NOTCH_HALF}V{ny}L{-nn} {gap + bm.RECESS_DEPTH}H{nn}L{NOTCH_HALF} {ny}V0H{half}V{front - 30}"
             f"A30 30 0 0 1 {half - 30} {front}H{-(half - 30)}A30 30 0 0 1 {-half} {front - 30}Z")
    g = f'<rect x="-140" y="-16" width="280" height="16" fill="#d8d3c8"/><line x1="-140" y1="0" x2="140" y2="0" stroke="#5d584e" stroke-width="1"/>'
    g += f'<text x="-136" y="-5" class="f">wall</text>'
    g += f'<clipPath id="plate-clip"><path d="{plate}"/></clipPath><path d="{plate}" fill="#dbe6f7"/>'
    g += '<g clip-path="url(#plate-clip)" fill="#1f4fa8">'
    for z in zones:
        if z["kind"] == "disc":
            g += f'<circle cx="{z["x"]}" cy="{z["y"]}" r="{z["r"]}"/>'
        else:
            g += f'<rect x="{z["x0"]}" y="{z["y0"]}" width="{z["x1"] - z["x0"]}" height="{z["y1"] - z["y0"]}"/>'
    g += "</g>"
    g += f'<path d="{plate}" fill="none" stroke="#12356f" stroke-width="2.6"/>'
    for sx in (-1, 1):
        g += f'<rect x="{sx * bm.HOLE_SPACING / 2 - 5.25}" y="{hole - 2.75}" width="10.5" height="5.5" rx="2.75" fill="#f6f5f1"/>'
    g += f'<text x="0" y="{front - 8}" text-anchor="middle" class="f">lighter core between solid skins</text>'
    g += f'<text x="0" y="{hole - 17}" text-anchor="middle" class="f">solid round each speaker bolt</text>'
    g += f'<text x="0" y="{front + 13}" text-anchor="middle" class="f">dark: solid all the way through, under the flanges and gussets too</text>'
    return (f'<svg viewBox="-140 -16 280 {front + 36}" role="img" preserveAspectRatio="xMidYMid meet"><title>Top view of the plate: solid at the edges, '
            f'round both speaker bolts and under the flanges and gussets, with a lighter core everywhere else</title>{g}</svg>')


def plan_svg(gap, three=False):
    """Looking straight down, to scale: the speaker, Sonos's plate as an outline, and the printed piece."""
    front, hole = gap + bm.BEAM_D - FRONT_SETBACK, gap + bm.HOLE_FROM_REAR
    half, hw, hs = LEN_A / 2, bm.BEAM_W / 2, J["sonos"]["length_mm"] / 2
    ny, nn = gap + NOTCH_STRAIGHT, NOTCH_HALF - (bm.RECESS_DEPTH - NOTCH_STRAIGHT)
    plate = (f"M{-half} 0H{-NOTCH_HALF}V{ny}L{-nn} {gap + bm.RECESS_DEPTH}H{nn}L{NOTCH_HALF} {ny}V0H{half}V{front - 30}"
             f"A30 30 0 0 1 {half - 30} {front}H{-(half - 30)}A30 30 0 0 1 {-half} {front - 30}Z")
    g = f'<rect x="-345" y="-16" width="690" height="16" fill="#d8d3c8"/><line x1="-345" y1="0" x2="345" y2="0" stroke="#5d584e" stroke-width="1.4"/>'
    if not three:
        g += f'<text x="-338" y="-4.5" class="s">wall</text>'
    if three:
        for sx in (-1, 1):
            g += (f'<path d="M{sx * half} {gap}L{sx * 255} {gap + 14}Q{sx * hs} {gap + 28} {sx * hs} {front - 26}'
                  f'Q{sx * hs} {front} {sx * (hs - 28)} {front}H{sx * half}Z" fill="#c9d8f0" stroke="#1f4fa8" stroke-width="1.2"/>')
    else:
        g += (f'<rect x="{-hs}" y="{gap}" width="{2 * hs}" height="{front - gap}" rx="46" fill="none" stroke="#8a1f1f" '
              f'stroke-width="1.3" stroke-dasharray="7 5"/>')
    g += f'<rect x="{-hw}" y="{gap}" width="{bm.BEAM_W}" height="{bm.BEAM_D}" rx="14" fill="#3b3c41" fill-opacity="0.13" stroke="#15161a" stroke-width="1.4"/>'
    for sx in (-1, 1):
        for fy in (gap + bm.FOOT_Y, gap + bm.BEAM_D - bm.FOOT_Y):
            x0 = bm.FOOT_X0 if sx > 0 else -FOOT_X1
            g += f'<rect x="{x0}" y="{fy - bm.FOOT_W / 2}" width="{FOOT_X1 - bm.FOOT_X0}" height="{bm.FOOT_W}" fill="#15161a" fill-opacity="0.45"/>'
    g += f'<path d="{plate}" fill="#8fb1e2" stroke="#1f4fa8" stroke-width="1.4"/>'
    for sx in (-1, 1):
        x0 = NOTCH_HALF if sx > 0 else -half
        g += f'<rect x="{x0}" y="0" width="{half - NOTCH_HALF}" height="{FLANGE_T}" fill="#1f4fa8"/>'
        for a, b in GUSSET_X:
            g += f'<rect x="{a if sx > 0 else -b}" y="{FLANGE_T}" width="{b - a}" height="{gap - GUSSET_BACK - FLANGE_T}" fill="#1f4fa8"/>'
        cx_ = sx * bm.HOLE_SPACING / 2
        g += f'<circle cx="{cx_}" cy="{hole}" r="{BOSS_BASE / 2}" fill="#b9cdee" stroke="#1f4fa8" stroke-width="1"/>'
        g += f'<rect x="{cx_ - 5.25}" y="{hole - 2.75}" width="10.5" height="5.5" rx="2.75" fill="#12356f"/>'
        if three:
            g += f'<line x1="{sx * half}" y1="{gap - 8}" x2="{sx * half}" y2="{front + 8}" stroke="#c2410c" stroke-width="2.4" stroke-dasharray="5 4"/>'
    yd = front + 26
    g += (f'<g stroke="#1b2430" stroke-width="1"><line x1="{-half}" y1="{yd}" x2="{half}" y2="{yd}"/>'
          f'<line x1="{-half}" y1="{yd - 6}" x2="{-half}" y2="{yd + 6}"/><line x1="{half}" y1="{yd - 6}" x2="{half}" y2="{yd + 6}"/></g>')
    if three:                                                     # drawn small, in a card: three large labels only
        wing = (J["sonos"]["length_mm"] - LEN_A) / 2
        g += f'<text x="0" y="{yd + 34}" text-anchor="middle" class="b3">centre piece, {n(LEN_A)} mm</text>'
        for sx in (-1, 1):
            g += f'<text x="{sx * (half + wing / 2 + 8)}" y="{gap + bm.BEAM_D / 2 + 12}" text-anchor="middle" class="s3">wing, {n(wing)} mm</text>'
        title = "Top view: a centre piece with a wing joined on each side, under the speaker"
    else:
        g += f'<text x="0" y="{yd + 17}" text-anchor="middle" class="b">{n(LEN_A)} mm printed piece</text>'
        g += f'<text x="{-hw + 14}" y="{gap + bm.BEAM_D / 2 + 5}" class="s">speaker, {n(bm.BEAM_W)} mm</text>'
        g += f'<text x="{hs - 22}" y="{gap + bm.BEAM_D / 2 + 5}" text-anchor="end" class="r">Sonos\'s plate, {n(J["sonos"]["length_mm"])} mm</text>'
        title = "Top view to scale: the printed piece under the middle of the speaker, Sonos's full-length plate as a dashed outline"
    return (f'<svg viewBox="-345 -16 690 {yd + (64 if three else 42)}" role="img" preserveAspectRatio="xMidYMid meet"><title>{title}</title>{g}</svg>')


def build():
    gap, slim = bm.GAP, cx.SLIM_GAP
    room = cx.bend_room(gap, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)
    slim_room = cx.bend_room(slim, cx.SLIM_PLUG_LEN, cx.SLIM_CABLE_D, cx.SLIM_BEND_R)
    slim_short = -cx.bend_room(slim, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)
    plug_out = bm.PLUG_LEN - bm.RECESS_DEPTH
    front, slim_front = gap + bm.BEAM_D, slim + bm.BEAM_D
    need = lambda plug: plug - bm.RECESS_DEPTH + bm.BEND_R + bm.CABLE_D / 2 + SPARE
    need_mm = lambda plug: math.ceil(need(plug) - 1e-9)
    left = lambda plug: cx.bend_room(gap, plug, bm.CABLE_D, bm.BEND_R)
    slot_lo, slot_hi = bm.HOLE_SPACING - 2 * BOLT_SLOT, bm.HOLE_SPACING + 2 * BOLT_SLOT
    nudge_up, nudge_side = (SLOT_H - SCREW_D) / 2, (SLOT_L - SCREW_D) / 2
    level = nudge_up / SLOT_X[1] * bm.BEAM_W                       # slope the slots can take out, across the speaker's length
    stud_span = 2 * (SLOT_X[1] + nudge_side)

    # ---- the concept models' own figures, and this file's copies of their plan checked against them
    assert (A["length_mm"], B["length_mm"], A["plate_t_mm"], A["flange_t_mm"], A["flange_above_plate_mm"]) == (LEN_A, LEN_B, PLATE_T, FLANGE_T, FLANGE_UP), "the plan drawn here is not the concept model's"
    assert A["gap_mm"] == gap and A30["gap_mm"] == slim and A["wall_screws"] == 4 and B["wall_screws"] == 2
    assert abs(A["depth_mm"] - (gap + bm.BEAM_D - FRONT_SETBACK)) < 1e-6 and A["bolt"]["length_mm"] == BOLT_LEN
    sa, sb = A["stress"], B["stress"]
    a_plate, a_root, a_root_bare = sa["plate_in_plane_mpa"], sa["flange_root_across_layers_mpa"], sa["flange_root_across_layers_no_gussets_mpa"]
    b_plate, b_ear = sb["plate_along_layers_mpa"], sb["ear_along_layers_mpa"]
    assert a_plate <= ALONG / 2 and a_root <= ACROSS / 3 and max(b_plate, b_ear) <= ALONG / 2, "a concept is closer to the limit than the page says"
    pull_a, pull_b = A["screw_pull_each_n"], B["screw_pull_each_n"]
    droop_new, droop_creep = A["droop"]["front_edge_new_mm"], A["droop"]["front_edge_creep_mm"]
    engage = A["bolt"]["engagement_mm"]
    g_petg, g_asa = grams(A["volume_cm3"], PRESETS["petg"]), grams(A["volume_cm3"], PRESETS["asa"])
    gb_petg, gb_asa = grams(B["volume_cm3"], PRESETS["petg"]), grams(B["volume_cm3"], PRESETS["asa"])
    stiff = PLASTIC_E * PLATE_T ** 3 / (STEEL_E * STEEL_T ** 3)
    assert 1.0 <= stiff <= 1.5, "the 10 mm plate is no longer about as stiff as 2 mm of steel"
    P, S = J["printer"], J["sonos"]
    bh = B["print"]["height_mm"]
    bfoot = B["print"]["footprint_mm"]

    K = {
        "gap": gap, "slim": slim, "bendFactor": bm.BEND_R / bm.CABLE_D, "spare": SPARE,
        "recessDepth": bm.RECESS_DEPTH, "beamD": bm.BEAM_D, "bodyTop": sc.BODY_TOP, "recessTop": sc.RECESS_TOP,
        "portUp": sc.PORT_UP, "plugT": sc.PLUG_T, "footY": bm.FOOT_Y, "footW": bm.FOOT_W, "footH": bm.FOOT_STANDOFF,
        "holeFromRear": bm.HOLE_FROM_REAR, "sonos": sc.SONOS_MOUNT_GAP,
        "plateT": PLATE_T, "flangeT": FLANGE_T, "flangeUp": FLANGE_UP, "frontSetback": FRONT_SETBACK,
        "gussetBack": GUSSET_BACK, "gussetUp": GUSSET_UP, "bossBase": BOSS_BASE, "bossTop": BOSS_TOP,
        "notchPastRear": notch_edge(bm.HDMI_X, 0.0),
    }

    rows = "".join(
        f'<tr><td class="num">{n(p)} mm</td><td class="num">{n(need_mm(p))} mm</td>'
        f'<td class="num">{f"{n(left(p))} mm to spare" if left(p) >= 0 else f"{n(-left(p))} mm short"}</td></tr>' for p in TABLE_PLUGS)

    lengths = bars([
        (f"The speaker", bm.BEAM_W, "speaker"),
        (f"Sonos's own mount", S["length_mm"], "sonos"),
        (f"The printer, corner to corner through its whole volume. Only a thin rod fits there.", P["diagonal_mm"], "rod"),
        (f"The printer, standing on end (vertical)", P["height_mm"], "printer"),
        (f"The printer, flat on the bed", P["bed_mm"], "printer"),
        (f"One printed piece", LEN_A, "piece"),
    ])

    print_cards = option("print", "flat", "one piece printed flat", "One piece, printed flat", [
        "Closest to Sonos's mount: square flanges with four screw slots, and rounded front corners.",
        f"{mm_in(LEN_A)} long. On the bed it is only {n(A['print']['height_mm'])} mm tall: a low, steady print.",
        f"The flange corner is printed across the layers, the weak direction. The gussets bring the stress there down from {a_root_bare:.1f} to {a_root:.1f} MPa. The limit is {n(ACROSS)} MPa.",
        "Four wall screws.",
    ], img("r2-print-flat.png", f"The one-piece mount lying flat on the {n(P['bed_mm'])} mm printer bed"), recommended=True)
    print_cards += option("print", "standing", "one piece printed standing on end", "One piece, printed standing on end", [
        "Your vertical idea, for the shortened piece. The strongest layer direction: every layer holds the whole L shape.",
        f"{mm_in(bh)} tall on a footprint of about {n(round(bfoot[0]))} x {n(round(bfoot[1]))} mm, {n(P['height_mm'] - bh)} mm under the printer's height limit. A tall, narrow print is more likely to wobble or come loose from the bed.",
        "Nothing can start in mid-air without support. So each flange becomes an ear that rises at 45 degrees, the notch becomes a V, and the rounded front corners become straight cuts.",
        "Two wall screws instead of four.",
        f"Stress about {max(b_plate, b_ear):.1f} MPa, all of it along the layers, where the limit is {n(ALONG)} MPa. The flat print is just as safe once it has its gussets.",
    ], '<div class="pair">' + img("r2-print-standing.png", f"The one-piece mount standing on end on the bed, {n(bh)} mm tall against the printer's {n(P['height_mm'])} mm")
       + img("r2-part-standing.png", "The standing version on its own: ears instead of square flanges, a V notch, straight-cut front corners") + "</div>")
    print_cards += option("print", "three", "full length in three joined sections", "Full Sonos length, in three sections", [
        f"The only way to reach {n(S['length_mm'])} mm on this printer: the {n(LEN_A)} mm centre piece carries the speaker, and a wing joins on at each side.",
        "Not one piece. Three prints and two joints under the speaker.",
        "Not drawn in detail yet. If you pick it, the next round shows the joints.",
    ], f'<div class="panel">{plan_svg(gap, three=True)}</div>')

    gap_cards = option("gap", n(gap), n(gap), f"{mm_in(gap)} gap", [
        f"Fits an ordinary HDMI cable: a plug up to {n(bm.PLUG_LEN)} mm long on a cable {n(bm.CABLE_D)} mm thick, with {n(room)} mm to spare.",
        f"The speaker's front sits {mm_in(front)} from the wall.",
    ], img("r2-side-50.png", f"Side view at a {n(gap)} mm gap: the speaker's front is {n(front)} mm from the wall", "tall"), recommended=True)
    gap_cards += option("gap", n(slim), n(slim), f"Slim: {mm_in(slim)} gap", [
        f"The speaker's front sits {mm_in(slim_front)} from the wall, {n(front - slim_front)} mm closer. Sonos's own mount sits at about {n(sc.SONOS_MOUNT_GAP)} mm.",
        f"Needs a short-plug slim cable or a right-angle adapter. The picture shows a {n(cx.SLIM_PLUG_LEN)} mm plug on a {n(cx.SLIM_CABLE_D)} mm cable, with {n(slim_room)} mm to spare.",
        f"An ordinary {n(bm.PLUG_LEN)} mm plug on a {n(bm.CABLE_D)} mm cable is {n(slim_short)} mm short here.",
    ], img("r2-side-30.png", f"Side view at a {n(slim)} mm gap: the speaker's front is {n(slim_front)} mm from the wall", "tall"))

    material_cards = option("material", "petg", "PETG Basic black", "PETG Basic, black", [
        "Glossy.",
        "Recommended for an ordinary wall, and likely on the shelf. It lies flat on a wide plate like this one.",
        f"About {g_petg} g if printed solid, estimated from the model's volume.",
    ], recommended=True)
    material_cards += option("material", "asa", "ASA black", "ASA, black", [
        "Satin.",
        "The pick for a warm spot. A wide flat plate is the shape ASA likes to warp on.",
        f"About {g_asa} g if printed solid, estimated from the model's volume.",
    ])

    status = f"Design stage, {ROUND}. Nothing has been exported for printing. Pick below, paste your picks back to me, and I build the print file from them."
    drawn = "The pictures are renders of concept models, drawn to scale. The models exist only to draw this page."
    built = ""
    sliced = "The real weight and the print time come from the slice, after you pick."
    foot = f"Design stage, {ROUND}. Nothing has been exported for printing."
    if BUILT:
        sl, numbers = BUILT["slice"], BUILT["speaker_numbers"]
        assert (numbers["socket_spacing_mm"], numbers["socket_from_rear_face_mm"], numbers["feet_to_socket_rim_mm"], numbers["hdmi_plug_mm"]) == \
            (bm.HOLE_SPACING, bm.HOLE_FROM_REAR, bm.FOOT_STANDOFF, bm.PLUG_LEN), "the print file was built from other speaker numbers: rebuild it"
        took = "%d h %d min" % divmod(round(sl["seconds"] / 60), 60)
        built_g = round(sl["grams"])
        boss = sl["levels"]["left boss top"]["printed_z"] - sl["levels"]["plate top"]["printed_z"]
        assert boss == sl["levels"]["right boss top"]["printed_z"] - sl["levels"]["plate top"]["printed_z"] == bm.FOOT_STANDOFF
        assumed = numbers["measured_by_brian"] is False
        check = " Before you print, check the four things on your speaker listed below." if assumed else ""
        speaker = ("<b>Still assumed:</b> the four numbers on your speaker are still the researched ones. Send them before you print. The file rebuilds from them in a few minutes."
                   if assumed else "<b>Your speaker:</b> built from the numbers you measured.")
        status = (f"Picked {PICKED}: one piece printed flat, {n(gap)} mm behind the speaker, PETG Basic black. The print file is built from that pick: "
                  f"{took} of printing, {built_g} g of filament.{check}")
        drawn = "The pictures are renders drawn to scale. The flat version in them is the model that was built."
        sliced = f"The flat version's real slice in PETG Basic, printed solid: {built_g} g and {took}."
        foot = f"Built {PICKED} from your pick: the print file is beam-mount.3mf in the project folder. It has not been printed."
        tried = ""
        how = "printed solid"
        filament = (f"<b>Filament:</b> on {PICKED} the printer held only black PLA Basic. Load black PETG Basic with {int(math.ceil(built_g / 50.0) * 50)} g or more on the spool.")
        unchecked = "<li><b>Not checked yet:</b> the file has not been opened in Bambu Studio. Open beam-mount.3mf and look over the plate before you print.</li>"
        if TRIALS.exists():
            T = json.loads(TRIALS.read_text())
            ra, rb, ctl, cm = T["recipe_a"], T["trials"]["dense"], T["trials"]["first"], BUILT["core_modifier"]   # the trials were sliced from the first file
            assert cm["keys"]["sparse_infill_density"] == f"{ra['core']:.0%}" and cm["skin_mm"] == ra["skin_mm"] and cm["samples_outside"] == 0
            assert BUILT["overrides"]["brim_width"] == rb["changes"]["brim_width"]
            hm = lambda sec: "%d h %d min" % divmod(round(sec / 60), 60)
            first_took, first_g = hm(ctl["seconds"]), round(ctl["grams"])
            thin = 1 - ((PLATE_T - 2 * ra["skin_mm"]) / PLATE_T) ** 3          # bending stiffness left when the core counts for nothing
            a_light, droop_light = a_plate / thin, droop_new / thin
            assert a_light <= 0.65 * ALONG, "the lighter plate is closer to the limit than the page says"
            tip = gap - GUSSET_BACK
            m = ra["zone_margin_mm"]
            zones = [{"kind": "disc", "x": sx * bm.HOLE_SPACING / 2, "y": gap + bm.HOLE_FROM_REAR, "r": ra["pad_radius_mm"]} for sx in (-1, 1)]
            for sx in (-1, 1):
                x0, x1 = sorted((sx * NOTCH_HALF, sx * LEN_A / 2))
                zones.append({"kind": "strip", "x0": x0, "x1": x1, "y0": 0, "y1": FLANGE_T + m})
                for a, b in GUSSET_X:
                    x0, x1 = sorted((sx * (a - m), sx * min(b + m, LEN_A / 2)))
                    zones.append({"kind": "strip", "x0": x0, "x1": x1, "y0": 0, "y1": tip + m})
            recipe_cards = option("recipe", "light", "lighter core with solid zones", "Solid skins, lighter core, solid where it is loaded", [
                f"Built: {took} and {built_g} g, from the real slice. The first file was {first_took} and {first_g} g.",
                f"Top and bottom {n(ra['skin_mm'])} mm solid, four walls, and a {round(ra['core'] * 100)}% core between them. Surplus plastic has somewhere to go, so the nozzle cannot plough.",
                "Still solid all the way through round both speaker bolts, under the flanges and gussets, and in the flanges themselves. The wall-side corner is as strong as before.",
                f"Plate stress about {a_light:.1f} MPa, counting the core as carrying nothing. It was {a_plate:.1f}. The limit is {n(ALONG)} MPa.",
                f"The front edge settles about {droop_light:.1f} mm when loaded, instead of {droop_new:.1f} mm.",
                f"Proven in the slice: the core reads {round(100 * min(sl['core_plastic_per_volume'].values()) / 0.95)}% full, both skins and every screw hole read solid, and no spot is over-packed.",
            ], f'<div class="panel">{fill_svg(gap, zones)}</div>', recommended=True)
            recipe_cards += option("recipe", "dense", "90% fill everywhere", "Nearly solid: 90% fill everywhere", [
                f"{hm(rb['seconds'])} and {round(rb['grams'])} g, from a trial slice.",
                "Strength is all but unchanged.",
                "A small gap between the lines takes up surplus plastic. It is a smaller change, and a smaller margin: if that end lifted off the plate, this can go rough again.",
            ])
            status = (f"First print stopped {FIRST_PRINT}: one end of the plate came out rough. The cause was how I had the plate filled, not the shape. "
                      f"You said to fix it, so the print file is rebuilt the same day with a lighter plate core and a brim: {took}, {built_g} g. The new file has not been printed.")
            foot = f"Built {PICKED} from your pick. The first print was stopped on {FIRST_PRINT} and the print file was rebuilt that day with a lighter plate core. The new file has not been printed."
            filament = (f"<b>Filament:</b> the first print ran in white PETG Basic. For black, load black PETG Basic with {int(math.ceil(built_g / 50.0) * 50)} g or more on the spool.")
            unchecked = f"<li><b>First print:</b> stopped by hand on {FIRST_PRINT}, inside the plate. The file is rebuilt. See the next section.</li>"
            how = f"solid skins and a {round(ra['core'] * 100)}% core in the plate, solid everywhere else"
            sliced = f"The flat version's real slice in PETG Basic, with a lighter plate core: {built_g} g and {took}."
            tried = f"""
<h2 id="first-print">The first print was stopped</h2>
{photo(PHOTO, "One end of the printed plate in white plastic: smooth round the bolt slot, rough and lumpy along the end and the wall-side tab",
       "Your photo. The end of the plate, from above, stopped inside the plate's first 10 mm. The wall-side tab is at the top.")}
<ul class="facts">
  <li><b>What the printer says:</b> the job was this file, in white PETG Basic, and it was cancelled by hand. No printer error. The filament box reads 19% humidity, so the filament was dry.</li>
  <li><b>What the photo shows:</b> one solid layer. On the left it is clean, with the lines lying side by side. Along the end the nozzle was ploughing through plastic that already stood too high. That leaves ridges, and crumbs pushed over the edge.</li>
  <li><b>The cause I can stand behind:</b> I had the whole plate packed solid, 240 x 146 mm for 40 layers. In a solid block any surplus plastic has nowhere to go, so it builds up layer after layer. That was my setting, not your pick.</li>
  <li><b>What I cannot tell from one photo:</b> why that end went first. Either the end lifted off the plate a little as the solid slab shrank, or the bed sits slightly high there.</li>
</ul>
<h3 class="choice" id="c4">Choice 4: how the plate is filled (the first card is built)</h3>
<div class="cards" role="radiogroup" aria-labelledby="c4">
{recipe_cards}
</div>
<p class="note">The rebuilt file also has a {n(float(rb["changes"]["brim_width"]))} mm brim round the plate to hold the ends down. It peels off by hand. With it the print reaches to {n(sl["skirt_margin_mm"]["left"])} mm from the bed's left and right edges. Before printing, wash the plate with dish soap and leave bed levelling ticked.</p>
"""
        built = f"""
<h2 id="built">Built from your pick</h2>
<p>You picked the recommended set: one piece printed flat, a {n(gap)} mm gap, PETG Basic black. The print file is made and sliced.</p>
{figure("plate-print-views.png", "The print model seen from the front, from the wall side, from above and from below",
        "The print model itself, lying as it prints: from the front, from the wall side, from above, and from below.")}
<ul>
  <li><b>The print:</b> {took} and {built_g} g of filament, from a real slice. {n(float(BUILT["overrides"]["layer_height"]))} mm layers on the 0.6 mm nozzle, {how}, no supports.</li>
  <li><b>Proven in the sliced file:</b> solid plastic beside all six screw holes, across both flange corners and in the gussets. The bosses print {n(boss)} mm tall, as modelled. The seam runs up the wall edge, out of sight.</li>
  <li>{speaker}</li>
  <li>{filament}</li>
  {unchecked}
</ul>
{tried}"""

    search = ("Design options, round 2, for a 3D printed wall mount for a Sonos Beam soundbar: one piece modelled on Sonos's own "
              "mount and sized for plastic. The page shows to scale why the full-length plate does not fit the printer, renders "
              "of the shortened piece printed flat or standing on end, a live side drawing to try an HDMI cable against the gap, "
              "and three choices as cards. A box at the end writes the picks as one sentence to copy.")
    if BUILT:
        search += " The pick and the built print file's real print time and weight are at the top."
    assert len(search) < 600

    body = f"""
<header>
  <div class="eyebrow">3D print, design options</div>
  <h1>Sonos Beam wall mount: design options</h1>
  <p class="status">{status}</p>
  <p>Your direction for this round: one piece, modelled on Sonos's own wall mount, with the plastic sized up where the steel is thin. Black.</p>
  <p>{drawn} The mount is drawn blue where black would hide its shape. The printed part is black.</p>
</header>

{figure("r2-hero.png", "The speaker on the one-piece mount under a wall-mounted TV, seen from a seat",
        "The one-piece mount on the wall, seen from a seat. Only the black plate under the middle of the speaker is printed.")}
{built}
<h2 id="length">The full-length plate does not fit the printer</h2>
<p>You asked whether it fits printed vertically. It does not. Sonos's plate is {n(S["length_mm"])} mm long and the printer is {n(P["height_mm"])} mm tall. Every length below is drawn to one scale.</p>
{lengths}
<p>One piece can be about {n(LEN_A)} to {n(LEN_B)} mm long, flat or standing on end. That is still enough to carry the speaker: it hangs from two sockets {n(bm.HOLE_SPACING)} mm apart in its middle.</p>
<p>What gets cut is the long ends of Sonos's plate, and with them most of the length of its two wall flanges. The short flanges here are thicker and braced to make up for it.</p>
<figure class="panel">{plan_svg(gap)}<figcaption>Looking straight down, to scale. Blue: the printed piece, with its two flanges and four gussets at the wall, the cable notch between them, and the two bosses under the speaker's sockets. Dashed red: the length of Sonos's plate. Grey: the speaker and its four rubber feet.</figcaption></figure>

<h2 id="design">The design: Sonos's layout, shortened and built for plastic</h2>
{figure("r2-part-flat.png", "The one-piece mount on its own: a flat plate with two upturned wall flanges, a cable notch between them and two raised bosses",
        "The piece on its own, from the same side as the Sonos photo you sent. No Sonos logo.")}
<div class="two">
  <div class="card"><h3>Kept from Sonos's mount</h3><ul>
    <li>A flat plate under the speaker. The speaker's rubber feet sit on it.</li>
    <li>Two flanges turned up at the wall edge, with slots for the wall screws. They hide behind the speaker.</li>
    <li>An open notch between the flanges, so cables can drop straight down.</li>
    <li>Two raised bosses that meet the speaker's two sockets. The screw heads sit flush underneath.</li>
    <li>Rounded front corners, and black.</li>
  </ul></div>
  <div class="card"><h3>Changed for plastic</h3><ul>
    <li><b>Length:</b> {mm_in(LEN_A)} instead of {n(S["length_mm"])} mm. The bed is {n(P["bed_mm"])} mm.</li>
    <li><b>Plate:</b> {n(PLATE_T)} mm (about 3/8 in) thick instead of thin steel. Plastic is about 100 times less stiff than steel. At {n(PLATE_T)} mm the plate is about as stiff as {n(STEEL_T)} mm of steel when new.</li>
    <li><b>Flanges:</b> {n(FLANGE_T)} mm thick, with two gussets each. Steel is bent to make the corner. A printed corner is the weak spot, so the gussets carry it.</li>
    <li><b>Flanges are shorter,</b> {n(A_FLANGE_L)} mm each, and sit right behind the bolts. The load takes a short, straight path to the wall screws.</li>
    <li><b>Gap behind the speaker:</b> {n(gap)} mm instead of Sonos's {n(sc.SONOS_MOUNT_GAP)} mm or so, for the HDMI plug you asked about. Choice 2 below.</li>
  </ul></div>
</div>
{figure("r2-back.png", "Behind the speaker: the two flanges with their screws and gussets, the HDMI cable going up the wall and the power cable going down through the notch",
        "The gap behind the speaker, with the speaker drawn as glass. The flanges, screws and gussets all sit in the gap, out of sight from the front. The two M5 screws are drawn pulled down out of the plate.")}
<ul class="facts">
  <li>The speaker's {n(bm.BEAM_KG)} kg sits on the plate through its feet and the two bosses. One M5 x {n(BOLT_LEN)} flat-head screw comes up through each boss into the speaker's socket, with {n(engage)} mm of thread in the socket.</li>
  <li>The bolt holes are slots, {n(BOLT_SLOT)} mm each way. Any socket spacing from {n(slot_lo)} to {n(slot_hi)} mm fits.</li>
  <li>Four #8 screws hold the flanges to the wall, in slots {n(SLOT_L)} mm long and {n(SLOT_H)} mm tall. Before tightening, the piece can turn enough to take out about {n(round(level))} mm of slope across the speaker's length.</li>
  <li>It is one piece, so there is one part to level and no drill guide. The piece is its own drilling template.</li>
  <li>The steady stress in the plate is about {a_plate:.1f} MPa, where the limit for a part under constant load is {n(ALONG)} MPa. At the flange corner it is about {a_root:.1f} MPa across the layers, where the limit is {n(ACROSS)} MPa.</li>
  <li>The steady pull on each wall screw is about {pull_a:.0f} N ({pull_a / N_PER_LB:.1f} lb).</li>
  <li>The front edge should settle by about {droop_new:.1f} mm when loaded, and by about {droop_creep:.1f} mm over the years. That second figure is an estimate.</li>
</ul>
{figure("r2-under.png", "Looking up from below: the black plate under the speaker with two flush screw heads and the cable notch",
        "From low and close, looking up, with the wall at the bottom of the picture. This is the most you will see of the mount.")}

<h3 class="choice" id="c1">Choice 1: how it prints</h3>
<div class="cards" role="radiogroup" aria-labelledby="c1">
{print_cards}
</div>
<p class="note">The first two are one piece. The third is here because it is the only way to get the full Sonos length.</p>

<h2 id="hdmi">Room for the HDMI cable</h2>
<p>Most bought mounts, Sonos's own included, leave about 21 to 25 mm behind the speaker. That only works with a short plug or a right-angle adapter. Owners report kinked cables.</p>
<p>This design leaves {mm_in(gap)}. A {n(bm.PLUG_LEN)} mm plug sticks {n(plug_out)} mm out of the speaker's recess. A {n(bm.CABLE_D)} mm cable then turns on a {n(bm.BEND_R)} mm radius with {n(room)} mm to spare. The speaker's front ends up {mm_in(front)} from the wall.</p>
<p>The notch keeps the wall behind the connectors open. Cables can go up, down through the notch, or into an in-wall outlet.</p>
{figure("r2-top.png", "Looking straight down into the gap behind the speaker: two flanges, the open notch, two plugs and their cables",
        "Straight down into the gap. The plugs sit over the open notch, between the two flanges.")}

<h3 class="choice" id="c2">Choice 2: the gap behind the speaker</h3>
<div class="cards" role="radiogroup" aria-labelledby="c2">
{gap_cards}
</div>
<p class="note custom" id="gap-custom" hidden>Custom: <span id="gap-custom-n"></span>. Neither card is picked. The slider below set this gap.</p>
<p class="note">Both pictures look along the wall at one scale, cut through the HDMI port. The flange and gussets sit beside the plug, not behind it, so they are drawn pale.</p>

<div class="tablewrap"><table>
  <thead><tr><th>Plug length</th><th>Gap it needs</th><th>In the {n(gap)} mm gap</th></tr></thead>
  <tbody>{rows}</tbody>
</table></div>
<p class="note">For a {n(bm.CABLE_D)} mm cable. The gap a plug needs is its length plus {n(need_mm(0))} mm: the plug length, minus the {n(bm.RECESS_DEPTH)} mm recess, plus the {n(bm.BEND_R)} mm bend radius, plus {n(bm.CABLE_D / 2)} mm for half the cable, plus {n(SPARE)} mm spare, rounded up to a whole millimetre.</p>

<h3 id="try-h">Try your own cable</h3>
<p class="nojs">Scripts are off, so the drawing that moves is not shown. The table above covers the common plug lengths.</p>
<div class="jsonly">
  <p>Move the sliders to match your cable. The drawing is a side view to scale, cut through the HDMI port.</p>
  <div class="try">
    <div class="controls">
      {slider("gap", "Gap behind the speaker", gap)}
      {slider("plug", "HDMI plug length, from the port face to the end of the stiff boot", bm.PLUG_LEN)}
      {slider("cable", "Cable thickness", bm.CABLE_D)}
      <div class="chips" aria-live="polite">
        <span class="chip" id="fit"></span>
        <span class="chip" id="front"></span>
        <span class="chip" id="need"></span>
      </div>
      <p class="note">The cable turns on a radius of {n(bm.BEND_R / bm.CABLE_D)} times its thickness, measured to its centre line. The last figure keeps {n(SPARE)} mm spare and rounds up. The cable is drawn going up. Going down through the notch takes the same room.</p>
    </div>
    <figure class="live"><svg id="live" role="img" aria-labelledby="live-t" preserveAspectRatio="xMidYMid meet"><title id="live-t">Side view of the gap</title></svg></figure>
  </div>
</div>

<h2 id="material">Material</h2>
<div class="tablewrap"><table>
  <thead><tr><th>Material</th><th>For</th><th>Against</th></tr></thead>
  <tbody>
    <tr><td><b>ASA</b></td><td>Lowest creep in the one side-by-side hobby test, at room temperature and after 2 hours at 46 C. Heat deflection 100 C. Satin black.</td><td>Needs the heated chamber. Gives off styrene. Weakest layer bond of the group, and the flat print loads the flange corner across the layers. Likes to warp on a wide flat plate.</td></tr>
    <tr><td><b>PETG Basic</b></td><td>Tough: it bends before it breaks. Easy to print, and it lies flat. Likely already on the shelf. Fine on an ordinary interior wall at this stress.</td><td>About twice ASA's creep in that test. Creep speeds up above about 45 C. Glossy.</td></tr>
    <tr><td><b>ABS</b></td><td>No advantage over ASA.</td><td></td></tr>
    <tr><td><b>PLA of any kind</b></td><td></td><td>Avoid. A loaded test clip collapsed after 2 hours at 46 C. It turns brittle with age, and failures are sudden.</td></tr>
  </tbody>
</table></div>
<p class="note">Sonos rates the speaker itself for 0 to 40 C.</p>
<h3 class="choice" id="c3">Choice 3: the material</h3>
<div class="cards" role="radiogroup" aria-labelledby="c3">
{material_cards}
</div>
<p class="note">The weights are for the flat version printed solid. The standing version is about {gb_petg} g in PETG Basic and {gb_asa} g in ASA. The lightly loaded front of the plate can print lighter. {sliced} The 0.6 mm nozzle in the printer suits this part: thick walls and no fine detail.</p>

<h2 id="check">Check these four things on your speaker first</h2>
{figure("measure.png", "The four checks: socket spacing, socket to the rear face, the step from the feet to the socket rim, and the HDMI plug length",
        "The numbers match the list below.")}
<ol class="facts">
  <li>Socket spacing, centre to centre. The design uses {mm_in(bm.HOLE_SPACING)}. Sources give 150 to 153 mm.</li>
  <li>Socket centre to the rear face. The design uses {mm_in(bm.HOLE_FROM_REAR)}.</li>
  <li>The step from the feet down to the socket rim, with the speaker upside down. Lay a straightedge across the feet and measure down to the rim. The design assumes {mm_in(bm.FOOT_STANDOFF)}. The bosses are made to your number.</li>
  <li>The HDMI plug length, from the port face to the end of the stiff boot. The design allows {mm_in(bm.PLUG_LEN)}.</li>
</ol>
<p><b>The thread.</b> Sonos's spec sheet says 10-32, but five mount makers ship M5 x 0.8 screws. An M5 screw should run in by hand for five turns or more. If it binds, the thread is 10-32: use 10-32 x 3/4 in flat-head screws. The mount fits either.</p>

<h2 id="hang">How it will hang</h2>
{figure("r2-wall.png", "The one-piece mount screwed to the wall with four screws, before the speaker goes on",
        "On the wall before the speaker goes on. The top of the plate is where the speaker's feet will sit.")}
<h3>Hardware to buy</h3>
<ul class="facts">
  <li>2 M5-0.8 x {n(BOLT_LEN)} mm flat-head (countersunk) machine screws.</li>
  <li>4 #8 pan-head or washer-head screws with #8 flat washers, up to 7/16 in across. Not flat-head screws.</li>
  <li>The wall screws span at most {mm_in(round(stud_span))}, and studs are 16 in apart. So at most one flange lands on a stud. Into the stud: screws 2 in long. Into drywall: heavy-duty anchors, toggle or 50 lb self-drilling, with their own pan-head screws.</li>
  <li>The flange is {n(FLANGE_T)} mm thick under the screw head. Toggle bolts up to 3/16 in fit the slots. 1/4 in toggles do not.</li>
  <li>A 2 in (50 mm) driver bit or a bit holder for the wall screws. With a short bit, the drill's chuck meets the gussets either side of the screw.</li>
</ul>
<h3>Hanging it</h3>
<ol class="facts">
  <li>Draw a level line where the BOTTOM of the speaker goes.</li>
  <li>Hold the mount on the wall with the top of its plate on the line. Mark the four slots.</li>
  <li>Put the anchors in. Screw the mount on and leave the screws just snug.</li>
  <li>Lay a small level on the plate. Tap the mount until the bubble is centred, then tighten.</li>
  <li>Plug in HDMI and power. Cables can go up the wall or down through the notch.</li>
  <li>Set the speaker on the plate with its sockets over the bosses. Start both M5 screws by hand from below, then snug them.</li>
  <li>Check the screws again after a week. Plastic relaxes a little under a screw.</li>
</ol>

<h2 id="picks">My picks</h2>
<div class="picks">
  <p class="nojs">Scripts are off, so this box cannot follow the cards. Tell me your picks in your own words: how it prints, the gap, the material, the four measurements and the thread.</p>
  <div class="jsonly">
    <p>The choices above are already in the sentence below. Add what you measured, if you have it. Empty boxes read as not measured yet.</p>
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

<footer>{foot} Round 1, the two-arm draft, is kept in the project folder as options-round1.html.</footer>
"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sonos Beam wall mount: design options</title>
<meta name="claude:search" content="{search}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{r1.CSS}{CSS2}</style>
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
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.2f} MB): flat about {g_petg} g PETG Basic, {g_asa} g ASA from {A['volume_cm3']:.1f} cm3; "
          f"standing about {gb_petg} g, {gb_asa} g from {B['volume_cm3']:.1f} cm3")


CSS2 = r"""
/* Round 2: lengths drawn to one scale as boxes, a kept/changed pair, and fixed-colour drawing panels. */
.bars { display: grid; gap: 12px; margin-top: 16px; background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px 16px; }
.bar-row { display: grid; gap: 4px; min-width: 0; }
.bar-label { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 2px 16px; font-size: 15px; font-weight: 600; }
.bar-label span { font-family: var(--mono); font-weight: 500; color: var(--muted); white-space: nowrap; }
.bar-track { height: 18px; }
.bar { height: 100%; border-radius: 3px; min-width: 2px; }
.bar.speaker { background: var(--muted); }
.bar.sonos { background: var(--fg); }
.bar.rod { background: repeating-linear-gradient(135deg, var(--muted) 0 2px, transparent 2px 9px); border: 1px solid var(--muted); }
.bar.printer { border: 2px dashed var(--accent); }
.bar.piece { background: var(--accent); }
.two { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin-top: 16px; }
.two .card h3 { margin: 0; }
.two ul { margin: 0; font-size: 15px; }
.panel { background: #f6f5f1; }
.panel svg { display: block; width: 100%; height: auto; }
.panel text { font-family: var(--body); font-weight: 600; fill: #1b2430; }
.panel text.s { font-size: 13px; fill: #4a4539; }
.panel text.b { font-size: 15px; fill: #12356f; }
.panel text.r { font-size: 13px; fill: #8a1f1f; }
.panel text.s3 { font-size: 27px; fill: #12356f; }
.panel text.b3 { font-size: 30px; fill: #12356f; }
figure.panel figcaption { color: #4a4539; }
.opt .panel { border: 1px solid var(--line); border-radius: 4px; padding: 6px; }
.opt .pair { display: grid; gap: 8px; }
.panel text.f { font-size: 8.5px; fill: #12356f; }
figure img.tall { max-height: 640px; width: auto; max-width: 100%; display: block; margin: 0 auto; }
"""

JS = r"""
(function () {
  "use strict";
  var K = JSON.parse(document.getElementById("k").textContent);
  var $ = function (id) { return document.getElementById(id); };
  var gapIn = $("s-gap"), plugIn = $("s-plug"), cableIn = $("s-cable"), svg = $("live"), out = $("out");
  var VIEW = { left: -52, right: 176, top: 112, bottom: -55 };          // the drawing's window, in mm from the wall and from the socket rims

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
  function poly(pts) { return "M" + pts.map(function (p) { return p[0] + " " + p[1]; }).join("L") + "Z"; }
  function tick(x, y) { return '<line x1="' + x + '" y1="' + (y - 2.5) + '" x2="' + x + '" y2="' + (y + 2.5) + '"/>'; }

  // Screen coordinates: x from the wall, y down from the plane of the speaker's socket rims. The plate's top is the feet plane.
  function draw(s, ok) {
    var rear = s.gap, front = s.front, port = s.gap + K.recessDepth, end = port - s.plug;
    var hole = s.gap + K.holeFromRear, edge = front - K.frontSetback, top = K.footH, bot = K.footH + K.plateT, lip = top - K.flangeUp;
    var cut = s.gap + K.notchPastRear;                                  // where the plate begins on the HDMI port's line: the notch is behind it
    var flange = poly([[0, lip], [K.flangeT, lip], [K.flangeT, top], [cut, top], [cut, bot], [0, bot]]);
    var gusset = poly([[K.flangeT, top], [s.gap - K.gussetBack, top], [K.flangeT, top - K.gussetUp]]);
    var plate = poly([[cut, top], [hole - K.bossBase / 2, top], [hole - K.bossTop / 2, 0], [hole + K.bossTop / 2, 0], [hole + K.bossBase / 2, top], [edge, top], [edge, bot], [cut, bot]]);
    var up = end - s.r, cable = ok ? "#ee7a45" : "#c62828", ink = ok ? "#14602b" : "#a11616";
    var zGap = -(K.bodyTop + 13), zFront = 40, h = VIEW.top - VIEW.bottom, w = VIEW.right - VIEW.left;
    svg.setAttribute("viewBox", VIEW.left + " " + (-VIEW.top) + " " + w + " " + h);
    var title = "Side view: gap " + fmt(s.gap) + " mm, plug " + fmt(s.plug) + " mm, cable " + fmt(s.t) + " mm. " +
      (ok ? "Fits, " + fmt(s.spare) + " mm to spare." : "Does not fit: " + fmt(-s.spare) + " mm short.");
    var g = "";
    g += '<defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="5" stroke="#a9a395" stroke-width="1.1"/></pattern></defs>';
    g += '<rect x="' + VIEW.left + '" y="' + (-VIEW.top) + '" width="' + (-VIEW.left) + '" height="' + h + '" fill="#d8d3c8"/>';
    g += '<rect x="' + VIEW.left + '" y="' + (-VIEW.top) + '" width="' + (-VIEW.left) + '" height="' + h + '" fill="url(#hatch)"/>';
    g += '<line x1="0" y1="' + (-VIEW.top) + '" x2="0" y2="' + (-VIEW.bottom) + '" stroke="#5d584e" stroke-width="1.2"/>';
    g += '<text x="' + (VIEW.left + 6) + '" y="' + (-VIEW.top + 12) + '" style="fill:#4a4539;stroke:#d8d3c8">wall</text>';
    g += '<line x1="' + K.sonos + '" y1="' + (-VIEW.top + 15) + '" x2="' + K.sonos + '" y2="' + (-VIEW.bottom - 2) + '" stroke="#8a1f1f" stroke-width="0.7" stroke-dasharray="1.5 2"/>';
    g += '<text x="' + (K.sonos + 2.5) + '" y="' + (-VIEW.bottom - 3.5) + '" style="fill:#8a1f1f">Sonos\'s own mount: the rear face at ' + fmt(K.sonos) + ' mm</text>';
    g += '<path d="' + flange + '" fill="#dbe6f7" stroke="#6f8fc4" stroke-width="0.7" stroke-dasharray="2.2 1.6"/>';
    g += '<path d="' + gusset + '" fill="#dbe6f7" stroke="#6f8fc4" stroke-width="0.7" stroke-dasharray="2.2 1.6"/>';
    g += '<path d="' + plate + '" fill="#8fb1e2" stroke="#1f4fa8" stroke-width="0.9"/>';
    g += '<text x="' + ((hole + edge) / 2 + 4) + '" y="' + (bot - 2.6) + '" text-anchor="middle" style="fill:#12356f;stroke:none">plate</text>';
    g += '<text x="2.5" y="' + (bot + 9) + '" style="fill:#3d5f9a">flange and gussets, beside the plug</text>';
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
    svg.innerHTML = '<title id="live-t"></title>' + g;
    $("live-t").textContent = title;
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
    out.value = "Sonos Beam mount picks: " + said("print") + ", gap " + fmt(s.gap) + " mm" + (custom ? " (custom)" : "") + ", " + said("material") + (said("recipe") ? ", plate fill: " + said("recipe") : "") +
      ". My speaker: " + [measured("m-spacing", "socket spacing"), measured("m-rear", "socket to rear face"), measured("m-step", "foot step"),
      measured("m-plug", "HDMI plug")].join(", ") + ", thread " + $("m-thread").value + ".";
    $("copied").textContent = "";
    size();
  }
  function size() { out.style.height = "auto"; out.style.height = (out.scrollHeight + 2) + "px"; }   // the whole sentence in sight

  radios("gap").forEach(function (r) { r.addEventListener("change", function () { gapIn.value = r.value; update(); }); });
  radios("print").concat(radios("material"), radios("recipe")).forEach(function (r) { r.addEventListener("change", update); });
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
