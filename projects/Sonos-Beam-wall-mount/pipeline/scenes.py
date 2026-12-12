#!/usr/bin/env python3
"""Scene renders of the real STLs (OpenSCAD preview) and the to-scale drawings (matplotlib), into images/.

Everything is in the mount's use frame: X along the wall, Y out from the wall, Z up, Z = 0 the pad tops.
Facing the wall from the room, +X is on the LEFT. The numbers come from beam_mount.py and concepts.py;
the few that are scene dressing (the speaker stand-in's looks, the TV, the fastener heads) are named here.

OpenSCAD's preview lights a wall differently from every angle, so the wall is never geometry: it is the
render's background, repainted afterwards (finish()). Renders are made at twice the size and scaled down.

Run from the vault root after beam_mount.py and concepts.py:
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/scenes.py            # everything
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/scenes.py hero top   # only these
"""
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beam_mount as bm  # noqa: E402
import concepts as cx  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
IMAGES = PROJECT / "images"
BUILD = PROJECT / "build"
SCRATCH = Path("/tmp/claude-1000/s/253594996727/scratchpad/scenes")
OPENSCAD = Path.home() / ".local/bin/openscad"
FOV = 22.5                       # OpenSCAD's fixed field of view, degrees, top to bottom
TAN = math.tan(math.radians(FOV / 2))
BACKGROUND = (248, 248, 248)     # the Tomorrow colour scheme's background, exactly
WALL_RGB = (236, 233, 226)       # what the background is repainted to: a light wall
SS = 2                           # supersampling
FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"

ARM_MODEL = PROJECT / "beam-mount-arm-model.stl"     # use frame
ARM_PRINT = PROJECT / "beam-mount-arm.stl"           # print frame
GUIDE_STL = PROJECT / "beam-mount-guide.stl"
SLIM_MODEL = BUILD / "arm-gap30-model.stl"
ONE_PIECE = BUILD / "one-piece-model.stl"

# ---- the speaker stand-in, from the project's research (brief.md) where beam_mount.py does not carry it
HALF = bm.HOLE_SPACING / 2
BODY_TOP = bm.BEAM_H - bm.FOOT_STANDOFF          # body bottom is Z = 0, the socket rim plane
RECESS_TOP = bm.RECESS_H - bm.FOOT_STANDOFF
PORT_UP = bm.PORT_Z - bm.FOOT_STANDOFF
FOOT_X1 = 257.5                                  # outer end of each foot strip from the centreline
HDMI_AT, POWER_AT = bm.HDMI_X, -bm.HDMI_X        # HDMI on the LEFT seen from the front of the speaker, which is +X
PLUG_T = 10.0                                    # HDMI plug thickness
# looks only, not measured: the recess's corner radius, the solid top and bottom plates, the other ports
RECESS_R, BAND0, BAND1 = 10.0, 5.0, BODY_TOP - 5.0
ETH_AT, BUTTON_AT = 21.0, -19.0
POWER_PLUG = (30.0, 24.0, 14.0)                  # length, width, thickness: drawn, not researched

# ---- the room: a 55 in TV on the wall above
TV_W, TV_H, TV_T, TV_OFF, TV_ABOVE = 1232.0, 713.0, 50.0, 25.0, 75.0
TV_Z0 = BODY_TOP + TV_ABOVE
FLOOR_Z = -760.0                                 # the speaker's underside 760 mm (30 in) above the floor
CABLE_TOP = TV_Z0 + 150.0                        # the cables run up behind the TV
CABLE_DRIFT = 30.0                               # and lean toward each other on the way, as loose cables do

# ---- fasteners as drawn
WS_HEAD_D, WS_HEAD_H = 8.2, 2.9                  # #8 pan head
WS_WASHER_D, WS_WASHER_T = 11.1, 1.2             # #8 flat washer, 7/16 in across
M5_HEAD_D, M5_HEAD_H, M5_WASHER_D = 8.5, 5.0, 14.0   # socket cap head, washer between 12 and 15 across

SONOS_MOUNT_GAP = 23.0                           # the brief: bought mounts, Sonos's own included, leave 21 to 25 mm
HDMI_TIP = 11.0                                  # the metal end of an HDMI plug as sketched: drawn, not researched
SOCKET_RIM = 9.0                                 # the socket's rim as sketched: drawn, not researched

# ---- colours (OpenSCAD's preview renders a face at about 0.3 to 0.7 of its colour)
C_BLACK = "[0.10, 0.10, 0.105]"                  # the printed parts as they will look
C_PART = "[0.40, 0.60, 0.88]"                    # the printed parts in the explaining views
C_STEEL, C_WASHER = "[0.86, 0.87, 0.89]", "[0.70, 0.71, 0.74]"
C_BRASS = "[1.0, 0.74, 0.10]"                    # the M5 screws in the explaining views
C_HDMI, C_POWER, C_CORD = "[0.95, 0.36, 0.14]", "[0.62, 0.30, 0.76]", "[0.085, 0.085, 0.09]"
INK, PART_INK, HDMI_INK, POWER_INK, BRASS_INK = (27, 36, 48), (31, 79, 168), (176, 58, 16), (110, 44, 140), (138, 94, 0)

HEADER = "\n".join(f"{k} = {v};" for k, v in {
    "W": bm.BEAM_W, "D": bm.BEAM_D, "TOP": BODY_TOP, "STANDOFF": bm.FOOT_STANDOFF,
    "RECESS_HALF_W": bm.RECESS_HALF_W, "RECESS_DEPTH": bm.RECESS_DEPTH, "RECESS_TOP": RECESS_TOP, "RECESS_R": RECESS_R,
    "FOOT_Y": bm.FOOT_Y, "FOOT_W": bm.FOOT_W, "FOOT_X0": bm.FOOT_X0, "FOOT_X1": FOOT_X1,
    "PORT_UP": PORT_UP, "HDMI_AT": HDMI_AT, "POWER_AT": POWER_AT, "ETH_AT": ETH_AT, "BUTTON_AT": BUTTON_AT,
    "BAND0": BAND0, "BAND1": BAND1,
    "TV_W": TV_W, "TV_H": TV_H, "TV_T": TV_T, "TV_OFF": TV_OFF, "TV_Z0": TV_Z0,
    "FIX_T": bm.FIX_T, "SCREW_D": bm.SCREW_D, "WS_HEAD_D": WS_HEAD_D, "WS_HEAD_H": WS_HEAD_H,
    "WS_WASHER_D": WS_WASHER_D, "WS_WASHER_T": WS_WASHER_T,
    "BOLT_LEN": bm.BOLT_LEN, "WASHER_T": bm.WASHER_T, "M5_HEAD_D": M5_HEAD_D, "M5_HEAD_H": M5_HEAD_H, "M5_WASHER_D": M5_WASHER_D,
}.items())

