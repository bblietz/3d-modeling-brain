#!/usr/bin/env python
"""Plywood cutting layout for the freestanding bench (Brian 2026-12-04: "for plywood parts, provide a layout on a
sheet of plywood. I prefer to rough cut with a tracksaw if needed and then use the tablesaw for final cut").

The 1/2 in Baltic birch sheet (4 x 8) carries the four drawer boxes and the two front panels. It is laid out for
that workflow: two tracksaw crosscuts break the sheet into two panels a person can handle, each panel is then ripped
on the tablesaw at one fence setting per part width, and the strips are crosscut to length against a stop.
The 3/4 sheet is not drawn: its ends, back and bottom are already cut (2026-12-03), only the partition is left.

Part sizes come from the model's PARTS registry; the script checks every 1/2 in part is placed once, inside the
sheet, with a saw kerf between neighbors. Writes images/layout/half-inch-sheet.png. Inches only.
"""
import os
import sys

for _k in ("SHOW", "EXPORT", "TMP_STL"):
    os.environ.pop(_k, None)
PROJ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJ)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle as MRect  # noqa: E402
from freestanding_bench import PARTS, IN, inch, BB12, PAINT_PANEL  # noqa: E402

KERF = 0.125
SHEET_L, SHEET_W = 96.0, 48.0
PANEL_A = 57.0                 # tracksaw cut 1, from the left end: the panel that becomes the strips
PANEL_B = 28.0                 # tracksaw cut 2, from the right end: the panel that becomes the two drawer bottoms
BG, INK, DIM, OFF = "#f6f1e8", "#3b2f22", "#7a4a1a", "#6b6259"
BOX = dict(fc="#f6f1e8", ec="none", pad=3)
COL = {"drawer_front": "#9b86c4", "drawer_back": "#78b0ad", "drawer_side": "#cdb88f", "drawer_bottom": "#e3cf7a",
       "front_panel": "#d9776f"}
LABEL = {"drawer_front": "box front", "drawer_back": "box back", "drawer_side": "box side", "drawer_bottom": "box bottom",
         "front_panel": "front panel"}


def size(name):
    p = next(p for p in PARTS if p["name"] == name)
    bb = sorted(p["solid"].bounding_box().size)
    return bb[1] / IN, bb[2] / IN, p["qty"]          # width, length, qty (thickness dropped)


W_END, L_END, _ = size("drawer_front")
W_SIDE, L_SIDE, _ = size("drawer_side")
W_PAN, L_PAN, _ = size("front_panel")
W_BOT, L_BOT, _ = size("drawer_bottom")
assert abs(W_END - W_SIDE) < 1e-6 and size("drawer_back")[:2] == size("drawer_front")[:2]

# placements: (part, x, y, length along the sheet, width across it); x from the left end, y from the near long edge
PL = []
y = 0.0
for row in (["drawer_front"] * 2, ["drawer_back"] * 2, ["drawer_side"] * 3, ["drawer_side"], ["front_panel"] * 2):
    x = 0.0
    w = W_PAN if row[0] == "front_panel" else W_END
    for n in row:
        ln = {"drawer_side": L_SIDE, "front_panel": L_PAN}.get(n, L_END)
        PL.append((n, x, y, ln, w))
        x += ln + KERF
    assert x - KERF <= PANEL_A - 1.0, "no room to square the strip's end"
    y += w + KERF
STRIPS_W = y - KERF
bx = SHEET_L - L_BOT                      # the bottoms sit against the factory right end
for i in range(2):
    PL.append(("drawer_bottom", bx, i * (W_BOT + KERF), L_BOT, W_BOT))
RIPS = [W_END] * 4 + [W_PAN]

# checks: every 1/2 in part placed exactly qty times, inside the sheet and its panel, nothing overlapping
want = {p["name"]: p["qty"] for p in PARTS if p["material"] in (BB12, PAINT_PANEL)}
got = {}
for n, *_ in PL:
    got[n] = got.get(n, 0) + 1
assert got == want, (got, want)
for i, (n, x, y, l, w) in enumerate(PL):
    assert x >= 0 and y >= 0 and x + l <= SHEET_L + 1e-6 and y + w <= SHEET_W + 1e-6, n
    assert x + l <= PANEL_A or x >= SHEET_L - PANEL_B, f"{n} crosses a tracksaw cut"
    for m, x2, y2, l2, w2 in PL[i + 1:]:
        apart = x + l + KERF <= x2 + 1e-6 or x2 + l2 + KERF <= x + 1e-6 or y + w + KERF <= y2 + 1e-6 or y2 + w2 + KERF <= y + 1e-6
        assert apart, f"{n} and {m} overlap or share a kerf"
assert PANEL_B >= L_BOT + 0.5 and PANEL_A + KERF < SHEET_L - PANEL_B


def f(v):
    return inch(v * IN)


fig, ax = plt.subplots(figsize=(17, 9.6))
ax.add_patch(MRect((0, 0), SHEET_L, SHEET_W, fc="#efe6d2", ec=INK, lw=2))
ax.add_patch(MRect((PANEL_A + KERF, 0), SHEET_L - PANEL_B - PANEL_A - 2 * KERF, SHEET_W, fc="#e6dfcf", ec="#cfc5ae", hatch="//", lw=0))
ax.add_patch(MRect((0, STRIPS_W + KERF), PANEL_A, SHEET_W - STRIPS_W - KERF, fc="#e6dfcf", ec="#cfc5ae", hatch="//", lw=0))
ax.add_patch(MRect((SHEET_L - PANEL_B, 2 * W_BOT + 2 * KERF), PANEL_B, SHEET_W - 2 * W_BOT - 2 * KERF, fc="#e6dfcf", ec="#cfc5ae", hatch="//", lw=0))
for n, x, y, l, w in PL:
    ax.add_patch(MRect((x, y), l, w, fc=COL[n], ec=INK, lw=1.2))
    ax.text(x + l / 2, y + w / 2, f"{LABEL[n]}\n{f(w)} x {f(l)}", ha="center", va="center", fontsize=10.5, color=INK)
