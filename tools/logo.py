"""What the make_logo.py scripts of NeoPBX, NeoStack and NeoStack ID share: the family's colours,
the wordmark's font and how a file is written. Needs fontTools.
"""
import os

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

COLORS = {
    "dark": {"a": "#58a6ff", "m": "#3fd0c4", "b": "#a3e635", "text": "#e4e7e7"},
    "light": {"a": "#1f6feb", "m": "#0f9e96", "b": "#4d8f06", "text": "#1b1e1f"},
}
TILE = "#141616"


def num(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def write(out_dir, name, svg):
    with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg + "\n")


def kern_table(font):
    pairs = {}
    gpos = font["GPOS"].table
    lookups = set()
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == "kern":
            lookups.update(fr.Feature.LookupListIndex)
    for li in sorted(lookups):
        lookup = gpos.LookupList.Lookup[li]
        for st in lookup.SubTable:
            if lookup.LookupType == 9:
                st = st.ExtSubTable
            if getattr(st, "LookupType", 2) != 2 and lookup.LookupType not in (2, 9):
                continue
            cov = st.Coverage.glyphs
            if st.Format == 1:
                for i, first in enumerate(cov):
                    for pvr in st.PairSet[i].PairValueRecord:
                        v = pvr.Value1
                        pairs.setdefault((first, pvr.SecondGlyph), getattr(v, "XAdvance", 0) if v else 0)
            elif st.Format == 2:
                c1, c2 = st.ClassDef1.classDefs, st.ClassDef2.classDefs
                for first in cov:
                    rec = st.Class1Record[c1.get(first, 0)]
                    for second, k2 in c2.items():
                        v = rec.Class2Record[k2].Value1
                        adv = getattr(v, "XAdvance", 0) if v else 0
                        if adv:
                            pairs.setdefault((first, second), adv)
    return pairs


class Font:
    """Funnel Display at the wordmarks' weight, with its kerning."""

    def __init__(self, path):
        font = instantiateVariableFont(TTFont(path), {"wght": 700})
        self.upem = font["head"].unitsPerEm
        self.cmap = font.getBestCmap()
        self.gs = font.getGlyphSet()
        self.hmtx = font["hmtx"]
        self.cap = font["OS/2"].sCapHeight
        self.kern = kern_table(font)
        self.track = -0.03 * self.upem

    def outline(self, text, s, x0, y0=0.0):
        """The path and the bounds of text at `s` px per unit, its baseline at y0, starting at x0."""
        pen, bpen = SVGPathPen(self.gs), BoundsPen(self.gs)
        x = 0.0
        names = [self.cmap[ord(ch)] for ch in text]
        for i, g in enumerate(names):
            t = (s, 0, 0, -s, x0 + x * s, y0)
            for target in (pen, bpen):
                self.gs[g].draw(TransformPen(target, t))
            x += self.hmtx[g][0]
            if i + 1 < len(names):
                x += self.kern.get((g, names[i + 1]), 0) + self.track
        return pen.getCommands(), bpen.bounds


def lockup(out_dir, name, font, text, outline, mark, mono):
    """Writes the logo, the mark, their one-colour versions, the app icon and the favicon. `outline` draws the
    wordmark, `mark` and `mono` the mark in a theme's colours. Returns the head of the product's SVG files, with
    its viewBox left open, and the logo's viewBox.
    """
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{{}}" role="img" aria-label="{name}"><title>{name}</title>'

    # Full logo: font size F, mark box 1.45 F centred on half the cap height, gap 0.3 F (NeoDesk's lockup).
    F = 100.0
    s = F / font.upem
    M = 1.45 * F
    unit = M / 48.0                  # the mark box is the 8..56 window of the 64 grid
    mark_y = -(font.cap * s) / 2 - M / 2
    d, (bx0, by0, bx1, by1) = outline(text, s, M + 0.3 * F)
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
    return head, vb