LIB = r"""
$fn = 48;
C_TV = [0.15, 0.15, 0.16]; C_SCREEN = [0.06, 0.07, 0.09];
C_PLASTIC = [0.20, 0.20, 0.21]; C_GRILLE = [0.31, 0.31, 0.325]; C_FOOT = [0.11, 0.11, 0.11];
C_GHOST = [0.30, 0.32, 0.36]; C_CUT = [0.30, 0.30, 0.32]; C_PORT = [0.50, 0.51, 0.54]; C_BUTTON = [0.80, 0.80, 0.82];

module stadium(w, d) { hull() for (sx = [-1, 1]) translate([sx * (w - d) / 2, 0]) circle(d = d, $fn = 120); }

// the connector recess: open to the rear and the bottom
module recess(gap) {
    translate([0, gap + RECESS_DEPTH, 0]) rotate([90, 0, 0]) linear_extrude(RECESS_DEPTH + 1) hull() {
        for (sx = [-1, 1]) translate([sx * (RECESS_HALF_W - RECESS_R), RECESS_TOP - RECESS_R]) circle(r = RECESS_R);
        translate([-RECESS_HALF_W, -1]) square([2 * RECESS_HALF_W, 1]);
    }
}
module body(gap, z0, z1) {
    difference() {
        translate([0, gap + D / 2, z0]) linear_extrude(z1 - z0) stadium(W, D);
        recess(gap);
    }
}
module feet(gap) {
    color(C_FOOT) for (sx = [-1, 1]) for (y = [gap + FOOT_Y, gap + D - FOOT_Y])
        translate([sx > 0 ? FOOT_X0 : -FOOT_X1, y - FOOT_W / 2, -STANDOFF]) cube([FOOT_X1 - FOOT_X0, FOOT_W, STANDOFF]);
}
module ports(gap) {                       // on the recess's front wall, facing the wall
    y = gap + RECESS_DEPTH;
    color(C_PORT) {
        translate([HDMI_AT - 7.5, y - 0.4, PORT_UP - 3]) cube([15, 0.5, 6]);
        translate([POWER_AT - 11, y - 0.4, PORT_UP - 6]) cube([22, 0.5, 12]);
        translate([ETH_AT - 8, y - 0.4, PORT_UP - 6.5]) cube([16, 0.5, 13]);
    }
    color(C_BUTTON) translate([BUTTON_AT, y, PORT_UP]) rotate([90, 0, 0]) cylinder(d = 9, h = 0.6);
}
module speaker(gap) {                     // solid plastic top and bottom, the grille band between
    color(C_PLASTIC) body(gap, 0, BAND0);
    color(C_GRILLE) body(gap, BAND0, BAND1);
    color(C_PLASTIC) body(gap, BAND1, TOP);
    feet(gap);
    ports(gap);
}
module ghost(gap, a) { color(C_GHOST, a) body(gap, 0, TOP); }

module tv() {
    color(C_TV) translate([-TV_W / 2, TV_OFF, TV_Z0]) cube([TV_W, TV_T, TV_H]);
    color(C_SCREEN) translate([-TV_W / 2 + 9, TV_OFF + TV_T - 0.5, TV_Z0 + 9]) cube([TV_W - 18, 1, TV_H - 18]);
}

// #8 pan head and washer on the flat seat, the shank running into the wall. Origin: the seat, on the hole axis.
module wall_screw(len, c_head, c_washer) {
    color(c_washer) rotate([-90, 0, 0]) difference() { cylinder(d = WS_WASHER_D, h = WS_WASHER_T); translate([0, 0, -1]) cylinder(d = SCREW_D + 0.5, h = 3); }
    color(c_head) translate([0, WS_WASHER_T, 0]) rotate([-90, 0, 0]) difference() {
        hull() { cylinder(d = WS_HEAD_D, h = WS_HEAD_H * 0.55); cylinder(d = WS_HEAD_D * 0.72, h = WS_HEAD_H); }
        for (a = [0, 90]) rotate([0, 0, a]) translate([-2.4, -0.5, WS_HEAD_H - 1.3]) cube([4.8, 1.0, 2]);
    }
    color(c_head) translate([0, WS_WASHER_T, 0]) rotate([90, 0, 0]) cylinder(d = SCREW_D, h = len, $fn = 24);
}
// M5 socket cap screw and washer. Origin: the washer's seat (the pocket's ceiling), on the hole axis; the shank runs up.
module m5(c_bolt, c_washer) {
    color(c_washer) translate([0, 0, -WASHER_T]) difference() { cylinder(d = M5_WASHER_D, h = WASHER_T); translate([0, 0, -1]) cylinder(d = 5.4, h = 3); }
    color(c_bolt) {
        translate([0, 0, -WASHER_T - M5_HEAD_H]) difference() { cylinder(d = M5_HEAD_D, h = M5_HEAD_H); translate([0, 0, -0.01]) cylinder(d = 4.7, h = 2.6, $fn = 6); }
        translate([0, 0, -WASHER_T]) cylinder(d = 5, h = BOLT_LEN, $fn = 24);
    }
}

module bar(w, t, len, r) {                // a rounded bar from the origin toward -Y, centred on X and Z
    hull() for (sx = [-1, 1]) for (sz = [-1, 1]) translate([sx * (w / 2 - r), 0, sz * (t / 2 - r)]) rotate([90, 0, 0]) cylinder(r = r, h = len, $fn = 24);
}
// A cable from the origin heading for the wall: a quarter turn up on centreline radius r, straight up the wall,
// and between heights z1 and z2 above the origin a lean of `drift` along the wall. Cut off at `rise`.
module cable_up(d, r, rise, drift, z1, z2) {
    translate([0, 0, r]) rotate([0, 90, 0]) rotate([0, 0, -90]) rotate_extrude(angle = 90, $fn = 96) translate([r, 0]) circle(d = d, $fn = 24);
    translate([0, -r, r]) cylinder(d = d, h = max(0.01, min(rise, z1) - r), $fn = 24);
    if (rise > z1) {
        n = 24;
        for (i = [0 : n - 1]) hull() for (j = [i, i + 1]) {
            t = j / n;
            translate([drift * (3 * t * t - 2 * t * t * t), -r, z1 + (z2 - z1) * t]) sphere(d = d, $fn = 16);
        }
        translate([drift, -r, z2]) cylinder(d = d, h = max(0.01, rise - z2), $fn = 24);
    }
}
module plug(len, w, t, cable_d, bend_r, rise, drift, z1, z2, c) {   // port face at the origin; the moulded body, the stiff boot, then the cable
    body = len * 0.62;
    color(c) {
        bar(w, t, body, 2.5);
        hull() { translate([0, -body + 0.01, 0]) bar(w * 0.8, t * 0.9, 0.01, 2.5); translate([0, -len + 0.01, 0]) rotate([90, 0, 0]) cylinder(d = cable_d + 2.5, h = 0.01, $fn = 24); }
        translate([0, -len, 0]) cable_up(cable_d, bend_r, rise, drift, z1, z2);
    }
}
"""


def orbit(center, dist, azimuth, elevation):
    """An eye `dist` from `center`: azimuth in degrees from straight out of the wall (+Y) toward +X, elevation up from level."""
    a, e = math.radians(azimuth), math.radians(elevation)
    return (center[0] + dist * math.sin(a) * math.cos(e), center[1] + dist * math.cos(a) * math.cos(e), center[2] + dist * math.sin(e))


