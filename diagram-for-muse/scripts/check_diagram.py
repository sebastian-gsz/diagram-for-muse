#!/usr/bin/env python3
"""Validate the geometry of a diagram draft (or built HTML) from this skill.

Checks, for every edge in the file:

(a) no arrow segment crosses a node tile, a node name/role text zone, a
    group label zone, or an edge label belonging to another edge;
(b) every arrow endpoint (start and end of each path) touches the connection
    boundary of a node: a tile side or a node-box bottom edge, within 6 px
    (the 4-6 px gap the geometry rules leave for the arrowhead);
(c) no unresolved %%TOKEN%% placeholders remain (on a draft, the
    %%ICON_%%/%%FONT_%% placeholders build.py fills in are expected and
    are skipped with a note; any other %%...%% token is a defect);
(d) no node sits outside the canvas, and no node straddles a group border
    (a node overlapping a group must be fully inside it).

Usage:
    python3 scripts/check_diagram.py <draft.html|out.html> [more files ...]

Exit 0 when every file passes, 1 when any defect is found, 2 on usage or
file errors. Defects name the edge (its `d` attribute) and the text or box
affected, so the draft can be fixed and rebuilt.

Notes on what is NOT checked here, by design: crossing another *edge* is
normal diagram practice (see references/geometry.md). Edge labels (class
`el`) ARE checked since 30-12-2026: an edge label is a protected zone,
and no segment of any other edge may cross or graze it (3 px brush). The
halo in the template only masks a line behind a label; it does not stop a
line striking through the text, which is why the check exists — it was
added after a real defect in the APEX diagram, where two arrows crossed
the "HTTPS" and "acceso" labels of other edges and the old validator
passed the file. A label belongs to the edge written immediately before
it in the file (the template writes a label right after its path); if
that edge is nowhere near the label, the nearest edge within 25 px is
used instead, and a label with no edge nearby has no owner, so any
crossing is a defect.

Only the standard library is used. Label widths are estimates: group
labels use 12 px semibold display font (about 7.5 px per character, plus
the 14 px label icon and its 6 px gap); node name/role text is centred in
the 132 px node box, so the whole text zone under the tile is protected;
edge labels use the 11 px edge-label font (about 6.5 px per character,
baseline y, zone from y-11 to y+3).
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

TOKEN_RE = re.compile(r"%%[A-Za-z0-9_]+%%")
STYLE_NUM = re.compile(r"([a-z-]+)\s*:\s*(-?\d+(?:\.\d+)?)px")
VIEWBOX_RE = re.compile(r"viewBox=\"0 0 (\d+) (\d+)\"")

# Node box: 132 wide, ~100 high (tile 60 + name + role). Text zone under tile.
NODE_W = 132
NODE_H = 100
TILE = 60
TEXT_TOP = 64          # name starts at topY+68; keep a small margin
LABEL_CHAR_W = 7.5     # 12 px semibold display font, conservative average
EDGE_LABEL_CHAR_W = 6.5  # 11 px edge-label font
EDGE_LABEL_H = 11        # edge-label zone: baseline y-11 .. y+3
EDGE_LABEL_BRUSH = 3.0   # a line may not even graze another edge's label
EDGE_LABEL_OWNER_MAX_DIST = 25.0  # plausibility radius for label ownership
ENDPOINT_TOL = 6.5     # the geometry rules leave a 4-6 px gap for arrowheads


def parse_style(style):
    """Return {property: float px value} for a style attribute."""
    return {m.group(1): float(m.group(2)) for m in STYLE_NUM.finditer(style or "")}


def seg_intersects_rect(p1, p2, rect):
    """True when segment p1->p2 passes through the interior of rect.

    rect is (x0, y0, x1, y1). The segment is tested against the rect
    shrunk by 1 px, so a line merely touching a border does not count.
    Handles axis-aligned and diagonal segments.
    """
    x0, y0, x1, y1 = rect[0] + 1, rect[1] + 1, rect[2] - 1, rect[3] - 1
    if x0 >= x1 or y0 >= y1:
        return False
    # Liang-Barsky clipping of the segment against the rect.
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, p1[0] - x0), (dx, x1 - p1[0]),
                 (-dy, p1[1] - y0), (dy, y1 - p1[1])):
        if p == 0:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    # A positive-length overlap inside the rect means a real crossing;
    # a touch at a single point (t0 == t1) does not.
    return t1 - t0 > 1e-9


def point_seg_dist(px, py, ax, ay, bx, by):
    """Distance from point (px, py) to segment (ax, ay)->(bx, by)."""
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    cx, cy = ax + t * dx, ay + t * dy
    return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5


def parse_path_d(d):
    """Parse an orthogonal path (M/H/V/L only) into a list of points.

    Returns None when the path uses commands this skill does not emit.
    """
    tokens = re.findall(r"[MHVLZ]|-?\d+(?:\.\d+)?", d or "")
    pts, cur, cmd = [], None, None
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in "MHVLZ":
            cmd = tok
            i += 1
            if cmd == "Z":
                if pts:
                    pts.append(pts[0])
                continue
            continue
        if cmd is None:
            return None
        try:
            v = float(tok)
        except ValueError:
            return None
        if cmd == "M":
            cur = (v, float(tokens[i + 1]))
            pts.append(cur)
            i += 2
            cmd = "L"  # further coordinate pairs after M are implicit lines
        elif cmd == "H":
            cur = (v, cur[1])
            pts.append(cur)
            i += 1
        elif cmd == "V":
            cur = (cur[0], v)
            pts.append(cur)
            i += 1
        elif cmd == "L":
            cur = (v, float(tokens[i + 1]))
            pts.append(cur)
            i += 2
        else:
            return None
    return pts if len(pts) >= 2 else None


class DiagramParser(HTMLParser):
    """Collect canvas size, groups, nodes, layer bars and edges from a draft."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.width = self.height = None
        self.groups = []   # {rect, label}
        self.nodes = []    # {cx, top, left}
        self.layers = []   # {rect}
        self.edges = []    # {d, points, cls}
        self.edge_labels = []  # {x, y, text, anchor, owner}
        self._in_defs = False
        self._group = None       # group currently being parsed
        self._group_depth = 0
        self._in_glabel = False
        self._label_text = []
        self._in_edge_label = False
        self._label_pos = None
        self._label_anchor = "start"
        self._label_owner = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "defs":
            self._in_defs = True
        if tag == "svg" and "edges" in cls:
            m = VIEWBOX_RE.search(f'viewBox="{a.get("viewbox", "")}"')
            if m:
                self.width, self.height = int(m.group(1)), int(m.group(2))
        if tag == "div":
            st = parse_style(a.get("style", ""))
            if "group" in cls.split():
                self._group = {"rect": (st.get("left", 0), st.get("top", 0),
                                        st.get("left", 0) + st.get("width", 0),
                                        st.get("top", 0) + st.get("height", 0)),
                               "classes": cls, "label": ""}
                self.groups.append(self._group)
                self._group_depth = 1
            elif self._group is not None:
                self._group_depth += 1
                if "g-label" in cls.split():
                    self._in_glabel = True
                    self._label_text = []
            if "node" in cls.split():
                left, top = st.get("left", 0), st.get("top", 0)
                self.nodes.append({"left": left, "top": top, "cx": left + NODE_W / 2})
            if "layer" in cls.split():
                self.layers.append({"rect": (st.get("left", 0), st.get("top", 0),
                                             st.get("left", 0) + st.get("width", 0),
                                             st.get("top", 0) + st.get("height", 0))})
        if tag == "path" and not self._in_defs:
            pts = parse_path_d(a.get("d", ""))
            if pts is not None:
                self.edges.append({"d": a.get("d", ""), "points": pts,
                                   "cls": cls})
            elif a.get("d"):
                self.edges.append({"d": a.get("d", ""), "points": None,
                                   "cls": cls})
        if tag == "text" and "el" in cls.split():
            self._in_edge_label = True
            self._label_pos = (float(a.get("x", 0)), float(a.get("y", 0)))
            self._label_anchor = a.get("text-anchor", "start")
            # The label belongs to the edge written immediately before it
            # (the template writes a label right after its path).
            self._label_owner = len(self.edges) - 1 if self.edges else None
            self._label_text = []

    def handle_endtag(self, tag):
        if tag == "defs":
            self._in_defs = False
        if tag == "div" and self._group is not None:
            if self._in_glabel:
                self._group["label"] = "".join(self._label_text).strip()
                self._in_glabel = False
            self._group_depth -= 1
            if self._group_depth == 0:
                self._group = None
        if tag == "text" and self._in_edge_label:
            self.edge_labels.append({"x": self._label_pos[0],
                                     "y": self._label_pos[1],
                                     "text": "".join(self._label_text).strip(),
                                     "anchor": self._label_anchor,
                                     "owner": self._label_owner})
            self._in_edge_label = False

    def handle_data(self, data):
        if self._in_glabel:
            self._label_text.append(data)
        if self._in_edge_label:
            self._label_text.append(data)