ax.text((L_SIDE + PANEL_A) / 2, 3 * (W_END + KERF) + W_END / 2, f"spare strip, {f(W_END)} x about 38", ha="center", va="center", fontsize=10, color=OFF)
ax.text(PANEL_A / 2, (STRIPS_W + SHEET_W) / 2, f"offcut, about {f(SHEET_W - STRIPS_W - KERF)} x {f(PANEL_A)}", ha="center", va="center", fontsize=10.5, color=OFF, bbox=BOX)
ax.text((PANEL_A + SHEET_L - PANEL_B) / 2, SHEET_W / 2, "offcut, about 10-3/4 x 48", ha="center", va="center", fontsize=10.5, color=OFF, rotation=90, bbox=BOX)
ax.text(SHEET_L - PANEL_B / 2, (2 * W_BOT + SHEET_W) / 2 + 1, "offcut", ha="center", va="center", fontsize=10.5, color=OFF, bbox=BOX)
# tracksaw cuts
for i, xc in enumerate((PANEL_A, SHEET_L - PANEL_B - KERF)):
    ax.plot([xc + KERF / 2] * 2, [-2.5, SHEET_W + 2.5], color="#b03a2e", lw=2.4, ls=(0, (6, 3)))
    ax.text(xc + KERF / 2 + (-1 if i == 0 else 1), SHEET_W + 3.4, f"TRACKSAW cut {i + 1}", ha="right" if i == 0 else "left", va="bottom", fontsize=11.5, color="#b03a2e", fontweight="bold")
# dimensions along the bottom
for x0, x1, t in ((0, PANEL_A, f"panel A: {f(PANEL_A)} (rough)"), (SHEET_L - PANEL_B, SHEET_L, f"panel B: {f(PANEL_B)} (rough)")):
    ax.annotate("", xy=(x0, -4.5), xytext=(x1, -4.5), arrowprops=dict(arrowstyle="<->", color=DIM, lw=1))
    ax.text((x0 + x1) / 2, -5.3, t, ha="center", va="top", fontsize=11, color=DIM)
ax.annotate("", xy=(0, -9.3), xytext=(SHEET_L, -9.3), arrowprops=dict(arrowstyle="<->", color=DIM, lw=1))
ax.text(SHEET_L / 2, -10.1, "96 (face grain runs this way)", ha="center", va="top", fontsize=11, color=DIM)
ax.annotate("", xy=(-3.2, 0), xytext=(-3.2, SHEET_W), arrowprops=dict(arrowstyle="<->", color=DIM, lw=1))
ax.text(-4.0, SHEET_W / 2, "48", ha="right", va="center", fontsize=11, color=DIM, rotation=90)
ax.text(-1.0, -1.6, "factory edge: against the fence for the rips", ha="left", va="top", fontsize=9.5, color=INK, style="italic")
ax.text(SHEET_L + 1.2, SHEET_W / 2, "factory end: against the fence for panel B's first cut", ha="left", va="center", fontsize=9.5, color=INK, style="italic", rotation=90)
ax.set_title("1/2 in Baltic birch, 4 x 8: drawer boxes and front panels. Red dashed = tracksaw rough cuts; every colored edge is a tablesaw cut",
             loc="left", fontsize=13, color=INK, pad=30)
ax.set_xlim(-7, SHEET_L + 4.5)
ax.set_ylim(-13, SHEET_W + 7)
ax.set_aspect("equal")
ax.axis("off")
fig.patch.set_facecolor(BG)
os.makedirs(f"{PROJ}/images/layout", exist_ok=True)
OUT = f"{PROJ}/images/layout/half-inch-sheet.png"
fig.savefig(OUT, dpi=140, bbox_inches="tight", facecolor=BG)

# the steps, shared with the shop page
STEPS = [
    ("Tracksaw", f"Cut 1: crosscut the sheet {f(PANEL_A)} from the left end (panel A). Cut 2: crosscut {f(PANEL_B)} in from the right "
                 "end (panel B). Both are rough cuts: nothing is final off the tracksaw. The strip between them is an offcut."),
    ("Tablesaw, panel A: rip", f"Factory long edge against the fence. Fence at {f(W_END)}: rip four strips (box fronts, backs and sides "
                               f"all share this width). Fence at {f(W_PAN)}: rip one strip for the two front panels."),
    ("Tablesaw, panel A: crosscut", f"Square one end of each strip, then cut to a stop: two strips into box fronts and backs at {f(L_END)} "
                                    f"(2 per strip), sides at {f(L_SIDE)} (3 from one strip, 1 from the next), front panels at {f(L_PAN)} "
                                    "(2 from the narrow strip). Cut all parts of one length at one stop setting."),
    ("Tablesaw, panel B", f"Factory end against the fence, fence at {f(L_BOT)}: one pass trims the tracksawn edge and sets the bottoms' "
                          f"long size. Then turn it, factory long edge against the fence, fence at {f(W_BOT)}: rip the two box bottoms."),
]
if __name__ == "__main__":
    print("wrote", OUT, "strips take", f(STRIPS_W), "of 48")
    for t, s in STEPS:
        print(" -", t + ":", s)