class View:
    """A camera at `eye` looking at `center`, Z up, and where a point of the scene lands in the finished image."""

    def __init__(self, eye, center, size, ortho=False):
        self.eye, self.center, self.size, self.ortho = np.array(eye, float), np.array(center, float), size, ortho
        f = self.center - self.eye
        self.dist = float(np.linalg.norm(f))
        self.f = f / self.dist
        r = np.cross(self.f, (0, 0, 1))
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)

    def camera(self):
        return ",".join(f"{v:.3f}" for v in (*self.eye, *self.center))

    def px(self, p):
        d = np.array(p, float) - self.eye
        depth = self.dist if self.ortho else float(d @ self.f)
        w, h = self.size
        return (w / 2 * (1 + float(d @ self.r) / (depth * TAN * w / h)), h / 2 * (1 - float(d @ self.u) / (depth * TAN)))


class TopView:
    """Straight down, orthographic, the wall at the top of the picture and +X on the left, as seen standing in the room."""

    def __init__(self, center, width_mm, size):
        self.center, self.size = center, size
        self.scale = size[0] / width_mm                       # pixels per mm
        self.dist = size[1] / self.scale / 2 / TAN

    def camera(self):
        return f"{self.center[0]},{self.center[1]},0,0,0,180,{self.dist:.3f}"

    def px(self, p):
        return (self.size[0] / 2 + (self.center[0] - p[0]) * self.scale, self.size[1] / 2 + (p[1] - self.center[1]) * self.scale)


def finish(raw, out, size, shadow=0.0, blur_px=0.0, drop_px=0.0, wall=WALL_RGB):
    """Repaint the background as the wall, with a soft shadow of everything in the scene if asked, and scale down."""
    a = np.asarray(Image.open(raw).convert("RGB"))
    bg = (a == BACKGROUND).all(axis=2)
    res = a.astype(np.float32)
    paint = np.empty_like(res)
    paint[:] = wall
    if shadow > 0:
        solid = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8))
        solid = solid.transform(solid.size, Image.AFFINE, (1, 0, 0, 0, 1, -drop_px * SS))          # the shadow falls a little below
        soft = np.asarray(solid.filter(ImageFilter.GaussianBlur(blur_px * SS)), dtype=np.float32) / 255
        paint *= (1 - shadow * soft)[..., None]
    res[bg] = paint[bg]
    img = Image.fromarray(res.astype(np.uint8)).resize(size, Image.LANCZOS)
    img.save(out)
    return img


def render(name, body, view, projection="p", **look):
    """Write the scene to scratch, render it at SS times the size, finish it into images/<name>.png."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(exist_ok=True)
    scad, raw, out = SCRATCH / f"{name}.scad", SCRATCH / f"{name}-raw.png", IMAGES / f"{name}.png"
    scad.write_text(HEADER + LIB + body)
    cmd = [str(OPENSCAD), "--backend=Manifold", "--preview", f"--camera={view.camera()}", "--colorscheme=Tomorrow",
           f"--imgsize={view.size[0] * SS},{view.size[1] * SS}", f"--projection={projection}", "-o", str(raw), str(scad)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not raw.exists():
        print(r.stderr[-2000:])
        raise SystemExit(f"openscad failed on {name}")
    img = finish(raw, out, view.size, **look)
    print("rendered", out)
    return img, out


# ---------------------------------------------------------------- labels drawn on a finished render

def inches(mm):
    """A tape-measure reading of a length in mm: the simplest fraction within about 1/32 in, else the nearest 1/16.
    Under half an inch: the nearest 1/32."""
    x = mm / 25.4
    if x < 0.5:
        f = Fraction(round(x * 32), 32)
    else:
        f = next((Fraction(round(x * n), n) for n in (1, 2, 4, 8, 16) if abs(round(x * n) / n - x) <= 0.035), Fraction(round(x * 16), 16))
    whole, part = divmod(f, 1)
    return f"{whole}-{part} in" if whole and part else f"{whole or part} in"


def font(px, bold=True):
    return ImageFont.truetype(str(FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), px)


def callout(img, at, text, to, color=INK, size=30, anchor="lm", dot=5):
    """A label at pixel `to` with a leader line to the point `at` (None for no leader)."""
    d = ImageDraw.Draw(img, "RGBA")
    f = font(size)
    box = d.multiline_textbbox(to, text, font=f, anchor=anchor, spacing=6)
    pad = 9
    box = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
    if at is not None:
        cx_, cy_ = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        start = (min(max(at[0], box[0]), box[2]), min(max(at[1], box[1]), box[3]))      # the box point nearest the target
        if start == tuple(at):
            start = (cx_, cy_)
        d.line([start, tuple(at)], fill=(255, 255, 255, 230), width=9)
        d.line([start, tuple(at)], fill=color + (255,), width=4)
        if dot:
            d.ellipse([at[0] - dot, at[1] - dot, at[0] + dot, at[1] + dot], fill=color + (255,))
    d.rounded_rectangle(box, radius=8, fill=(255, 255, 255, 235), outline=color + (255,), width=2)
    d.multiline_text(to, text, font=f, fill=color + (255,), anchor=anchor, spacing=6)


def dimension(img, a, b, text, color=INK, size=30, side=1, gap=14, tick=14, to=None, anchor="lm"):
    """A dimension line between pixels a and b with end ticks and its text beside the middle, or at `to` on a leader."""
    d = ImageDraw.Draw(img, "RGBA")
    d.line([tuple(a), tuple(b)], fill=color + (255,), width=3)
    vx, vy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(vx, vy)
    nx, ny = -vy / n, vx / n
    for p in (a, b):
        d.line([(p[0] - nx * tick, p[1] - ny * tick), (p[0] + nx * tick, p[1] + ny * tick)], fill=color + (255,), width=3)
    if to is not None:
        return callout(img, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), text, to, color=color, size=size, anchor=anchor, dot=0)
    mid = ((a[0] + b[0]) / 2 + nx * side * gap, (a[1] + b[1]) / 2 + ny * side * gap)
    horizontal = abs(vx) >= abs(vy)
    anchor = ("mb" if ny * side < 0 else "mt") if horizontal else ("lm" if nx * side > 0 else "rm")
    callout(img, None, text, mid, color=color, size=size, anchor=anchor)


# ---------------------------------------------------------------- scene parts (SCAD text)

def arms(color, stl=ARM_MODEL):
    return f'color({color}) for (sx = [-1, 1]) translate([sx * {HALF}, 0, 0]) import("{stl}", convexity = 6);'


def wall_screws(head=C_STEEL, washer=C_WASHER):
    """Pan heads and washers on their seats. The shank is drawn only as far as the wall: the wall is the background."""
    return "\n".join(f"translate([{sx * HALF}, {bm.FIX_T}, {z}]) wall_screw({bm.FIX_T + WS_WASHER_T}, {head}, {washer});" for sx in (-1, 1) for z in bm.SCREW_Z)


def bolts(gap=bm.GAP, drop=0.0, bolt=C_STEEL, washer=C_WASHER):
    """The two M5 screws, in place (drop = 0) or hanging `drop` below where they go, on a dashed line."""
    out = []
    for sx in (-1, 1):
        out.append(f"translate([{sx * HALF}, {bm.y_hole(gap)}, {-bm.STACK - drop}]) m5({bolt}, {washer});")
        if drop:
            top, low = bm.under(bm.y_hole(gap), gap) - 2, -bm.STACK - drop + bm.BOLT_LEN + 1
            n = int((top - low) // 5)
            out += [f"color({bolt}) translate([{sx * HALF}, {bm.y_hole(gap)}, {low + 5 * i + 1}]) cylinder(d = 1.2, h = 3, $fn = 12);" for i in range(n)]
    return "\n".join(out)


def cables(gap=bm.GAP, hdmi=C_CORD, power=C_CORD, top=CABLE_TOP, plug_len=bm.PLUG_LEN, cable_d=bm.CABLE_D, bend_r=bm.BEND_R):
    """The HDMI plug in its port, its cable turning up and running to `top`; the power cord too unless power is None."""
    y, rise = gap + bm.RECESS_DEPTH, top - PORT_UP
    z1, z2 = BODY_TOP + 4 - PORT_UP, TV_Z0 - 4 - PORT_UP          # the lean happens in the open, between the speaker and the TV
    out = f"translate([{HDMI_AT}, {y}, {PORT_UP}]) plug({plug_len}, {bm.PLUG_W}, {PLUG_T}, {cable_d}, {bend_r}, {rise}, {-CABLE_DRIFT}, {z1}, {z2}, {hdmi});"
    if power:
        pl, pw, pt = POWER_PLUG
        power_r = plug_len + bend_r - pl                         # a wider turn, so both cables go up the wall side by side
        out += f"\ntranslate([{POWER_AT}, {y}, {PORT_UP}]) plug({pl}, {pw}, {pt}, {bm.CABLE_D}, {power_r}, {rise}, {CABLE_DRIFT}, {z1}, {z2}, {power});"
    return out


# ---------------------------------------------------------------- the scenes

def hero():
    """1. Installed, from a seated eye a little to one side. The mount in true black."""
    scene = f"""