def label_zone(group):
    """Estimated screen zone of a group label (top-left corner of the group)."""
    x0, y0, _, _ = group["rect"]
    text = group["label"]
    if "aws" in group["classes"] and "az" not in group["classes"]:
        # AWS Cloud label sits on the top border with a 30 px icon.
        return (x0 - 1.5, y0 - 1.5, x0 - 1.5 + 30 + 8 + len(text) * LABEL_CHAR_W,
                y0 - 1.5 + 30)
    return (x0 + 12, y0 + 12,
            x0 + 12 + 14 + 6 + len(text) * LABEL_CHAR_W, y0 + 12 + 18)


def edge_label_zone(label):
    """Estimated screen zone of an edge label (11 px font, baseline y).

    text-anchor decides where the text extends from x: "start" to the
    right, "middle" centred on x, "end" to the left.
    """
    w = len(label["text"]) * EDGE_LABEL_CHAR_W
    anchor = label.get("anchor", "start")
    if anchor == "middle":
        x0 = label["x"] - w / 2
    elif anchor == "end":
        x0 = label["x"] - w
    else:
        x0 = label["x"]
    return (x0, label["y"] - EDGE_LABEL_H, x0 + w, label["y"] + 3)


def edge_near_zone(edge, zone, pad):
    """True when any segment of edge passes within pad px of zone."""
    if edge["points"] is None:
        return False
    big = (zone[0] - pad, zone[1] - pad, zone[2] + pad, zone[3] + pad)
    return any(seg_intersects_rect(p1, p2, big)
               for p1, p2 in zip(edge["points"], edge["points"][1:]))


