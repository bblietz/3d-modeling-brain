#!/usr/bin/env python
"""Plan view (from above) of the front-left corner at runner height: where the Blum runner's two front screws
land on the front post, for the 2-1/2 in post as built, the 2-1/4 in post Brian asked for (2026-11-29), and the
2-1/4 in post with a spacer strip. Numbers come from the model's constants.
Writes images/options/runner-screw.png."""
import os
import sys

for _k in ("SHOW", "EXPORT", "TMP_STL"):
    os.environ.pop(_k, None)
PROJ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJ)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon as MPoly  # noqa: E402
from freestanding_bench import IN, CHAMFER, SETBACK, T18, RUNNER_SETBACK, UM_SCREW_Y, FRONT_SETBACK, FACE_T, inch  # noqa: E402

BG, INK = "#f6f1e9", "#2b2520"
MAPLE, PLY, STRIP, RUN = "#e2c48f", "#e9d9b0", "#e6dcc0", "#8c8f94"
RED, GREEN = "#c0392b", "#2e8b57"
S = [RUNNER_SETBACK + y for y in UM_SCREW_Y]          # screw depth behind the post's front face (mm)


def post_poly(p):
    c = CHAMFER / IN
    return [(c, 0), (p - c, 0), (p, c), (p, p - c), (p - c, p), (c, p), (0, p - c), (0, c)]


def panel(ax, post, strip):
    """x: inches from the bench's outer face (left), y: inches behind the post's front face (down the page = toward
    the room). Drawn in inches."""
    mm = 1 / IN
    p = post * mm
    ax.add_patch(MPoly(post_poly(p), closed=True, fc=MAPLE, ec=INK, lw=1.4))
    ax.text(p / 2, p / 2, "front\npost", ha="center", va="center", fontsize=10, color=INK)
    ex0, ex1 = SETBACK * mm, (SETBACK + T18) * mm            # end panel, butting the post's back face
    ax.add_patch(MPoly([(ex0, p), (ex1, p), (ex1, 6.2), (ex0, 6.2)], closed=True, fc=PLY, ec=INK, lw=1.2))
    ax.text((ex0 + ex1) / 2, 5.4, "end\npanel", ha="center", va="center", fontsize=9, rotation=90, color=INK)
    if strip:
        ax.add_patch(MPoly([(ex1, p), (p, p), (p, 6.2), (ex1, 6.2)], closed=True, fc=STRIP, ec=INK, lw=1.2))
        ax.text((ex1 + p) / 2, 4.6, f"spacer strip\n{inch(post - SETBACK - T18)} thick", ha="center", va="center",
                fontsize=8.5, rotation=90, color=INK)
    # the runner: a thin flange along the post's inner face, starting RUNNER_SETBACK behind the post face
    r0 = RUNNER_SETBACK * mm
    ax.add_patch(MPoly([(p, r0), (p + 0.18, r0), (p + 0.18, 6.2), (p, 6.2)], closed=True, fc=RUN, ec=INK, lw=1.0))
    ax.annotate("Blum runner", xy=(p + 0.18, 5.8), xytext=(p + 0.55, 5.8), fontsize=9.5, color=INK, va="center",
                arrowprops=dict(arrowstyle="-", color="#6b6259", lw=0.8))
    for i, sy in enumerate(S):
        y = sy * mm
        flat = y <= p - CHAMFER * mm
        on_post = y <= p
        wood = flat or strip
        col = GREEN if wood else RED
        ax.plot([p + 0.18, p - 0.62], [y, y], color=col, lw=3, solid_capstyle="butt")
        ax.plot([p + 0.18, p + 0.30], [y, y], color=col, lw=6, solid_capstyle="butt")
        if wood:
            why = "in solid wood" if not (strip and not flat) else "in the spacer strip"
        elif on_post:
            why = "on the chamfer, barely in wood"
        else:
            why = "past the post: in air"
        ax.annotate(f"screw {i + 1}, {inch(sy)} back: {why}", xy=(p + 0.3, y), xytext=(p + 0.55, y + (0.0 if i == 0 else 0.0)),
                    fontsize=9.5, color=col, va="center", fontweight="bold" if not wood else "normal",
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8))
    # where the post's flat face stops
    yf = p - CHAMFER * mm
    ax.plot([p + 0.05, p + 0.45], [yf, yf], color="#6b6259", lw=0.8, ls=":")
    # dimension: the post depth
    ax.annotate("", xy=(-0.35, 0), xytext=(-0.35, p), arrowprops=dict(arrowstyle="<->", color="#7a4a1c", lw=0.9))
    ax.text(-0.45, p / 2, inch(post), rotation=90, ha="right", va="center", color="#7a4a1c", fontsize=9.5)
    # the room
    ax.plot([-0.2, p + 3.3], [-0.05, -0.05], color="#999", lw=0.6, ls="--")
    ax.text(p + 1.6, -0.35, "front of the post (the room is up)", fontsize=8.5, color="#6b6259", ha="center")
    ax.set_xlim(-0.9, p + 5.0)
    ax.set_ylim(6.3, -0.75)
    ax.set_xlim(-0.9, p + 4.6)
    ax.set_aspect("equal")
    ax.axis("off")


fig, axs = plt.subplots(1, 3, figsize=(17, 7.2))
panel(axs[0], 2.5 * IN, False)
axs[0].set_title("A  Now: 2-1/2 in post\nscrew 2 lands on the chamfer", loc="left", fontsize=12, color=INK)
panel(axs[1], 2.25 * IN, False)
axs[1].set_title("B  2-1/4 in post as is\nscrew 2 misses the post", loc="left", fontsize=12, color=RED)
panel(axs[2], 2.25 * IN, True)
axs[2].set_title("C  2-1/4 in post + spacer strip\nboth screws (and the rest of the runner) in wood", loc="left",
                 fontsize=12, color=GREEN)
fig.suptitle("Looking straight down on the front-left corner at runner height (the drawer opening is to the right of each post)",
             fontsize=12.5, color=INK, x=0.01, ha="left")
fig.patch.set_facecolor(BG)
fig.tight_layout()
os.makedirs(f"{PROJ}/images/options", exist_ok=True)
out = f"{PROJ}/images/options/runner-screw.png"
fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=BG)
print("wrote", out, [inch(s) for s in S], inch(RUNNER_SETBACK))