tv(); speaker({bm.GAP});
{arms(C_BLACK)}
{wall_screws()}
{bolts()}
{cables()}
"""
    view = View(eye=(620, 2400, 1100 + FLOOR_Z), center=(0, 60, 150), size=(2000, 1250))   # a seated eye 1.1 m above the floor, 2.4 m from the wall
    return render("hero", scene, view, shadow=0.20, blur_px=26, drop_px=14)


def under():
    """2. The same, from low and close, looking up under the speaker."""
    scene = f"""
tv(); speaker({bm.GAP});
{arms(C_BLACK)}
{wall_screws()}
{bolts()}
{cables()}
"""
    center = (0, 88, 0)
    v = View(orbit(center, 760, 26, -33), center, (2000, 1250))
    img, out = render("under", scene, v, shadow=0.16, blur_px=22, drop_px=0)
    yh = bm.y_hole()
    heads = sorted(v.px((sx * HALF, yh, bm.under(yh, bm.GAP))) for sx in (-1, 1))
    callout(img, heads[1], f"M5 screw head, sunk\nin the arm's underside", (1400, 1060), INK, size=34)
    callout(img, (heads[0][0] - 95, heads[0][1] + 150), "Two arms, black like the speaker", (120, 1060), INK, size=34)
    img.save(out)
    return img, out, v


def how_it_works(name, mount, center=(25, 78, -2), dist=1040, size=(2000, 1125), room=True):
    """3 and 5. The speaker drawn as glass so the whole mount shows; the M5 screws hang below where they go."""
    scene = f"""
{"tv();" if room else ""}
{mount}
{wall_screws()}
{bolts(drop=40, bolt=C_BRASS, washer=C_BRASS)}
{cables(hdmi=C_HDMI, power=C_POWER)}
feet({bm.GAP}); ports({bm.GAP});
ghost({bm.GAP}, 0.34);
"""
    view = View(orbit(center, dist, 33, 17), center, size)
    img, out = render(name, scene, view)
    return img, out, view


def back():
    img, out, v = how_it_works("back", arms(C_PART))
    yh = bm.y_hole()
    callout(img, v.px((HALF + 4, bm.PLATE_T, bm.PLATE_TOP - 4)), "Wall plate, hidden\nbehind the speaker", (60, 330), PART_INK)
    callout(img, v.px((HALF, bm.FIX_T + 4, bm.SCREW_Z[0])), "Two #8 screws per arm,\non flat seats", (60, 520), INK)
    callout(img, v.px((-HALF, yh - 10, 0)), "Pad under the\nspeaker's socket", (1560, 830), PART_INK)
    callout(img, v.px((HALF, yh, -bm.STACK - 40 - 3)), f"M5 x {bm.BOLT_LEN:g} screw and washer,\nup through the pad", (200, 960), BRASS_INK)
    up = bm.GAP + bm.RECESS_DEPTH - bm.PLUG_LEN - bm.BEND_R          # where both cables run up the wall
    hx, hy = v.px((HDMI_AT - 5, up, BODY_TOP + 40))
    callout(img, (hx, hy), "HDMI", (hx - 250, hy - 6), HDMI_INK)
    qx, qy = v.px((POWER_AT + 5, up, BODY_TOP + 40))
    callout(img, (qx, qy), "Power", (qx + 120, qy + 14), POWER_INK)
    callout(img, v.px((bm.FOOT_X0 + 60, bm.GAP + bm.FOOT_Y, -1)), "Rubber foot, clear\nabove the arm", (60, 760), INK)
    callout(img, None, "TV", (70, 70), INK)
    img.save(out)
    return img, out, v


CARD = dict(center=(8, 66, 6), dist=640, size=(1600, 1040), room=False)   # the choice cards: closer, and labels a card can carry


def two_arms():
    """Choice 2, the recommended build: the same picture as the one piece, for a fair pair."""
    img, out, v = how_it_works("two-arms", arms(C_PART), **CARD)
    callout(img, v.px((HALF, bm.PLATE_T, bm.PLATE_TOP - 6)), "Two separate arms", (40, 110), PART_INK, size=54)
    callout(img, v.px((0, 0, BODY_TOP + 26)), "Wall left open\nbetween them", (1010, 130), INK, size=54)
    img.save(out)
    return img, out, v


def one_piece():
    img, out, v = how_it_works("one-piece", f'color({C_PART}) import("{ONE_PIECE}", convexity = 6);', **CARD)
    callout(img, v.px((HALF, bm.PLATE_T, bm.PLATE_TOP - 6)), "Wall plates print\nstanding up", (40, 130), PART_INK, size=54)
    callout(img, v.px((0, bm.y_hole(), cx.BAR_TOP)), "Crossbar joins\nthe two arms", (1010, 900), PART_INK, size=54)
    img.save(out)
    return img, out, v


def top():
    """4. Straight down into the gap behind the speaker, the TV taken away."""
    scene = f"""
