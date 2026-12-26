"""Writes shapely shapes as SVG paths of lines and circular arcs, for the make_logo.py scripts whose
shapes are worked out with shapely.
"""
import math

from shapely.geometry.polygon import orient

from logo import num

TOL = 0.0015


def _circle3(p, q, r):
    (ax, ay), (bx, by), (cx, cy) = p, q, r
    dd = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(dd) < 1e-9:
        return None
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / dd
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / dd
    return ux, uy, math.hypot(ax - ux, ay - uy)


def _fit(pts):
    """One line or arc through all of pts (and the middle of every edge), or None."""
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    probes = pts[1:-1] + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:])]
    ln = math.hypot(x1 - x0, y1 - y0)
    if ln < 1e-9:
        return None
    if all(abs((x1 - x0) * (y0 - py) - (x0 - px) * (y1 - y0)) / ln < TOL for px, py in probes):
        return ("L", x1, y1)
    if len(pts) < 4:
        return None
    c = _circle3(pts[0], pts[len(pts) // 2], pts[-1])
    if not c or c[2] > 400:
        return None
    ux, uy, r = c
    if any(abs(math.hypot(px - ux, py - uy) - r) > TOL for px, py in probes):
        return None
    turn = 0.0
    for a, b in zip(pts, pts[1:]):
        t = math.atan2(b[1] - uy, b[0] - ux) - math.atan2(a[1] - uy, a[0] - ux)
        turn += (t + math.pi) % (2 * math.pi) - math.pi
    if abs(turn) > math.radians(170):
        return None
    return ("A", r, 1 if turn > 0 else 0, x1, y1)


def _pieces(pts, start, stop):
    """Greedy: the longest line or arc from each point on, over pts[start..stop]."""
    out, i = [], start
    while i < stop:
        good, j = None, i + 1
        while j <= stop:
            f = _fit(pts[i:j + 1])
            if f is None and j > i + 3:
                break
            if f is not None:
                good = (j, f)
            j += 1
        out.append(good)
        i = good[0]
    return out


def _ring(coords):
    pts = [coords[0]]
    for p in coords[1:]:
        if math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-7:
            pts.append(p)
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-7:
        pts.pop()
    n = len(pts)

    def turning(k):
        a, b, c = pts[k - 1], pts[k], pts[(k + 1) % n]
        t = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        return abs((t + math.pi) % (2 * math.pi) - math.pi)

    corners = [k for k in range(n) if turning(k) > math.radians(12)]
    if not corners:
        # A smooth outline: fit once to find a real joint, then start there.
        first = _pieces(pts + pts[:1], 0, n)[0][0] % n
        corners = [first]
    pts = pts[corners[0]:] + pts[:corners[0]]
    stops = sorted((k - corners[0]) % n for k in corners)[1:] + [n]
    pts.append(pts[0])
    cmds, at = [], 0
    for stop in stops:
        cmds += [f for _, f in _pieces(pts, at, stop)]
        at = stop
    return pts[0], cmds


def parts(g):
    return [] if g.is_empty else [g] if g.geom_type == "Polygon" else [q for q in g.geoms if q.area > .01]


def path_d(g):
    out = []
    for poly in parts(g):
        poly = orient(poly)
        for ring in [poly.exterior] + list(poly.interiors):
            (mx, my), cmds = _ring(list(ring.coords))
            seg = [f"M{num(mx)} {num(my)}"]
            for c in cmds:
                if c[0] == "L":
                    seg.append(f"L{num(c[1])} {num(c[2])}")
                else:
                    seg.append(f"A{num(c[1])} {num(c[1])} 0 0 {c[2]} {num(c[3])} {num(c[4])}")
            out.append("".join(seg) + "Z")
    return "".join(out)
