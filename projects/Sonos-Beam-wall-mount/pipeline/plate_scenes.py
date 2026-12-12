#!/usr/bin/env python3
"""Round 2 scene renders for the options page: the one-piece plate concepts, into images/r2-*.png.

The models are plate_concepts.py's use-frame STLs in build/: concept A (printed flat), concept A at a 30 mm gap, and
concept B (shaped to print standing on one end). The render helpers, the speaker stand-in, the TV, the wall screws
and the cables are round 1's (scenes.py), imported and not changed. What the one-piece plate needs on top of them is
here: the flat-head speaker screws, a cable that drops through the notch, the printer bed and the labels.

Frame, as scenes.py: X along the wall, Y out from the wall, Z up, Z = 0 the plane of the speaker's socket rims. The
plate's top face is the speaker's feet plane, pc.ZT. Facing the wall from the room, +X is on the LEFT, and the HDMI
port is at +X. The wall is the render's background, repainted afterwards; it is never geometry.

Run from the vault root after plate_concepts.py:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/plate_scenes.py                    # everything
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/plate_scenes.py r2-hero r2-top     # only these
"""
import math
import sys
from pathlib import Path

from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beam_mount as bm  # noqa: E402
import concepts as cx  # noqa: E402
import plate_concepts as pc  # noqa: E402
import scenes as sc  # noqa: E402

PLATE_A = sc.BUILD / "plate-flat-model.stl"
PLATE_A30 = sc.BUILD / "plate-flat-gap30-model.stl"
PLATE_B = sc.BUILD / "plate-standing-model.stl"

GAP, SLIM = bm.GAP, cx.SLIM_GAP
HALF = sc.HALF                                   # the speaker's sockets, each side of the centre
UNDER_A = pc.ZT - pc.A_T                         # concept A's underside
A_SCREW_Z, B_SCREW_Z = pc.ZT + pc.A_SLOT_UP, pc.ZT + pc.B_SLOT_UP
BACKDROP = (244, 243, 240)                       # behind a part on its own, as round 1's print picture
PAPER = (246, 245, 241)                          # behind the straight-on drawings, as round 1's top and side views

# ---- the M5 flat-head screw as drawn: 90 degree head, hex socket. Looks only, not researched.
FH_D, FH_HEX = 10.0, 3.0
FH_H = (FH_D - 5.0) / 2
assert FH_D <= pc.CSK_D, "the drawn screw head is wider than the countersink"

C_FAR = "[0.74, 0.83, 0.97]"                     # the printed part beyond a section plane
FAR_INK = (61, 95, 154)
C_BED, C_BED_RIM = "[0.34, 0.35, 0.37]", "[0.25, 0.26, 0.28]"   # round 1's print bed

HEADER2 = "\n" + "\n".join(f"{k} = {v};" for k, v in {"FH_D": FH_D, "FH_H": FH_H, "FH_HEX": FH_HEX, "FH_LEN": pc.BOLT_LEN}.items())

LIB2 = r"""
// M5 flat-head socket screw. Origin: the head's flat face, on the hole axis; the shank runs up.
module m5_flat(c) {
    color(c) {
        difference() { cylinder(d1 = FH_D, d2 = 5, h = FH_H); translate([0, 0, -0.01]) cylinder(d = FH_HEX / cos(30), h = 1.8, $fn = 6); }
        translate([0, 0, FH_H - 0.01]) cylinder(d = 5, h = FH_LEN - FH_H, $fn = 24);
    }
}
"""


def render(name, body, view, projection="p", **look):
    """Round 1's render, with this file's SCAD parts added to the scene."""
    return sc.render(name, HEADER2 + LIB2 + body, view, projection, **look)


# ---------------------------------------------------------------- scene parts (SCAD text)

def plate(color, stl=PLATE_A):
    return f'color({color}) import("{stl}", convexity = 10);'