color([0.80, 0.78, 0.73]) translate([-700, -80, -100]) cube([1400, 80, 300]);        // the wall, cut
color([0.45, 0.44, 0.42]) translate([-700, -1.2, -100]) cube([1400, 1.2, 300.5]);     // its face
speaker({bm.GAP});
{arms(C_PART)}
{wall_screws()}
{cables(hdmi=C_HDMI, power=C_POWER, top=BODY_TOP + 2)}
"""
    v = TopView(center=(0, 64), width_mm=520, size=(2000, 820))
    img, out = render("top", scene, v, projection="o", wall=(246, 245, 241))
    inboard = HALF - bm.ARM_W / 2
    up = bm.GAP + bm.RECESS_DEPTH - bm.PLUG_LEN - bm.BEND_R          # where both cables run up the wall
    on_speaker = bm.GAP + bm.RECESS_DEPTH + 26                       # a row of labels on the speaker's top
    # +X is on the LEFT of this picture
    dimension(img, v.px((170, 0)), v.px((170, bm.GAP)), f"{bm.GAP:g} mm ({inches(bm.GAP)})", side=1)
    dimension(img, v.px((inboard, -16)), v.px((-inboard, -16)), f"{2 * inboard:g} mm of wall left open", side=-1)
    callout(img, None, "Wall", v.px((235, -26)), INK, anchor="lm")
    callout(img, None, "Speaker, from above", v.px((235, on_speaker)), INK, anchor="lm")
    callout(img, v.px((-HALF - 8, 7)), "Wall plate", v.px((-108, 8)), PART_INK, anchor="lm")
    callout(img, v.px((-HALF - 8, 34)), "Arm, going under\nthe speaker", v.px((-108, 35)), PART_INK, anchor="lm")
    callout(img, v.px((HDMI_AT, bm.GAP - 6)), "HDMI plug", v.px((HDMI_AT, on_speaker)), HDMI_INK, anchor="mm")
    callout(img, v.px((POWER_AT, bm.GAP - 4)), "Power plug", v.px((POWER_AT, on_speaker)), POWER_INK, anchor="mm")
    for sx in (1, -1):
        callout(img, v.px((sx * (bm.HDMI_X - bm.CABLE_D / 2), up)), "Cables turn\nup here", v.px((0, 15)), INK, anchor="mm", size=26)
    img.save(out)
    return img, out, v


def side(name, gap, stl, plug_len, cable_d, bend_r):
    """Choice 1. Straight along the wall, the near side cut away just outboard of the HDMI plug so the plug, its cable
    and the far arm show. The same framing for every gap: how far the speaker stands off the wall is the point."""
    cut = HALF - bm.ARM_W / 2 - 0.25
    scene = f"""
module cut_open() {{ intersection() {{ children(); color(C_CUT) translate([-1500, -300, -600]) cube([1500 + {cut}, 900, 1600]); }} }}
color([0.80, 0.78, 0.73]) translate([-700, -80, -400]) cube([700, 80, 1200]);        // the wall, cut
color([0.45, 0.44, 0.42]) translate([-700, -1.2, -400]) cube([700, 1.2, 1200.5]);    // its face
tv();
cut_open() speaker({gap});
color({C_PART}) translate([{-HALF}, 0, 0]) import("{stl}", convexity = 6);
{cables(gap, hdmi=C_HDMI, power=None, plug_len=plug_len, cable_d=cable_d, bend_r=bend_r)}
"""
    center, half_h, size, big = (0.0, 83.0, 85.0), 155.0, (1600, 2120), 54
    v = View((half_h / TAN, center[1], center[2]), center, size, ortho=True)
    img, out = render(name, scene, v, projection="o", wall=(246, 245, 241))
    d = ImageDraw.Draw(img, "RGBA")
    front, up = gap + bm.BEAM_D, gap + bm.RECESS_DEPTH - plug_len - bend_r
    zd, zg = -46.0, BODY_TOP + 13.0
    for y, z in ((0, bm.UNDER_WALL - 4), (front, -4)):                # the stand-off: wall to the speaker's front
        d.line([v.px((0, y, z)), v.px((0, y, zd - 4))], fill=INK + (255,), width=3)
    dimension(img, v.px((0, 0, zd)), v.px((0, front, zd)), f"{front:g} mm ({inches(front)})", size=big, side=1)
    dimension(img, v.px((0, 0, zg)), v.px((0, gap, zg)), f"Gap {gap:g} mm ({inches(gap)})", size=big, to=v.px((0, gap + 7, zg + 15)))
    callout(img, None, "Wall", v.px((0, -17, 222)), INK, size=big, anchor="mm")
    callout(img, None, "TV", v.px((0, TV_OFF + TV_T / 2, 205)), INK, size=big, anchor="mm")
    callout(img, None, "Speaker", v.px((0, gap + 64, 46)), INK, size=big, anchor="mm")
    callout(img, v.px((0, up + cable_d / 2, BODY_TOP + 50)), "HDMI cable", v.px((0, up + 26, BODY_TOP + 53)), HDMI_INK, size=big)
    callout(img, v.px((0, bm.y_tip(gap) - 12, -9)), "Arm", v.px((0, front + 12, -24)), PART_INK, size=big)
    img.save(out)
    return img, out, v


def side_50():
    return side("side-50", bm.GAP, ARM_MODEL, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R)


def side_30():
    return side("side-30", cx.SLIM_GAP, SLIM_MODEL, cx.SLIM_PLUG_LEN, cx.SLIM_CABLE_D, cx.SLIM_BEND_R)


def print_bed():
    """6. Print orientation: both arms on their sides and the guide flat, on a 256 mm bed."""
    bed = 256.0
    ax, ay0, pitch = 25.0, 62.0, 96.0                 # arms one behind the other; the guide turned a quarter beside them
    gx = ax + bm.y_tip() + 12.0 + bm.GUIDE_H / 2
    scene = f"""
