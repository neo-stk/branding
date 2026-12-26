"""Builds the NeoStack ID logo files in svg/: the mark "Open padlock" and the wordmark as outlines.

    python -I neostack-id/make_logo.py [FunnelDisplay.ttf] [out dir]

Writes logo-on-*.svg, mark-on-*.svg, logo-mono-on-*.svg, mark-mono-on-*.svg, app-icon.svg and
favicon.svg. Needs fontTools and shapely. Run tools/make_png.mjs and tools/make_icons.py afterwards
for the PNG, ICO and ICNS files.

The mark, on NeoDesk's 64 grid inside x, y 10..54:
- the blue body is 38 wide and 23 high and stands on the box's lower side. Its top is where NeoPBX's
  square starts, and it has that square's corner radius (31.25 % of its height);
- the lime shackle is a bar 7 wide, bent over a half circle, 25 wide in all. It touches the box's top
  side. It is lifted: its left leg ends 6 units inside the body, its right leg ends 5 units above it;
- where the left leg lies in the body, the colour is teal;
- a keyhole is cut out of the body, on the body's middle.
The shapes are worked out with shapely and written as lines and circular arcs.
"""
import math
import os
import sys

from shapely.geometry import LineString, Point, Polygon, box

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from arcs import path_d
from logo import COLORS, TILE, Font, write

font_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "fonts", "FunnelDisplay.ttf")
out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "svg")

# ---------------------------------------------------------------- wordmark

font = Font(font_path)
TEXT = "neostack id"

# ---------------------------------------------------------------- the mark's shapes

Q = 128           # segments per quarter circle while working; the files get true arcs

BODY_W, BODY_H = 38.0, 23.0      # 23 is the side of NeoPBX's square, so both start at y = 31
BODY_TOP = 54 - BODY_H
SHACKLE_W, BAR = 25.0, 7.0
LEG_IN = 6.0                     # how far the left leg reaches into the body
LEG_UP = 5.0                     # how far the right leg ends above the body


def rrect(x, y, w, h, r):
    return box(x + r, y + r, x + w - r, y + h - r).buffer(r, Q)


def shackle():
    """A round-ended bar along the left leg, over the half circle and down the right leg."""
    r = (SHACKLE_W - BAR) / 2
    cy = 10 + BAR / 2 + r
    arc = [(32 + r * math.cos(math.radians(a / 4)), cy + r * math.sin(math.radians(a / 4))) for a in range(720, 1441)]
    left = BODY_TOP + LEG_IN - BAR / 2
    right = BODY_TOP - LEG_UP - BAR / 2
    assert right >= cy - 1e-9, "the right leg would end above the bend"
    return LineString([(32 - r, left)] + arc + [(32 + r, right)]).buffer(BAR / 2, Q)


def keyhole(cx=32.0, top=BODY_TOP + 6.2, r=3.5, w0=3.4, w1=5.8, h=11.0):
    """A round head (radius r, its top at `top`) on a slot that widens from w0 to w1; h is the full height."""
    cy = top + r
    slot = Polygon([(cx - w0 / 2, cy), (cx + w0 / 2, cy), (cx + w1 / 2, top + h), (cx - w1 / 2, top + h)])
    g = Point(cx, cy).buffer(r, Q).union(slot)
    return g.buffer(1.2, Q).buffer(-1.2, Q).buffer(-1.0, Q).buffer(1.0, Q)


KEYHOLE = keyhole()
BODY = rrect(32 - BODY_W / 2, BODY_TOP, BODY_W, BODY_H, BODY_H * 0.3125).difference(KEYHOLE)
SHACKLE = shackle()


# ---------------------------------------------------------------- the files

# Stacked like NeoDesk's mark: body, shackle, then the overlap on top.
D_BODY = path_d(BODY)
D_SHACKLE = path_d(SHACKLE)
D_BOTH = path_d(BODY.intersection(SHACKLE))
# One colour: body and shackle as one shape, the keyhole stays a hole.
D_MONO = path_d(BODY.union(SHACKLE))


def mark(p):
    return (f'<path fill="{p["a"]}" fill-rule="evenodd" d="{D_BODY}"/><path fill="{p["b"]}" d="{D_SHACKLE}"/>'
            f'<path fill="{p["m"]}" d="{D_BOTH}"/>')


def mono(p):
    return f'<path fill="{p["text"]}" fill-rule="evenodd" d="{D_MONO}"/>'


if __name__ == "__main__":
    os.makedirs(out_dir, exist_ok=True)
    head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="{}" role="img" aria-label="NeoStack ID"><title>NeoStack ID</title>'

    # Full logo: font size F, mark box 1.45 F centred on half the cap height, gap 0.3 F (NeoDesk's lockup).
    F = 100.0
    s = F / font.upem
    M = 1.45 * F
    unit = M / 48.0                  # the mark box is the 8..56 window of the 64 grid
    mark_y = -(font.cap * s) / 2 - M / 2
    d, (bx0, by0, bx1, by1) = font.outline(TEXT, s, M + 0.3 * F)
    minx = 2 * unit
    miny, maxy = min(mark_y + 2 * unit, by0), max(mark_y + 46 * unit, by1)
    vb = f"{minx:.2f} {miny:.2f} {bx1 - minx:.2f} {maxy - miny:.2f}"
    mt = f"translate({-8 * unit:.3f} {mark_y - 8 * unit:.3f}) scale({unit:.5f})"

    for mode, p in COLORS.items():
        for kind, draw in (("", mark), ("-mono", mono)):
            write(out_dir, f"mark{kind}-on-{mode}.svg", head.format("10 10 44 44") + draw(p) + "</svg>")
            write(out_dir, f"logo{kind}-on-{mode}.svg", head.format(vb) + f'<g transform="{mt}">{draw(p)}</g>'
                  f'<path fill="{p["text"]}" d="{d}"/></svg>')

    # App icon and favicon: the mark at 0.66 on the console's dark tile.
    tile = (f'<rect width="64" height="64" rx="14" fill="{TILE}"/>'
            f'<g transform="translate(32 32) scale(.66) translate(-32 -32)">{mark(COLORS["dark"])}</g></svg>')
    write(out_dir, "app-icon.svg", head.format("0 0 64 64") + tile)
    write(out_dir, "favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">' + tile)

    x0, y0, x1, y1 = BODY.union(SHACKLE).bounds
    print(f"mark x {x0:g}..{x1:g}, y {y0:g}..{y1:g}, body top {BODY_TOP:g}")
    print("logo viewBox", vb)