def check_file(path):
    """Return a list of defect strings for one draft/built HTML file."""
    text = Path(path).read_text(encoding="utf-8")
    defects = []

    tokens = sorted(set(TOKEN_RE.findall(text)))
    # Placeholders are expected in a draft (build.py fills them in); only
    # flag them on a built file, and always flag any other %%...%% token.
    placeholders = [t for t in tokens if t.startswith("%%ICON_") or
                    t.startswith("%%FONT_")]
    stray = [t for t in tokens if t not in placeholders]
    for tok in stray:
        defects.append(f"unresolved token {tok} (build the file again)")
    if placeholders:
        print(f"{path}: note: {len(placeholders)} placeholder token(s) "
              f"skipped (draft; filled in by build.py)")

    parser = DiagramParser()
    parser.feed(text)
    if parser.width is None:
        return defects + ["cannot determine the canvas size (no svg.edges viewBox)"]
    W, H = parser.width, parser.height

    # Protected zones: node tiles, node text zones, group label zones,
    # layer bars (their text lives inside the bar itself).
    zones = []  # (rect, description)
    for n in parser.nodes:
        cx, top, left = n["cx"], n["top"], n["left"]
        zones.append(((cx - TILE / 2, top, cx + TILE / 2, top + TILE),
                      f"tile of node at cx={cx:g}"))
        zones.append(((left, top + TEXT_TOP, left + NODE_W, top + NODE_H),
                      f"text of node at cx={cx:g} (name/role)"))
    for lay in parser.layers:
        zones.append((lay["rect"], "layer bar"))
    for g in parser.groups:
        zones.append((label_zone(g), f'group label "{g["label"]}"'))

    # Edge-label zones: each label belongs to the edge written immediately
    # before it; if that edge is nowhere near the label (an unusual file),
    # fall back to the first edge passing within 25 px of the label zone,
    # and leave the label ownerless if none does.
    label_zones = []  # (rect, text, owner edge index or None)
    for lab in parser.edge_labels:
        zone = edge_label_zone(lab)
        owner = lab.get("owner")
        if owner is not None and not edge_near_zone(parser.edges[owner], zone,
                                                    EDGE_LABEL_OWNER_MAX_DIST):
            owner = None
        if owner is None:
            for i, e in enumerate(parser.edges):
                if edge_near_zone(e, zone, EDGE_LABEL_OWNER_MAX_DIST):
                    owner = i
                    break
        label_zones.append((zone, lab["text"], owner))

    # (d) bounds and group containment.
    for n in parser.nodes:
        box = (n["left"], n["top"], n["left"] + NODE_W, n["top"] + NODE_H)
        if box[0] < 0 or box[1] < 0 or box[2] > W or box[3] > H:
            defects.append(f"node at cx={n['cx']:g} sticks out of the "
                           f"{W}x{H} canvas (box {box})")
        for g in parser.groups:
            gx0, gy0, gx1, gy1 = g["rect"]
            overlaps = not (box[2] <= gx0 or box[0] >= gx1 or
                            box[3] <= gy0 or box[1] >= gy1)
            inside = (box[0] >= gx0 - 1 and box[1] >= gy0 - 1 and
                      box[2] <= gx1 + 1 and box[3] <= gy1 + 1)
            if overlaps and not inside:
                defects.append(f"node at cx={n['cx']:g} straddles the border "
                               f"of group \"{g['label']}\" (part inside, part outside)")
    for lay in parser.layers:
        x0, y0, x1, y1 = lay["rect"]
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            defects.append(f"layer bar {lay['rect']} sticks out of the "
                           f"{W}x{H} canvas")

    # Connection boundaries for the endpoint check: tile sides plus the
    # node-box bottom edge (and layer-bar perimeters).
    boundaries = []
    for n in parser.nodes:
        cx, top, left = n["cx"], n["top"], n["left"]
        t = (cx - TILE / 2, top, cx + TILE / 2, top + TILE)
        boundaries.append(((t[0], t[1]), (t[2], t[1])))
        boundaries.append(((t[0], t[3]), (t[2], t[3])))
        boundaries.append(((t[0], t[1]), (t[0], t[3])))
        boundaries.append(((t[2], t[1]), (t[2], t[3])))
        boundaries.append(((left, top + NODE_H), (left + NODE_W, top + NODE_H)))
    for lay in parser.layers:
        x0, y0, x1, y1 = lay["rect"]
        boundaries.append(((x0, y0), (x1, y0)))
        boundaries.append(((x0, y1), (x1, y1)))
        boundaries.append(((x0, y0), (x0, y1)))
        boundaries.append(((x1, y0), (x1, y1)))

    def endpoint_ok(pt):
        if not boundaries:
            return False
        return min(point_seg_dist(pt[0], pt[1], a[0], a[1], b[0], b[1])
                   for a, b in boundaries) <= ENDPOINT_TOL

    def inside_forbidden(pt):
        """True when a point lands inside a tile or a node text zone."""
        for n in parser.nodes:
            cx, top, left = n["cx"], n["top"], n["left"]
            if cx - TILE / 2 < pt[0] < cx + TILE / 2 and top < pt[1] < top + TILE:
                return f"tile of node at cx={cx:g}"
            if left < pt[0] < left + NODE_W and top + TEXT_TOP < pt[1] < top + NODE_H:
                return f"text of node at cx={cx:g}"
        return None

    for i, e in enumerate(parser.edges):
        d = e["d"]
        pts = e["points"]
        if pts is None:
            defects.append(f'edge d="{d}" uses path commands this skill '
                           f"does not emit (only M/H/V/L)")
            continue
        # (a) no segment crosses a protected zone.
        for p1, p2 in zip(pts, pts[1:]):
            for rect, what in zones:
                if seg_intersects_rect(p1, p2, rect):
                    defects.append(f'edge d="{d}" crosses the {what}')
            # ... nor another edge's label (3 px brush; its own edge is
            # allowed to run beside its label, never through it).
            for lrect, ltext, owner in label_zones:
                if owner == i:
                    continue
                big = (lrect[0] - EDGE_LABEL_BRUSH, lrect[1] - EDGE_LABEL_BRUSH,
                       lrect[2] + EDGE_LABEL_BRUSH, lrect[3] + EDGE_LABEL_BRUSH)
                if seg_intersects_rect(p1, p2, big):
                    defects.append(f'edge d="{d}" crosses the edge label '
                                   f'"{ltext}"')
        # (b) both endpoints must touch a node connection boundary.
        for pt in (pts[0], pts[-1]):
            hit = inside_forbidden(pt)
            if hit:
                defects.append(f'edge d="{d}" ends inside the {hit} at {pt}')
            elif not endpoint_ok(pt):
                defects.append(f'edge d="{d}" has a loose end at {pt}: '
                               f"no node border within {ENDPOINT_TOL:g} px")

    # Deduplicate identical findings (one elbow can cross the same zone
    # with two of its segments); keep first-seen order.
    seen = set()
    unique = []
    for defect in defects:
        if defect not in seen:
            seen.add(defect)
            unique.append(defect)
    return unique


def main(argv):
    if len(argv) < 2:
        print("usage: python3 scripts/check_diagram.py <draft.html|out.html> [...]",
              file=sys.stderr)
        return 2
    failed = False
    for path in argv[1:]:
        try:
            defects = check_file(path)
        except OSError as exc:
            print(f"{path}: ERROR: {exc}", file=sys.stderr)
            return 2
        if defects:
            failed = True
            print(f"{path}: FAIL ({len(defects)} defect(s))")
            for defect in defects:
                print(f"  - {defect}")
        else:
            print(f"{path}: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