color([0.34, 0.35, 0.37]) translate([0, 0, -3]) cube([{bed}, {bed}, 3]);
color([0.25, 0.26, 0.28]) translate([-6, -6, -5]) cube([{bed + 12}, {bed + 12}, 2]);
color({C_PART}) for (i = [0, 1]) translate([{ax}, {ay0} + i * {pitch}, 0]) import("{ARM_PRINT}", convexity = 6);
color({C_PART}) translate([{gx}, {bed / 2}, 0]) rotate([0, 0, 90]) import("{GUIDE_STL}", convexity = 6);
"""
    center = (bed / 2, bed / 2, 6)
    a, e, dist = math.radians(-27), math.radians(40), 770
    eye = (center[0] + dist * math.sin(a) * math.cos(e), center[1] - dist * math.cos(a) * math.cos(e), center[2] + dist * math.sin(e))
    v = View(eye, center, (2000, 1250))
    img, out = render("print", scene, v, wall=(244, 243, 240))
    callout(img, v.px((ax + 60, ay0 - 16, bm.ARM_W)), "Arm, lying on its side.\nPrint two.", (90, 1010), PART_INK)
    callout(img, v.px((gx, bed / 2 + 60, bm.GUIDE_T)), "Drill guide, flat", (1560, 300), PART_INK)
    callout(img, v.px((bed, 20, 0)), f"Bed, {bed:g} x {bed:g} mm", (1560, 1090), INK)
    img.save(out)
    return img, out, v


def guide_on_wall():
    """7. The drill guide taped to the wall on the level line, the speaker's outline dashed around it."""
    zc = (BODY_TOP - bm.FOOT_STANDOFF) / 2            # the guide's centre: its long edges are the speaker's top and its feet
    pencil = "[0.30, 0.30, 0.32]"
    w, z0, z1 = bm.BEAM_W / 2, -bm.FOOT_STANDOFF, BODY_TOP
    dash, pitch = 14.0, 24.0
    nx, nz = int(2 * w // pitch), int((z1 - z0) // pitch)
    outline = [f"for (i = [0 : {nx}]) for (z = [{z0}, {z1}]) translate([{-w} + i * {2 * w - dash} / {nx}, 0, z - 0.7]) cube([{dash}, 0.3, 1.4]);",
               f"for (i = [0 : {nz}]) for (x = [{-w}, {w}]) translate([x - 0.7, 0, {z0} + i * {z1 - z0 - dash} / {nz}]) cube([1.4, 0.3, {dash}]);"]
    tape = "\n".join(f"translate([{sx * (bm.GUIDE_W / 2 + 5) - 12}, 1.6, {zc - 21}]) cube([24, 0.25, 42]);" for sx in (-1, 1))
    scene = f"""
tv();
color({pencil}) translate([-460, 0, {z1} - 0.6]) cube([920, 0.35, 1.2]);            // the level line: the top of the speaker
color({pencil}) translate([-0.6, 0, {z1} - 16]) cube([1.2, 0.35, 44]);              // the centre mark
color([0.55, 0.56, 0.58]) {{ {" ".join(outline)} }}
color({C_PART}) translate([0, 0.05, {zc}]) rotate([90, 0, 180]) import("{GUIDE_STL}", convexity = 6);
color([1.0, 0.86, 0.40]) {{ {tape} }}
"""
    center = (0, 0, 40)
    half_h = 170.0
    v = View((0, half_h / TAN, center[2]), center, (2000, 850), ortho=True)
    img, out = render("guide-on-wall", scene, v, projection="o")
    d = ImageDraw.Draw(img, "RGBA")
    half = (bm.SCREW_Z[1] - bm.SCREW_Z[0]) / 2
    holes = [v.px((sx * HALF, 0, zc + sz * half)) for sx in (1, -1) for sz in (1, -1)]
    for hx, hy in holes:
        d.ellipse([hx - 17, hy - 17, hx + 17, hy + 17], outline=(200, 40, 30, 255), width=4)
    callout(img, v.px((300, 0, z1)), "Level pencil line: the top of the speaker", (90, 250), INK)
    callout(img, v.px((0, 0, z1 + 22)), "Centre mark, in the notch", (1080, 250), INK)
    callout(img, holes[1], "Four holes: mark the wall screws here", (90, 690), (176, 36, 28))
    callout(img, v.px((-250, 0, z0)), "Dashed: where the speaker will sit", (1240, 690), INK)
    callout(img, v.px((0, 0, z0)), "Bottom edge: the speaker's feet", (700, 780), PART_INK)
    img.save(out)
    return img, out, v


# ---------------------------------------------------------------- the to-scale drawings (matplotlib)

D_INK, D_BLUE, D_ORANGE, D_BODY, D_DARK = "#1b2430", "#1f4fa8", "#b03a10", "#3b3c41", "#15161a"


def _plt():
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _dim(ax, a, b, text, at=None, ha="center", va="bottom", fs=20, color=D_INK):
    """A dimension line from a to b with arrow heads; its text at the middle, or at `at`."""
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<|-|>", color=color, lw=1.8, shrinkA=0, shrinkB=0, mutation_scale=15))
    x, y = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) if at is None else at
    ax.text(x, y, text, ha=ha, va=va, fontsize=fs, color=color, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88))


def _note(ax, xy, n, text, fs=19, ha="left"):
    """A numbered check: a round badge at xy and its text beside it."""
    ax.annotate(str(n), xy, ha="center", va="center", fontsize=fs, fontweight="bold", color="white",
                bbox=dict(boxstyle="circle,pad=0.28", fc=D_ORANGE, ec="none"), zorder=6)
    ax.annotate(text, xy, xytext=(24 if ha == "left" else -24, 0), textcoords="offset points", ha=ha, va="center", fontsize=fs,
                fontweight="bold", color=D_INK, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=5)


def arm_outline(stl):
    """The arm's true side outline (Y, Z) from the STL, cut where the section misses the bolt pocket and the screw seats."""
    import trimesh
    sec = trimesh.load(stl).section(plane_origin=[13.0, 0, 0], plane_normal=[1, 0, 0])
    return max((np.asarray(c)[:, 1:] for c in sec.discrete), key=lambda c: np.ptp(c[:, 0]))