def wall_screws():
    """Concept A's four #8 pan heads and washers on the flange's room face, at the slot centres. The shank stops at the wall."""
    return "\n".join(f"translate([{sx * x}, {pc.FLANGE_T}, {A_SCREW_Z}]) wall_screw({pc.FLANGE_T + sc.WS_WASHER_T}, {sc.C_STEEL}, {sc.C_WASHER});"
                     for sx in (-1, 1) for x in pc.A_SLOT_X)


def flat_bolts(drop=0.0, color=sc.C_STEEL):
    """Concept A's two M5 flat-head screws, flush in their countersinks (drop = 0) or hanging `drop` below, on a dashed line."""
    out, yh = [], pc.y_hole(GAP)
    for sx in (-1, 1):
        out.append(f"translate([{sx * HALF}, {yh}, {UNDER_A - drop}]) m5_flat({color});")
        if drop:
            low = UNDER_A - drop + pc.BOLT_LEN + 1
            n = int((UNDER_A - 2 - low) // 5)
            out += [f"color({color}) translate([{sx * HALF}, {yh}, {low + 5 * i + 1}]) cylinder(d = 1.2, h = 3, $fn = 12);" for i in range(n)]
    return "\n".join(out)


def power_down(color):
    """The power plug in its port, its cable turning DOWN on round 1's wide radius and dropping through the notch
    flat against the wall, as far as the floor."""
    pl, pw, pt = sc.POWER_PLUG
    power_r = bm.PLUG_LEN + bm.BEND_R - pl
    fall = sc.PORT_UP - sc.FLOOR_Z
    return (f"translate([{sc.POWER_AT}, {GAP + bm.RECESS_DEPTH}, {sc.PORT_UP}]) mirror([0, 0, 1]) "
            f"plug({pl}, {pw}, {pt}, {bm.CABLE_D}, {power_r}, {fall}, 0, {fall}, {fall}, {color});")


def line3(img, v, a, b, color, width=4):
    """A straight line between two points of the scene."""
    ImageDraw.Draw(img, "RGBA").line([v.px(a), v.px(b)], fill=color + (255,), width=width)


# ---------------------------------------------------------------- the scenes

def hero():
    """1. Installed, from a seated eye a little to one side: round 1's composition, the plate in true black."""
    scene = f"""
tv(); speaker({GAP});
{plate(sc.C_BLACK)}
{wall_screws()}
{flat_bolts()}
{sc.cables()}
"""
    view = sc.View(eye=(620, 2400, 1100 + sc.FLOOR_Z), center=(0, 60, 150), size=(2000, 1250))
    img, out = render("r2-hero", scene, view, shadow=0.20, blur_px=26, drop_px=14)
    return img, out, view


PART_CAMERA = dict(center=(4, 70, 2), dist=800, azimuth=38, elevation=31)   # one camera for both parts on their own
PART_LOOK = dict(wall=BACKDROP, shadow=0.14, blur_px=22, drop_px=18)         # a part on its own: a plain backdrop and a faint shadow


def part_view(size):
    c = PART_CAMERA["center"]
    return sc.View(sc.orbit(c, PART_CAMERA["dist"], PART_CAMERA["azimuth"], PART_CAMERA["elevation"]), c, size)


def part_flat():
    """2. Concept A on its own, from above and in front, the wall side at the back: the angle of Sonos's product photo."""
    v = part_view((2000, 1125))
    img, out = render("r2-part-flat", plate(sc.C_PART), v, **PART_LOOK)
    f, size = pc.front(GAP), 32
    assert abs(pc.A_T - 3 / 8 * 25.4) < 0.6, "the plate is no longer about 3/8 in thick: its label says so"
    sc.callout(img, v.px((96, pc.FLANGE_T / 2, pc.ZT + pc.FLANGE_UP)), "Wall flange, four screw slots", (150, 250), sc.PART_INK, size=size)
    sc.callout(img, v.px((-90.5, 22, pc.ZT + 29)), "Hidden gussets", (1440, 200), sc.PART_INK, size=size)
    sc.callout(img, v.px((0, 34, pc.ZT - 4)), "Open cable notch", (700, 150), sc.PART_INK, size=size)
    sc.callout(img, v.px((-HALF, pc.y_hole(GAP) + 8, 0)), "Raised boss under each socket", (1400, 760), sc.PART_INK, size=size)
    edge = v.px((20, f, (UNDER_A + pc.ZT) / 2))                  # the plate's front edge: dark, so the leader ends in a white dot
    sc.callout(img, edge, f"Plate {pc.A_T:g} mm (3/8 in)", (1010, 960), sc.PART_INK, size=size, dot=0)
    ImageDraw.Draw(img).ellipse([edge[0] - 7, edge[1] - 7, edge[0] + 7, edge[1] + 7], fill=(255, 255, 255), outline=sc.PART_INK, width=3)
    img.save(out)
    return img, out, v


def part_standing():
    """8. Concept B on its own, from the same camera as picture 2. A card picture: few labels, large."""
    v = part_view((1600, 900))
    img, out = render("r2-part-standing", plate(sc.C_PART, PLATE_B), v, **PART_LOOK)
    f, size, c = pc.front(GAP), 54, pc.B_END_CHAMFER
    rise = pc.B_FLANGE_UP / 2                                    # half way up the ear's 45 degree edge
    sc.callout(img, v.px((pc.B_EAR_START + rise, pc.FLANGE_T / 2, pc.ZT + rise)), "Flange becomes a\n45 degree ear", (40, 190), sc.PART_INK, size=size)
    sc.callout(img, v.px((0, 22, pc.ZT - 7)), "V-shaped\nnotch", (640, 100), sc.PART_INK, size=size)
    sc.callout(img, v.px((-pc.B_SLOT_X, pc.FLANGE_T, B_SCREW_Z)), "One screw slot\nper side", (1090, 110), sc.PART_INK, size=size)
    sc.callout(img, v.px((pc.B_HALF - c / 2, f - c / 2, pc.ZT)), "Straight-cut\nfront corners", (60, 760), sc.PART_INK, size=size)
    img.save(out)
    return img, out, v


def under():
    """3. Installed, from low and close, looking up under the speaker: round 1's camera."""
    scene = f"""
tv(); speaker({GAP});
{plate(sc.C_BLACK)}
{wall_screws()}
{flat_bolts()}
{sc.cables()}
"""
    center = (0, 88, 0)
    v = sc.View(sc.orbit(center, 760, 26, -33), center, (2000, 1250))
    img, out = render("r2-under", scene, v, shadow=0.16, blur_px=22, drop_px=0)
    yh = pc.y_hole(GAP)
    heads = sorted(v.px((sx * HALF, yh, UNDER_A)) for sx in (-1, 1))
    lobe = v.px(((pc.A_HALF + pc.NOTCH_HALF) / 2, 26, UNDER_A))          # the plate's underside behind the speaker, at the wall
    sc.callout(img, lobe, "One piece, black like the speaker", (120, 1060), sc.INK, size=34)
    sc.callout(img, v.px((0, 30, UNDER_A)), "Open cable notch", (760, 960), sc.INK, size=34)
    sc.callout(img, heads[1], "M5 flat-head screw,\nflush with the underside", (1400, 1060), sc.INK, size=34)
    img.save(out)
    return img, out, v


def back():
    """4. Behind the speaker. The speaker is drawn as glass so the whole plate shows; the M5 screws hang below where they go.
    The HDMI cable goes up the wall and the power cable drops through the notch."""
    drop = 40
    scene = f"""
tv();
{plate(sc.C_PART)}
{wall_screws()}
{flat_bolts(drop=drop, color=sc.C_BRASS)}
{sc.cables(hdmi=sc.C_HDMI, power=None)}
{power_down(sc.C_POWER)}
feet({GAP}); ports({GAP});
ghost({GAP}, 0.34);
"""
    center = (25, 78, -2)
    v = sc.View(sc.orbit(center, 1040, 33, 17), center, (2000, 1125))
    img, out = render("r2-back", scene, v)
    yh, up = pc.y_hole(GAP), GAP + bm.RECESS_DEPTH - bm.PLUG_LEN - bm.BEND_R      # `up`: where both cables run along the wall
    sc.callout(img, None, "TV", (70, 70), sc.INK)
    hx, hy = v.px((sc.HDMI_AT - 5, up, sc.BODY_TOP + 40))
    sc.callout(img, (hx, hy), "HDMI, up the wall", (hx - 400, hy - 6), sc.HDMI_INK)
    sc.callout(img, v.px((pc.A_SLOT_X[1] + 8, pc.FLANGE_T / 2, pc.ZT + pc.FLANGE_UP)), "Wall flange, hidden\nbehind the speaker", (60, 330), sc.PART_INK)
    sc.callout(img, v.px((pc.A_SLOT_X[1], pc.FLANGE_T + 4, A_SCREW_Z)), "Two #8 screws and\nwashers per flange", (60, 520), sc.INK)
    sc.callout(img, v.px((bm.FOOT_X0 + 30, GAP + bm.FOOT_Y, -1)), "Rubber feet rest\non the plate", (60, 760), sc.INK)
    sc.callout(img, v.px((HALF, yh, UNDER_A - drop + 3)), f"M5 x {pc.BOLT_LEN:g} flat-head screw,\nup through the boss", (200, 960), sc.BRASS_INK)
    g0, g1 = pc.GUSSET_X[1]
    sc.callout(img, v.px((-(g0 + g1) / 2, 20, pc.ZT + 30)), "Gussets brace\nthe flange", (1560, 330), sc.PART_INK)
    sc.callout(img, v.px((-HALF, yh - 10, 0)), "Boss under the\nspeaker's socket", (1560, 830), sc.PART_INK)
    sc.callout(img, v.px((sc.POWER_AT, up, UNDER_A - 95)), "Power, down\nthrough the notch", (1170, 960), sc.POWER_INK)
    img.save(out)
    return img, out, v


def top():
    """5. Straight down into the gap behind the speaker, the TV taken away."""
    scene = f"""
color([0.80, 0.78, 0.73]) translate([-700, -80, -100]) cube([1400, 80, 300]);        // the wall, cut
color([0.45, 0.44, 0.42]) translate([-700, -1.2, -100]) cube([1400, 1.2, 300.5]);     // its face
speaker({GAP});
{plate(sc.C_PART)}
{wall_screws()}
{sc.cables(hdmi=sc.C_HDMI, power=None, top=sc.BODY_TOP + 2)}
{power_down(sc.C_POWER)}
"""
    v = sc.TopView(center=(0, 64), width_mm=520, size=(2000, 820))
    img, out = render("r2-top", scene, v, projection="o", wall=PAPER)
    on_speaker = GAP + bm.RECESS_DEPTH + 30                          # a row of labels on the speaker's top
    right = -(pc.A_HALF + 15)                                        # a column of labels beside the plate's -X end
    g0, g1 = pc.GUSSET_X[1]
    # +X is on the LEFT of this picture
    sc.dimension(img, v.px((170, 0)), v.px((170, GAP)), f"{GAP:g} mm ({sc.inches(GAP)})", side=1)
    sc.dimension(img, v.px((pc.NOTCH_HALF, -16)), v.px((-pc.NOTCH_HALF, -16)), f"{2 * pc.NOTCH_HALF:g} mm open notch", side=-1)
    sc.callout(img, None, "Wall", v.px((235, -26)), sc.INK, anchor="lm")
    sc.callout(img, None, "Speaker, from above", v.px((235, on_speaker)), sc.INK, anchor="lm")
    sc.callout(img, v.px((-100, pc.FLANGE_T / 2)), "Wall flange", v.px((right, 3)), sc.PART_INK, anchor="lm")
    sc.callout(img, v.px((-(g0 + g1) / 2, 26)), "Gusset", v.px((right, 24)), sc.PART_INK, anchor="lm")
    sc.callout(img, v.px((-104, 42)), "Plate, going under\nthe speaker", v.px((right, 51)), sc.PART_INK, anchor="lm")
    sc.callout(img, v.px((sc.HDMI_AT, GAP - 6)), "HDMI plug. Its cable\nturns up the wall.", v.px((sc.HDMI_AT + 30, on_speaker)), sc.HDMI_INK, anchor="mm")
    sc.callout(img, v.px((sc.POWER_AT, GAP - 4)), "Power plug. Its cable drops\ndown through the notch.", v.px((sc.POWER_AT - 30, on_speaker)), sc.POWER_INK, anchor="mm")
    img.save(out)
    return img, out, v


def side(name, gap, stl, plug_len, cable_d, bend_r):
    """6. Straight along the wall, cut on the HDMI port's line, with the plug and its cable left whole. The plate is solid
    where the cut crosses it; the flange and the gussets stand beside the plug, beyond the cut, and are drawn pale. The
    same framing for both gaps: how far the speaker stands off the wall is the point."""
    cut = sc.HDMI_AT + bm.PLUG_W / 2 + 0.25                       # the speaker opens just outboard of the plug, as in round 1
    sec = sc.HDMI_AT                                              # the plate's section, on the port's centre line
    scene = f"""
module cut_open() {{ intersection() {{ children(); color(C_CUT) translate([-1500, -300, -600]) cube([1500 + {cut}, 900, 1600]); }} }}
color([0.80, 0.78, 0.73]) translate([-700, -80, -400]) cube([700, 80, 1200]);        // the wall, cut
color([0.45, 0.44, 0.42]) translate([-700, -1.2, -400]) cube([700, 1.2, 1200.5]);    // its face
tv();
cut_open() speaker({gap});
intersection() {{ color({C_FAR}) import("{stl}", convexity = 10); color({sc.C_PART}) translate([-1500, -300, -600]) cube([1500 + {sec}, 900, 1600]); }}
{sc.cables(gap, hdmi=sc.C_HDMI, power=None, plug_len=plug_len, cable_d=cable_d, bend_r=bend_r)}
"""
    center, half_h, size, big = (0.0, 83.0, 85.0), 155.0, (1600, 2120), 54
    v = sc.View((half_h / sc.TAN, center[1], center[2]), center, size, ortho=True)
    img, out = render(name, scene, v, projection="o", wall=PAPER)
    d = ImageDraw.Draw(img, "RGBA")
    front, up = gap + bm.BEAM_D, gap + bm.RECESS_DEPTH - plug_len - bend_r
    zd, zg = -55.0, sc.BODY_TOP + 13.0
    for y, z in ((0, UNDER_A - 4), (front, -4)):                  # the stand-off: wall to the speaker's front
        d.line([v.px((0, y, z)), v.px((0, y, zd - 4))], fill=sc.INK + (255,), width=3)
    sc.dimension(img, v.px((0, 0, zd)), v.px((0, front, zd)), f"{front:g} mm ({sc.inches(front)})", size=big, side=1)
    sc.dimension(img, v.px((0, 0, zg)), v.px((0, gap, zg)), f"Gap {gap:g} mm ({sc.inches(gap)})", size=big, to=v.px((0, gap + 7, zg + 15)))
    sc.callout(img, None, "Wall", v.px((0, -17, 222)), sc.INK, size=big, anchor="mm")
    sc.callout(img, None, "TV", v.px((0, sc.TV_OFF + sc.TV_T / 2, 205)), sc.INK, size=big, anchor="mm")
    sc.callout(img, None, "Speaker", v.px((0, gap + 64, 46)), sc.INK, size=big, anchor="mm")
    sc.callout(img, v.px((0, up + cable_d / 2, sc.BODY_TOP + 50)), "HDMI cable", v.px((0, up + 26, sc.BODY_TOP + 53)), sc.HDMI_INK, size=big)
    sc.callout(img, v.px((0, pc.front(gap) - 14, UNDER_A + 3)), "Plate", v.px((0, front + 12, -30)), sc.PART_INK, size=big)
    sc.callout(img, v.px((0, pc.FLANGE_T + 6, pc.ZT + 6)), "Flange and gussets,\nbeside the plug", v.px((0, 5, -36)), FAR_INK, size=big)
    img.save(out)
    return img, out, v


def side_50():
    return side("r2-side-50", GAP, PLATE_A, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)


def side_30():
    return side("r2-side-30", SLIM, PLATE_A30, cx.SLIM_PLUG_LEN, cx.SLIM_CABLE_D, cx.SLIM_BEND_R)


def bed_scad(x0, y0, z, bed):
    """The printer's bed: a slab with its top face at z and its corner at (x0, y0), as round 1 drew it."""
    return (f"color({C_BED}) translate([{x0}, {y0}, {z - 3}]) cube([{bed}, {bed}, 3]);\n"
            f"color({C_BED_RIM}) translate([{x0 - 6}, {y0 - 6}, {z - 5}]) cube([{bed + 12}, {bed + 12}, 2]);")


def print_flat():
    """7. Concept A as it would print: lying flat, the plate's underside on the bed. A card picture: two labels, large."""
    bed, f = pc.PRINTER["bed_mm"], pc.front(GAP)
    y0 = f / 2 - bed / 2                                          # the part in the middle of the bed
    scene = f"""
{bed_scad(-bed / 2, y0, UNDER_A, bed)}
{plate(sc.C_PART)}
"""
    center = (0, f / 2 + 20, UNDER_A + 6)
    v = sc.View(sc.orbit(center, 800, 8, 42), center, (1600, 900))
    img, out = render("r2-print-flat", scene, v, wall=BACKDROP)
    size, z, white = 58, UNDER_A, (255, 255, 255)
    ya, yb = f + 28, y0 + bed + 20            # the part's length, measured on the bed in front of it; the bed's, just off its front edge
    for sx in (-1, 1):
        line3(img, v, (sx * pc.A_HALF, f - pc.A_R_FRONT, z), (sx * pc.A_HALF, ya + 8, z), white)
        line3(img, v, (sx * bed / 2, yb - 9, z), (sx * bed / 2, yb + 9, z), sc.INK)
    line3(img, v, (pc.A_HALF, ya, z), (-pc.A_HALF, ya, z), white)
    line3(img, v, (bed / 2, yb, z), (-bed / 2, yb, z), sc.INK)
    sc.callout(img, None, f"{2 * pc.A_HALF:g} mm long", v.px((0, ya, z)), sc.PART_INK, size=size, anchor="mm")
    sc.callout(img, None, f"Bed {bed:g} mm", v.px((0, yb + 38, z)), sc.INK, size=size, anchor="mm")
    img.save(out)
    return img, out, v


def print_standing():
    """9. Concept B as it would print: standing on one end, its length upright, beside a marker at the printer's height.
    A card picture: two labels, large. Its own frame: the bed's corner at the origin, Z up from the bed."""
    bed, height, tall, f = pc.PRINTER["bed_mm"], pc.PRINTER["height_mm"], 2 * pc.B_HALF, pc.front(GAP)
    z_mid = pc.ZT + (pc.B_FLANGE_UP - pc.B_T_WALL) / 2             # the part's middle, through its thickness and its ears
    xw, y0 = bed / 2 - f / 2, bed / 2 + z_mid                      # use frame to bed frame: (x, y, z) = (xw + Y, y0 - Z, B_HALF - X)
    ears, face = y0 - pc.ZT - pc.B_FLANGE_UP, y0 - pc.ZT            # the ears' tips, toward the camera, and the plate's top face
    xl, xr, post, rod = xw - 26, xw + f + 26, face + pc.B_T_FRONT / 2, 3.0     # the marker: a post beside the part and a bar over it
    scene = f"""
{bed_scad(0, 0, 0, bed)}
color({sc.C_PART}) translate([{xw}, {y0}, {pc.B_HALF}]) rotate([0, 0, -90]) rotate([0, 90, 0]) import("{PLATE_B}", convexity = 10);
color([0.16, 0.18, 0.22]) {{
    translate([{xr - rod / 2}, {post - rod / 2}, 0]) cube([{rod}, {rod}, {height}]);
    translate([{xl - rod / 2}, {post - rod / 2}, {height - rod / 2}]) cube([{xr - xl + rod}, {rod}, {rod}]);
}}
"""
    center = (bed / 2 - 26, bed / 2, height / 2 - 12)
    a, e, dist = math.radians(22), math.radians(15), 1040          # from the front and the right: the plate's face is lit, the ears show their slots
    eye = (center[0] + dist * math.sin(a) * math.cos(e), center[1] - dist * math.cos(a) * math.cos(e), center[2] + dist * math.sin(e))
    v = sc.View(eye, center, (1600, 1200))
    img, out = render("r2-print-standing", scene, v, wall=BACKDROP)
    size, white = 60, (255, 255, 255)
    xd = xw - 30                                                   # the part's height, measured beside the ears' tips
    line3(img, v, (xw - 4, ears, tall), (xd - 8, ears, tall), sc.PART_INK)
    line3(img, v, (xw - 4, ears, 0), (xd - 8, ears, 0), white)
    line3(img, v, (xd, ears, 0), (xd, ears, tall), sc.PART_INK)
    mx, my = v.px((xd, ears, tall / 2))
    sc.callout(img, None, f"{tall:g} mm tall", (mx - 26, my), sc.PART_INK, size=size, anchor="rm")
    sc.callout(img, v.px((xr - 50, post, height)), f"Printer height {height:g} mm", (1540, 90), sc.INK, size=size, anchor="rm")
    img.save(out)
    return img, out, v


def wall():
    """10. Concept A screwed to the wall, before the speaker goes on."""
    scene = f"""
{plate(sc.C_PART)}
{wall_screws()}
"""
    center = (0, 60, 6)
    v = sc.View(sc.orbit(center, 760, 33, 22), center, (2000, 1125))
    img, out = render("r2-wall", scene, v, shadow=0.22, blur_px=30, drop_px=22)
    sc.callout(img, v.px((pc.A_SLOT_X[1], pc.FLANGE_T + 4, A_SCREW_Z)), "Four #8 screws and washers", (110, 300), sc.INK, size=32)
    sc.callout(img, v.px((-HALF, pc.y_hole(GAP) + 9, 0)), "Two bosses meet the\nspeaker's sockets", (1500, 800), sc.PART_INK, size=32)
    foot = (bm.FOOT_X0 + 18, GAP + bm.BEAM_D - bm.FOOT_Y, pc.ZT)     # on the line of a front foot strip
    sc.callout(img, v.px(foot), "The speaker's feet\nsit on the plate", (560, 960), sc.PART_INK, size=32)
    img.save(out)
    return img, out, v


SCENES = {"hero": hero, "part-flat": part_flat, "under": under, "back": back, "top": top, "side-50": side_50, "side-30": side_30,
          "print-flat": print_flat, "part-standing": part_standing, "print-standing": print_standing, "wall": wall}

if __name__ == "__main__":
    for key in (sys.argv[1:] or SCENES):
        SCENES[key.removeprefix("r2-").removesuffix(".png")]()