def _gap_panel(ax, title, sub, gap, stl, plug_len, cable_d, bend_r, mark=None):
    from matplotlib.patches import Polygon, Rectangle
    y0, y1, z0, z1 = -26.0, 166.0, -52.0, 112.0
    ax.set_xlim(y0, y1), ax.set_ylim(z0, z1), ax.set_aspect("equal"), ax.axis("off")
    ax.set_title(title, fontsize=27, fontweight="bold", color=D_INK, pad=44, loc="left")
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=19, color="#4a5563", va="bottom")
    ax.add_patch(Rectangle((y0, z0), -y0, z1 - z0, fc="#d8d3c8", ec="#a9a395", hatch="///", lw=0))      # the wall, cut
    ax.plot([0, 0], [z0, z1], color="#5d584e", lw=3)
    ax.text(y0 / 2, z1 - 8, "wall", ha="center", va="center", fontsize=17, color="#4a4539", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", fc="#d8d3c8", ec="none"))
    ax.add_patch(Polygon(arm_outline(stl), closed=True, fc="#8fb1e2", ec=D_BLUE, lw=2.4))
    ax.text(62, bm.under(62, gap) / 2 - bm.PAD_H / 2, "arm", ha="center", va="center", fontsize=17, color="#12356f", fontweight="bold")
    rear, front, port = gap, gap + bm.BEAM_D, gap + bm.RECESS_DEPTH
    body = [(rear, RECESS_TOP), (rear, BODY_TOP), (front, BODY_TOP), (front, 0), (port, 0), (port, RECESS_TOP)]
    ax.add_patch(Polygon(body, closed=True, fc=D_BODY, ec=D_DARK, lw=2.4))
    ax.plot([rear, rear, port], [RECESS_TOP, 0, 0], color=D_BODY, lw=1.6, ls=(0, (5, 4)))                # the body beyond the recess
    for fy in (rear + bm.FOOT_Y, front - bm.FOOT_Y):
        ax.add_patch(Rectangle((fy - bm.FOOT_W / 2, -bm.FOOT_STANDOFF), bm.FOOT_W, bm.FOOT_STANDOFF, fc=D_DARK, ec="none"))
    ax.text(rear + 64, 46, "speaker", ha="center", va="center", fontsize=19, color="white", fontweight="bold")
    # the plug, and its cable on a true arc: centreline radius bend_r, turning up at the wall
    end, cz = port - plug_len, PORT_UP + bend_r
    th = np.radians(np.linspace(-90, -180, 80))
    edge = lambda r: np.c_[end + r * np.cos(th), cz + r * np.sin(th)]
    up = end - bend_r
    band = np.vstack([edge(bend_r + cable_d / 2), [(up - cable_d / 2, z1 + 5), (up + cable_d / 2, z1 + 5)], edge(bend_r - cable_d / 2)[::-1]])
    ax.add_patch(Polygon(band, closed=True, fc="#ee7a45", ec=D_ORANGE, lw=2))
    ax.add_patch(Rectangle((end, PORT_UP - PLUG_T / 2), plug_len, PLUG_T, fc="#e2632a", ec=D_ORANGE, lw=2))
    ax.text(end + plug_len / 2, PORT_UP - 0.4, f"plug, {plug_len:g} mm", ha="center", va="center", fontsize=14 if plug_len >= 40 else 11.5,
            color="white", fontweight="bold")
    centre = edge(bend_r)
    ax.plot(centre[:, 0], centre[:, 1], color="white", lw=1.2, ls=(0, (4, 3)))
    k = np.radians(-135)
    ax.plot([end, end + bend_r * np.cos(k)], [cz, cz + bend_r * np.sin(k)], color=D_ORANGE, lw=1.4)
    ax.plot([end], [cz], "o", color=D_ORANGE, ms=5)
    right = end + 14 < rear                                           # room for the label between the bend's centre and the speaker
    ax.text(end + (2 if right else -2), cz + 1, f"R {bend_r:g}", ha="left" if right else "right", va="bottom", fontsize=16, color=D_ORANGE, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.1", fc="#f6f5f1", ec="none", alpha=0.8))
    # dimensions
    zg, zp, zd = BODY_TOP + 12, 5.0, -41.0
    ax.plot([rear, rear], [BODY_TOP + 2, zg + 4], color=D_INK, lw=1.4)
    _dim(ax, (0, zg), (rear, zg), f"gap {gap:g} mm ({inches(gap)})", at=(rear + 4, zg), ha="left", va="center")
    _dim(ax, (end, zp), (rear, zp), f"sticks out {rear - end:g}", at=(end + 1, zp - 1.6), ha="left", va="top", fs=16, color=D_ORANGE)
    ax.plot([front, front], [-4, zd - 3], color=D_INK, lw=1.4)
    _dim(ax, (0, zd), (front, zd), f"{front:g} mm ({inches(front)}) to the speaker's front", at=(front / 2, zd + 1.5))
    room = up - cable_d / 2
    if mark:
        ax.plot([mark, mark], [z0 + 22, z1 - 9], color="#8a1f1f", lw=1.8, ls=(0, (2, 3)))
        ax.text(mark + 2.5, z1 - 3, f"Sonos's own mount puts the rear face here, at {mark:g} mm", ha="left", va="top", fontsize=16,
                color="#8a1f1f", fontweight="bold")
    ax.annotate(f"{room:g} mm to spare", (room / 2, 92), xytext=(up + cable_d / 2 + 7, 93.5), ha="left", va="center", fontsize=17,
                fontweight="bold", color=D_ORANGE, arrowprops=dict(arrowstyle="-", color=D_ORANGE, lw=1.6),
                bbox=dict(boxstyle="round,pad=0.12", fc="#f6f5f1", ec="none"))


def section_gap():
    """Side sections through the HDMI port at one scale: the 50 mm gap and the slim 30 mm one. Also the page's fallback
    for the live drawing."""
    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(20, 9.6), dpi=100)
    fig.subplots_adjust(left=0.012, right=0.988, top=0.865, bottom=0.01, wspace=0.03)
    _gap_panel(axes[0], f"{bm.GAP:g} mm ({inches(bm.GAP)}) gap", f"{bm.PLUG_LEN:g} mm plug, {bm.CABLE_D:g} mm cable on a {bm.BEND_R:g} mm bend radius",
               bm.GAP, ARM_MODEL, bm.PLUG_LEN, bm.CABLE_D, bm.BEND_R, mark=SONOS_MOUNT_GAP)
    _gap_panel(axes[1], f"Slim: {cx.SLIM_GAP:g} mm ({inches(cx.SLIM_GAP)}) gap",
               f"{cx.SLIM_PLUG_LEN:g} mm short plug, {cx.SLIM_CABLE_D:g} mm cable on a {cx.SLIM_BEND_R:g} mm bend radius",
               cx.SLIM_GAP, SLIM_MODEL, cx.SLIM_PLUG_LEN, cx.SLIM_CABLE_D, cx.SLIM_BEND_R)
    out = IMAGES / "section-gap.png"
    fig.savefig(out, facecolor="#f6f5f1")
    plt.close(fig)
    print("drew", out)
    return out


def measure():
    """The four checks on the speaker: a plan of its underside, and two details drawn larger."""
    plt = _plt()
    from matplotlib.patches import Circle, Polygon, Rectangle
    fig = plt.figure(figsize=(20, 10.4), dpi=100)
    gs = fig.add_gridspec(2, 2, height_ratios=[0.78, 1.0], width_ratios=[1.3, 1.0], left=0.012, right=0.988, top=0.94, bottom=0.015, hspace=0.1, wspace=0.05)
    ax = fig.add_subplot(gs[0, :])
    w, dp = bm.BEAM_W / 2, bm.BEAM_D
    ax.set_xlim(-w - 20, w + 20), ax.set_ylim(dp + 30, -40), ax.set_aspect("equal"), ax.axis("off")
    ax.set_title("The speaker upside down, seen from above", fontsize=26, fontweight="bold", color=D_INK, loc="left", pad=10)
    th = np.radians(np.linspace(-90, 90, 60))
    ends = np.c_[(w - dp / 2) + dp / 2 * np.cos(th), dp / 2 + dp / 2 * np.sin(th)]
    ax.add_patch(Polygon(np.vstack([ends, ends[::-1] * (-1, 1)]), closed=True, fc=D_BODY, ec=D_DARK, lw=2.4))
    ax.add_patch(Rectangle((-bm.RECESS_HALF_W, 0), 2 * bm.RECESS_HALF_W, bm.RECESS_DEPTH, fc="#74767e", ec=D_DARK, lw=1.6))
    ax.text(0, bm.RECESS_DEPTH / 2, "connector recess", ha="center", va="center", fontsize=16, color="white", fontweight="bold")
    for sx in (-1, 1):
        for fy in (bm.FOOT_Y, dp - bm.FOOT_Y):
            ax.add_patch(Rectangle((sx * bm.FOOT_X0 if sx > 0 else -FOOT_X1, fy - bm.FOOT_W / 2), FOOT_X1 - bm.FOOT_X0, bm.FOOT_W, fc="#0e0f11", ec="#6f727a", lw=1))
        ax.add_patch(Circle((sx * HALF, bm.HOLE_FROM_REAR), SOCKET_RIM / 2, fc="#d5d8de", ec="white", lw=1.5))
        ax.add_patch(Circle((sx * HALF, bm.HOLE_FROM_REAR), 2.5, fc="#0e0f11", ec="none"))
    ax.text(0, -22, "REAR: the side with the connectors", ha="center", va="center", fontsize=18, color="#4a5563", fontweight="bold")
    ax.text(0, dp + 14, "FRONT: the grille", ha="center", va="center", fontsize=18, color="#4a5563", fontweight="bold")
    ax.annotate("rubber feet", (-190, dp - bm.FOOT_Y), xytext=(-190, dp - 36), ha="center", va="center", fontsize=16, color="white", fontweight="bold",
                arrowprops=dict(arrowstyle="-", color="white", lw=1.4))
    ax.annotate("threaded socket", (-HALF - 4, bm.HOLE_FROM_REAR), xytext=(-HALF - 30, bm.HOLE_FROM_REAR), ha="right", va="center", fontsize=16,
                color="white", fontweight="bold", arrowprops=dict(arrowstyle="-", color="white", lw=1.4))
    y1 = bm.HOLE_FROM_REAR + 17                                       # check 1, drawn in front of the sockets
    for sx in (-1, 1):
        ax.plot([sx * HALF, sx * HALF], [bm.HOLE_FROM_REAR + 6, y1 + 3], color="white", lw=1.4)
    ax.annotate("", (-HALF, y1), (HALF, y1), arrowprops=dict(arrowstyle="<|-|>", color="white", lw=2, shrinkA=0, shrinkB=0, mutation_scale=16))
    _note(ax, (-52, y1 + 12), 1, f"socket to socket: design {bm.HOLE_SPACING:g} mm ({inches(bm.HOLE_SPACING)})")
    x2 = HALF + 30                                                    # check 2, beside the right-hand socket
    ax.plot([HALF + 6, x2 + 4], [bm.HOLE_FROM_REAR] * 2, color="white", lw=1.4)
    ax.annotate("", (x2, 0), (x2, bm.HOLE_FROM_REAR), arrowprops=dict(arrowstyle="<|-|>", color="white", lw=2, shrinkA=0, shrinkB=0, mutation_scale=16))
    _note(ax, (x2 + 16, 30), 2, f"socket to the rear face:\ndesign {bm.HOLE_FROM_REAR:g} mm ({inches(bm.HOLE_FROM_REAR)})")

    a3 = fig.add_subplot(gs[1, 0])                                    # check 3: a side section through a socket
    a3.set_xlim(-8, dp + 8), a3.set_ylim(-34, 22), a3.set_aspect("equal"), a3.axis("off")
    a3.set_title("Side view, cut through a socket, drawn larger", fontsize=20, fontweight="bold", color="#4a5563", loc="left", pad=6)
    wave = np.c_[np.linspace(dp, 0, 80), -17 + 1.1 * np.sin(np.linspace(0, 14 * np.pi, 80))]
    a3.add_patch(Polygon(np.vstack([[(0, 0), (dp, 0)], wave]), closed=True, fc=D_BODY, ec=D_DARK, lw=2))
    for fy in (bm.FOOT_Y, dp - bm.FOOT_Y):
        a3.add_patch(Rectangle((fy - bm.FOOT_W / 2, 0), bm.FOOT_W, bm.FOOT_STANDOFF, fc="#0e0f11", ec="#6f727a", lw=1))
    a3.add_patch(Rectangle((bm.HOLE_FROM_REAR - 2.5, -bm.THREAD_MAX), 5, bm.THREAD_MAX, fc="#f6f5f1", ec="#d5d8de", lw=1.5))
    a3.add_patch(Rectangle((3, bm.FOOT_STANDOFF), dp - 6, 3.4, fc="#e3c260", ec="#7a5d0c", lw=1.6))
    a3.text(dp / 2, bm.FOOT_STANDOFF + 1.7, "a straightedge laid across the two feet", ha="center", va="center", fontsize=15, color="#4d3a05", fontweight="bold")
    xs = bm.HOLE_FROM_REAR + 32                                        # clear of the straightedge's label
    a3.annotate("", (xs, 0), (xs, bm.FOOT_STANDOFF), arrowprops=dict(arrowstyle="<|-|>", color=D_ORANGE, lw=2.2, shrinkA=0, shrinkB=0, mutation_scale=11))
    a3.annotate(f"the step: design {bm.FOOT_STANDOFF:g} mm ({inches(bm.FOOT_STANDOFF)})", (xs + 0.6, bm.FOOT_STANDOFF / 2), xytext=(dp, 13), ha="right",
                va="center", fontsize=18, color=D_ORANGE, fontweight="bold", arrowprops=dict(arrowstyle="-", color=D_ORANGE, lw=1.8))
    a3.annotate("socket", (bm.HOLE_FROM_REAR - 2.5, -7), xytext=(bm.HOLE_FROM_REAR - 12, -7), ha="right", va="center", fontsize=16, color="white",
                fontweight="bold", arrowprops=dict(arrowstyle="-", color="white", lw=1.4))
    a3.annotate("foot", (bm.FOOT_Y, 0.4), xytext=(bm.FOOT_Y, -7), ha="center", va="center", fontsize=16, color="white", fontweight="bold",
                arrowprops=dict(arrowstyle="-", color="white", lw=1.4))
    _note(a3, (-3, -27), 3, "step from the feet down to the socket rim")

    a4 = fig.add_subplot(gs[1, 1])                                    # check 4: the HDMI plug
    a4.set_xlim(-HDMI_TIP - 6, bm.PLUG_LEN + 24), a4.set_ylim(-34, 22), a4.set_aspect("equal"), a4.axis("off")
    a4.set_title("Your HDMI cable's plug, drawn larger", fontsize=20, fontweight="bold", color="#4a5563", loc="left", pad=6)
    body, hw = bm.PLUG_LEN * 0.62, bm.PLUG_W / 2
    a4.add_patch(Rectangle((bm.PLUG_LEN - 1, -bm.CABLE_D / 2), 26, bm.CABLE_D, fc="#2a2b2f", ec=D_DARK, lw=1.6))
    a4.add_patch(Polygon([(body, -hw * 0.8), (bm.PLUG_LEN, -bm.CABLE_D / 2 - 1.2), (bm.PLUG_LEN, bm.CABLE_D / 2 + 1.2), (body, hw * 0.8)], closed=True, fc="#55575e", ec=D_DARK, lw=1.6))
    a4.add_patch(Rectangle((0, -hw), body, 2 * hw, fc=D_BODY, ec=D_DARK, lw=1.6))
    a4.add_patch(Rectangle((-HDMI_TIP, -7), HDMI_TIP, 14, fc="#c9ccd3", ec="#6f727a", lw=1.6))
    a4.text(-HDMI_TIP / 2, 12.5, "metal end,\ninto the port", ha="center", va="bottom", fontsize=15, color="#4a5563", fontweight="bold")
    a4.text(body + (bm.PLUG_LEN - body) / 2, 12.5, "stiff boot", ha="center", va="bottom", fontsize=15, color="#4a5563", fontweight="bold")
    a4.text(bm.PLUG_LEN + 13, 5.5, "cable", ha="center", va="bottom", fontsize=15, color="#4a5563", fontweight="bold")
    for x in (0, bm.PLUG_LEN):
        a4.plot([x, x], [-hw - 1, -19], color=D_INK, lw=1.4)
    _dim(a4, (0, -16), (bm.PLUG_LEN, -16), f"design allows {bm.PLUG_LEN:g} mm ({inches(bm.PLUG_LEN)})", at=(bm.PLUG_LEN / 2, -15.2), fs=18)
    _note(a4, (-HDMI_TIP - 2, -27), 4, "plug length, to the end of the stiff boot")
    out = IMAGES / "measure.png"
    fig.savefig(out, facecolor="#f6f5f1")
    plt.close(fig)
    print("drew", out)
    return out


SCENES = {"hero": hero, "under": under, "back": back, "top": top, "side-50": side_50, "side-30": side_30, "two-arms": two_arms,
          "one-piece": one_piece, "print": print_bed, "guide-on-wall": guide_on_wall, "section-gap": section_gap, "measure": measure}

if __name__ == "__main__":
    for key in (sys.argv[1:] or SCENES):
        SCENES[key]()
