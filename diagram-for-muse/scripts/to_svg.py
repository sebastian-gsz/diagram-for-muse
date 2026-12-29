#!/usr/bin/env python3
"""Convert a built diagram-for-muse HTML file to a standalone SVG file.

Usage:
    python3 scripts/to_svg.py <in.html> <out.svg>

The input must be a file produced by ``scripts/build.py``: self-contained,
with every icon already inlined as a data URI. The output is a single
standalone ``.svg`` with the same canvas size, groups, nodes, layer bars,
edges and edge labels. SVG icons are inlined as nested ``<svg>`` elements
carrying the icon's own markup — not as ``<image>`` data URIs, which many
Windows viewers (Photos, Explorer preview, Office, Inkscape...) do not
load, so the icons would come out blank there. Raster icons (PNG, WebP,
JPEG data URIs) stay as embedded ``<image>`` data URIs, which every
viewer loads.

Only the **light theme** is generated: colours are read from the ``:root``
custom properties of the input file's ``<style>`` (so a diagram that
overrides ``--color-accent``, e.g. the orange accent of the NTP diagram,
keeps its own accent), and the light variant of any ``lt``/``dk`` icon
pair is used. There is no ``--dark`` mode yet.

Differences to expect vs. the HTML render:

* Icons are inlined as nested ``<svg>`` elements, so the diagram also
  renders in Windows viewers that do not load SVG ``<image>`` data URIs.
  Raster icons (PNG/WebP/JPEG) stay as ``<image>`` data URIs, which every
  viewer loads; an SVG icon that cannot be parsed is kept as ``<image>``
  instead of being dropped.
* Fonts are **not embedded** in the SVG. Text uses ``"Geist", sans-serif``
  for names and ``"JetBrains Mono", monospace`` for roles and labels, so
  the exact glyph shapes depend on the fonts installed where the SVG is
  viewed. Install Geist / JetBrains Mono for a pixel-close match.
* The tile drop shadow, the translucent veil behind node labels and the
  graph-paper grid are approximated: the grid is drawn as a 24px pattern,
  label halos use a paper-coloured stroke instead of the veil.
* Group corners are square where the template uses ``border-radius: 0``
  (AWS groups) and 10px / 6px elsewhere, as in the template.
* ``context-stroke`` arrowheads from the HTML cannot be used in a
  standalone SVG, so one filled-triangle / open-chevron marker is emitted
  per edge colour used.

Standard library only. Exit code is non-zero with a clear message when
the input is missing, has no canvas, still contains unresolved
``%%...%%`` tokens, or contains neither nodes nor layer bars.
"""

import argparse
import base64
import html
import math
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.sax.saxutils import escape


def esc_attr(value):
    """Escape a string for use inside a double-quoted XML attribute."""
    return escape(value, {'"': "&quot;"})

# ---------------------------------------------------------------------------
# Colour handling: the template expresses its palette as oklch() tokens.
# They are converted to sRGB hex here so the SVG works in any viewer,
# including ones without oklch() support. An alpha (``/ .5``) becomes a
# separate fill-/stroke-opacity attribute.
# ---------------------------------------------------------------------------

NAMED = {"white": "#ffffff", "black": "#000000", "transparent": None}


def _oklch_to_rgb(light, chroma, hue_deg):
    """oklch (L 0..1, C, H deg) -> (r, g, b) floats 0..1, per Björn Ottosson."""
    h = math.radians(hue_deg)
    a = chroma * math.cos(h)
    b = chroma * math.sin(h)
    l_ = light + 0.3963377774 * a + 0.2158037573 * b
    m_ = light - 0.1055613458 * a - 0.0638541728 * b
    s_ = light - 0.0894841775 * a - 1.2914855480 * b
    l3, m3, s3 = l_ ** 3, m_ ** 3, s_ ** 3
    r = +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3
    g = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3
    bl = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3
    return r, g, bl


def _linear_to_srgb(x):
    x = min(max(x, 0.0), 1.0)
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def parse_color(value):
    """CSS colour string -> (hex, alpha). Raises ValueError on unknown input."""
    value = value.strip()
    m = re.match(
        r"oklch\(\s*([\d.]+)%?\s+([\d.]+)\s+([\d.]+)\s*(?:/\s*([\d.]+)\s*)?\)$",
        value,
    )
    if m:
        light_s, chroma_s, hue_s, alpha_s = m.groups()
        light = float(light_s)
        if light > 1:  # given as a percentage
            light /= 100.0
        r, g, b = _oklch_to_rgb(light, float(chroma_s), float(hue_s))
        alpha = float(alpha_s) if alpha_s else 1.0
        return (
            "#%02x%02x%02x"
            % (
                round(_linear_to_srgb(r) * 255),
                round(_linear_to_srgb(g) * 255),
                round(_linear_to_srgb(b) * 255),
            ),
            alpha,
        )
    if value.startswith("#"):
        h = value[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) == 6:
            return "#" + h.lower(), 1.0
        if len(h) == 8:  # #rrggbbaa
            return "#" + h[:6].lower(), int(h[6:], 16) / 255.0
    if value.lower() in NAMED:
        hexv = NAMED[value.lower()]
        return (hexv, 1.0) if hexv else ("#000000", 0.0)
    raise ValueError(f"unsupported colour value: {value!r}")


def resolve_tokens(raw_tokens):
    """Resolve ``var(--other)`` references between :root tokens."""
    tokens = dict(raw_tokens)
    for _ in range(5):
        changed = False
        for name, val in list(tokens.items()):
            m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", val.strip())
            if m and m.group(1) in tokens and tokens[m.group(1)] != val:
                tokens[name] = tokens[m.group(1)]
                changed = True
        if not changed:
            break
    return tokens


def extract_root_tokens(style_text):
    """All ``:root { --name: value; }`` blocks (light theme only).

    The ``[data-theme="dark"]`` block is deliberately ignored: this
    converter only emits the light theme. Later blocks override earlier
    ones, so a diagram's own ``:root`` additions (e.g. ``--color-layer``)
    win over the template's.
    """
    tokens = {}
    for block in re.findall(r":root\s*\{([^}]*)\}", style_text):
        for name, val in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", block):
            tokens[name.strip()] = val.strip()
    return resolve_tokens(tokens)


# ---------------------------------------------------------------------------
# HTML parsing (stdlib only). Only the .canvas subtree is collected.
# ---------------------------------------------------------------------------

STYLE_RE = re.compile(r"([\w-]+)\s*:\s*([-.\d]+)px")


def parse_style(style):
    out = {}
    for name, val in STYLE_RE.findall(style or ""):
        out[name] = float(val)
    return out


def classes_of(attrs):
    return (attrs.get("class") or "").split()


class DiagramParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._in_style = False
        self.style_text = ""
        self.canvas = None  # (width, height) from svg.edges viewBox
        self.canvas_style = None  # (width, height) from .canvas CSS
        self.groups = []
        self.nodes = []
        self.layers = []
        self.strata = []
        self.edges = []  # dicts: d, cls, marker_start, marker_end
        self.edge_texts = []  # dicts: x, y, anchor, cls, text
        self._stack = []  # frames: dicts describing the open element
        self._canvas_depth = 0

    # -- stack helpers -----------------------------------------------------
    # Void elements have no end tag: they must never push a frame or the
    # stack (and the canvas-depth counter) drifts out of sync.
    VOID_TAGS = frozenset(
        {
            "img", "br", "meta", "link", "hr", "input", "area", "base",
            "col", "embed", "source", "track", "wbr",
        }
    )

    def _current(self, kind):
        for frame in reversed(self._stack):
            if frame["kind"] == kind:
                return frame
        return None

    def _in_kind(self, kind):
        return self._current(kind) is not None

    # -- HTMLParser callbacks ----------------------------------------------
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self._in_title = True
            return
        if tag == "style":
            self._in_style = True
            return
        if tag == "svg" and "edges" in classes_of(attrs):
            vb = attrs.get("viewBox", "")
            parts = vb.split()
            if len(parts) == 4:
                self.canvas = (float(parts[2]), float(parts[3]))
            if self._canvas_depth:
                self._canvas_depth += 1
            self._stack.append({"kind": "edges"})
            return
        if not self._canvas_depth and tag == "div" and "canvas" in classes_of(attrs):
            self._canvas_depth = 1
            self._stack.append({"kind": "canvas"})
            return
        if self._canvas_depth:
            self._canvas_depth += 1
        if not self._canvas_depth:
            return
        if tag in self.VOID_TAGS:
            if tag == "img":
                src = attrs.get("src", "")
                img_cls = classes_of(attrs)
                # innermost container wins: a tile <img> sits inside a
                # node that itself sits inside a group.
                for kind in ("node", "layer", "group"):
                    frame = self._current(kind)
                    if frame is not None:
                        key = "label_imgs" if kind == "group" else "imgs"
                        frame.setdefault(key, []).append(
                            {"src": src, "classes": img_cls}
                        )
                        break
            elif tag == "br":
                for kind in ("name", "role"):
                    frame = self._current(kind)
                    if frame is not None:
                        frame[kind].append("\n")
                        break
            return
        cls = classes_of(attrs)
        if tag == "div" and "group" in cls:
            st = parse_style(attrs.get("style", ""))
            self._stack.append(
                {
                    "kind": "group",
                    "classes": cls,
                    "style": st,
                    "label": "",
                    "label_imgs": [],
                }
            )
        elif tag == "div" and "g-label" in cls:
            self._stack.append({"kind": "g-label"})
        elif tag == "div" and "node" in cls:
            st = parse_style(attrs.get("style", ""))
            self._stack.append(
                {
                    "kind": "node",
                    "style": st,
                    "tile_classes": [],
                    "imgs": [],
                    "name": [],
                    "role": [],
                }
            )
        elif tag == "div" and "tile" in cls:
            frame = self._current("node")
            if frame is not None:
                frame["tile_classes"] = cls
            self._stack.append({"kind": "tile"})
        elif tag == "div" and "name" in cls:
            self._stack.append({"kind": "name"})
        elif tag == "div" and "role" in cls:
            self._stack.append({"kind": "role"})
        elif tag == "div" and "layer" in cls:
            st = parse_style(attrs.get("style", ""))
            self._stack.append(
                {"kind": "layer", "style": st, "imgs": [], "lname": ""}
            )
        elif tag == "span" and "plate" in cls:
            self._stack.append({"kind": "plate"})
        elif tag == "span" and "lname" in cls:
            self._stack.append({"kind": "lname"})
        elif tag == "div" and "stratum" in cls:
            st = parse_style(attrs.get("style", ""))
            self._stack.append({"kind": "stratum", "style": st, "text": ""})
        elif tag == "defs":
            self._stack.append({"kind": "defs"})
        elif tag == "path" and self._in_kind("edges") and not self._in_kind("defs"):
            self.edges.append(
                {
                    "d": attrs.get("d", ""),
                    "cls": classes_of(attrs),
                    "marker_start": attrs.get("marker-start", ""),
                    "marker_end": attrs.get("marker-end", ""),
                }
            )
            self._stack.append({"kind": "path"})
        elif tag == "text" and self._in_kind("edges") and not self._in_kind("defs"):
            self._stack.append(
                {
                    "kind": "edge-text",
                    "x": float(attrs.get("x", 0)),
                    "y": float(attrs.get("y", 0)),
                    "anchor": attrs.get("text-anchor", "start"),
                    "cls": classes_of(attrs),
                    "text": "",
                }
            )
        else:
            self._stack.append({"kind": "other", "tag": tag})

    def handle_startendtag(self, tag, attrs):
        # <path ... /> arrives here; void tags (<img ... />) are handled
        # once by handle_starttag and must not be double-counted.
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
            return
        if tag == "style":
            self._in_style = False
            return
        if not self._stack:
            return
        frame = self._stack.pop()
        kind = frame.get("kind")
        if kind == "canvas":
            self._canvas_depth = 0
        elif kind == "group":
            self.groups.append(frame)
        elif kind == "node":
            self.nodes.append(frame)
        elif kind == "layer":
            self.layers.append(frame)
        elif kind == "stratum":
            self.strata.append(frame)
        elif kind == "edge-text":
            self.edge_texts.append(frame)
        if self._canvas_depth:
            self._canvas_depth -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._in_style:
            self.style_text += data
        elif not self._canvas_depth:
            return
        else:
            text = html.unescape(data)
            if not text.strip():
                return
            group = self._current("group")
            node = self._current("node")
            layer = self._current("layer")
            if self._in_kind("g-label") and group is not None:
                group["label"] += text
            elif self._in_kind("name") and node is not None:
                node["name"].append(text)
            elif self._in_kind("role") and node is not None:
                node["role"].append(text)
            elif self._in_kind("lname") and layer is not None:
                layer["lname"] += text
            elif self._in_kind("stratum"):
                frame = self._current("stratum")
                if frame is not None:
                    frame["text"] += text
            elif self._in_kind("edge-text"):
                frame = self._current("edge-text")
                if frame is not None:
                    frame["text"] += text


# ---------------------------------------------------------------------------
# SVG emission
# ---------------------------------------------------------------------------

DISPLAY = '"Geist", sans-serif'
MONO = '"JetBrains Mono", monospace'


def _num(v):
    return ("%g" % v) if isinstance(v, float) else str(v)


def _text_lines(parts):
    """Join collected text fragments, splitting on <br> markers."""
    lines, cur = [], ""
    for p in parts:
        if p == "\n":
            lines.append(cur)
            cur = ""
        else:
            cur += p
    lines.append(cur)
    return [ln.strip() for ln in lines]


def _pick_light_img(imgs):
    """Light-theme image: prefer a non-dark variant; fall back to any."""
    for img in imgs:
        if "dk" not in img["classes"]:
            return img["src"]
    return imgs[0]["src"] if imgs else ""


# ---------------------------------------------------------------------------
# Icon inlining: SVG icons are embedded as nested <svg> elements, not as
# <image> data URIs. Browsers render both, but many Windows viewers
# (Photos, Explorer preview, Office, Inkscape...) do not load SVG images
# from data URIs, so <image href="data:image/svg+xml;base64,..."> comes
# out blank there. A nested <svg> with the icon's own markup is vector
# data in the document itself, which every viewer renders. Raster icons
# (PNG/WebP/JPEG data URIs) stay as <image>: every viewer loads those.
# ---------------------------------------------------------------------------

# Presentation attributes of an icon's root <svg> that affect how its
# shapes draw. They are transferred onto the nested <svg> (or, for
# currentColor, resolved against the diagram ink passed by the caller).
_PRESENTATION_ATTRS = (
    "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
    "stroke-opacity", "fill-opacity", "opacity", "color",
    "stroke-dasharray", "stroke-miterlimit", "fill-rule", "clip-rule",
)

_ICON_STATS = {"inlined": 0, "raster": 0, "unparsable": 0, "counter": 0}


def _nested_svg_lines(raw, x, y, w, h, kind, color=None):
    """Nested-<svg> lines for one decoded SVG icon, or None if unusable.

    ``raw`` is the icon's SVG text. Its root ``<svg>`` tag supplies the
    viewBox (falling back to width/height, then 24x24) and the
    presentation attributes, which are carried onto the nested element so
    a Lucide icon (``stroke="currentColor"`` / ``fill="none"``) keeps its
    look and a brand mark keeps its own colours. Element ids inside the
    icon are prefixed with a per-instance uid: the same icon can appear
    several times in one diagram (e.g. the server pictogram in the NTP
    diagram), and duplicate ids would be invalid and could cross-wire
    ``url(#...)`` references. Returns None when the text is not a
    well-formed ``<svg>...</svg>`` document.
    """
    raw = re.sub(r"^\s*<\?xml[^?]*\?>\s*", "", raw)
    raw = re.sub(r"^\s*<!DOCTYPE[^>]*>\s*", "", raw)
    # Some icon files carry a leading licence comment (Lucide from unpkg
    # starts with "<!-- @license lucide-static ... -->"); strip leading
    # comments so the document starts at the <svg> tag.
    raw = re.sub(r"^\s*(?:<!--.*?-->\s*)*", "", raw, flags=re.S)
    try:
        ET.fromstring(raw)
    except Exception:
        return None
    m = re.match(r"<svg\b([^>]*)>(.*)</svg>", raw, re.S)
    if not m:
        return None
    root_attrs, inner = m.groups()
    vb = re.search(r'viewBox\s*=\s*"([^"]+)"', root_attrs)
    if vb:
        viewbox = vb.group(1)
    else:
        wm = re.search(r'width\s*=\s*"([\d.]+)', root_attrs)
        hm = re.search(r'height\s*=\s*"([\d.]+)', root_attrs)
        viewbox = (
            f"0 0 {wm.group(1)} {hm.group(1)}" if wm and hm else "0 0 24 24"
        )
    carried = []
    for attr in _PRESENTATION_ATTRS:
        am = re.search(attr + r'\s*=\s*"([^"]*)"', root_attrs)
        if am:
            carried.append(f'{attr}="{esc_attr(am.group(1))}"')
    if (
        "currentColor" in raw
        and not any(a.startswith("color=") for a in carried)
        and color
    ):
        carried.append(f'color="{esc_attr(color)}"')
    _ICON_STATS["counter"] += 1
    uid = f"ic{_ICON_STATS['counter']}"
    inner = re.sub(r'\bid="([^"]*)"', lambda mm: f'id="{uid}_{mm.group(1)}"', inner)
    inner = re.sub(
        r"url\(#([^)]+)\)", lambda mm: f"url(#{uid}_{mm.group(1)})", inner
    )
    inner = re.sub(
        r'(xlink:href|href)="#([^"]*)"',
        lambda mm: f'{mm.group(1)}="#{uid}_{mm.group(2)}"',
        inner,
    )
    attrs = (
        f'x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
        f'viewBox="{esc_attr(viewbox)}" preserveAspectRatio="xMidYMid meet" '
        + (" ".join(carried) + " " if carried else "")
        + f'data-kind="{kind}"'
    )
    return [f"<svg {attrs}>", inner.strip(), "</svg>"]


def _icon_markup(src, x, y, w, h, kind, color=None):
    """(lines, status) for one icon.

    status is ``"inlined"`` (nested <svg> lines returned), ``"raster"``
    (a raster data URI: the caller keeps it as <image>) or
    ``"unparsable"`` (not a data URI, or an SVG that cannot be parsed:
    the caller keeps it as <image> instead of dropping it).
    """
    m = re.match(r"data:image/([^;,]+)(?:;charset=[^;,]+)?(;base64)?,(.*)$", src, re.S)
    if not m:
        return None, "unparsable"
    mime, is_b64, data = m.groups()
    if mime != "svg+xml":
        return None, "raster"
    try:
        raw = (
            base64.b64decode(data).decode("utf-8")
            if is_b64
            else unquote(data)
        )
    except Exception:
        return None, "unparsable"
    lines = _nested_svg_lines(raw, x, y, w, h, kind, color)
    return (lines, "inlined") if lines is not None else (None, "unparsable")


def emit_icon(add, src, x, y, w, h, kind, color=None):
    """Emit one icon: nested <svg> for SVG data URIs, <image> otherwise.

    Raster icons and SVG icons that cannot be parsed stay as <image>
    data URIs, so no icon is ever dropped silently.
    """
    lines, status = _icon_markup(src, x, y, w, h, kind, color)
    _ICON_STATS[status] += 1
    if lines is None:
        add(
            f'<image href="{esc_attr(src)}" '
            f'xlink:href="{esc_attr(src)}" '
            f'x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
            f'preserveAspectRatio="xMidYMid meet" data-kind="{kind}"/>'
        )
    else:
        for line in lines:
            add(line)


def group_style(classes, pal):
    """(stroke, stroke_w, dash, fill, fill_op, label, radius, icon, lx, ly).

    lx/ly are the label box's top-left offset inside the group.
    """
    stroke, sw, dash = pal["rule-2"], 1.5, None
    fill, fill_op = None, 1.0
    label, radius, icon = pal["neutral"], 10, 14
    lx, ly = 12, 12
    if "ga" in classes:
        stroke, fill, fill_op = pal["g1"], pal["g1-tint"], pal["g1-tint-op"]
        label = pal["g1-ink"]
    if "ga-nested" in classes:
        stroke, dash, fill = pal["g1-soft"], "4 5", None
        label = pal["g1-ink"]
    if "gb" in classes:
        stroke = pal["accent-soft"]
        fill, fill_op = pal["accent-tint"], pal["accent-tint-op"]
        label = pal["accent"]
    if "aws" in classes:
        stroke, radius, icon = pal["ink"], 0, 30
        lx, ly = -1.5, -1.5
        label = pal["ink"]
        if "az" in classes:
            lx, ly = 12, 8
        if "region" in classes or "az" in classes:
            stroke, dash = "#00a4a6", "6 4"
        if "vpc" in classes:
            stroke = "#8c4fff"
        if "private" in classes:
            stroke = "#00a4a6"
        if "public" in classes:
            stroke = "#7aa116"
    if "gcp" in classes:
        stroke, radius, icon = "#4285f4", 6, 20
        label = pal["ink"]
        if "region" in classes:
            stroke, fill, fill_op = pal["rule-2"], pal["paper-2"], 1.0
        if "vpc" in classes:
            stroke, dash = pal["ink-2"], "6 4"
        if "subnet" in classes:
            stroke, sw, dash = pal["neutral"], 1, "4 4"
        if "zone" in classes:
            stroke = "#34a853"
    if "azure" in classes:
        stroke, radius, icon = "#0078d4", 6, 20
        label = pal["ink"]
        if "rg" in classes:
            stroke, dash = "#0096d7", "6 4"
        if "vnet" in classes or "subnet" in classes:
            stroke = "#a4cbfb"
        if "zone" in classes:
            stroke = "#ffd965"
    return stroke, sw, dash, fill, fill_op, label, radius, icon, lx, ly


def edge_style(classes, pal):
    """(stroke, stroke_w, dash) for an edge path's classes."""
    if "aws" in classes:
        stroke, sw = pal["ink"], 1.6
    elif "e" in classes:
        stroke, sw = pal["accent"], 1.6
    else:
        stroke, sw = pal["neutral"], 1.4
    dash = "4 5" if "dash" in classes else None
    return stroke, sw, dash


def build_palette(tokens):
    """Token name -> (hex, alpha); missing tokens fall back to template values."""
    defaults = {
        "--color-paper": "oklch(98.5% 0.004 250)",
        "--color-paper-2": "oklch(96.5% 0.005 252)",
        "--color-rule": "oklch(93% 0.007 255)",
        "--color-rule-2": "oklch(83% 0.011 255)",
        "--color-muted": "oklch(56% 0.013 255)",
        "--color-neutral": "oklch(46% 0.015 255)",
        "--color-ink-2": "oklch(34% 0.018 257)",
        "--color-ink": "oklch(24% 0.020 258)",
        "--color-accent": "oklch(58% 0.20 256)",
        "--color-graphite": "oklch(24% 0.018 260)",
        "--color-g1": "oklch(68% 0.15 55)",
        "--color-g1-soft": "oklch(78% 0.12 55)",
        "--color-g1-ink": "oklch(52% 0.14 50)",
        "--color-g1-tint": "oklch(96.5% 0.015 60 / .5)",
        "--color-accent-soft": "oklch(58% 0.20 256 / .45)",
        "--color-accent-tint": "oklch(97% 0.012 256 / .5)",
        "--color-layer": "oklch(52% 0.13 200)",
    }
    pal = {}
    for name, default in defaults.items():
        pal[name[len("--color-"):].replace("-", "_")] = parse_color(
            tokens.get(name, default)
        )
    # split (hex, alpha) pairs into separate keys for convenience, and
    # expose every key under both spellings (``g1-tint`` and ``g1_tint``)
    # so callers can use whichever reads better.
    flat = {}
    for key, (hexv, alpha) in pal.items():
        flat[key] = hexv
        flat[key + "-op"] = alpha
    for key in list(flat):
        flat[key.replace("_", "-")] = flat[key]
    return flat


def convert(html_text, source_name):
    _ICON_STATS.update({"inlined": 0, "raster": 0, "unparsable": 0, "counter": 0})
    if "%%" in html_text:
        bad = sorted(set(re.findall(r"%%[A-Za-z0-9_]+%%", html_text)))[:5]
        raise ValueError(
            "unresolved %%...%% tokens in input "
            + (f"({', '.join(bad)})" if bad else "(see file)")
            + ": run scripts/build.py first"
        )
    parser = DiagramParser()
    parser.feed(html_text)
    parser.close()

    if parser.canvas is None:
        # Fall back to the .canvas CSS size from the <style> block.
        m = re.search(
            r"\.canvas\s*\{[^}]*?width:\s*([\d.]+)px;\s*height:\s*([\d.]+)px;",
            parser.style_text,
            re.S,
        )
        if m:
            parser.canvas = (float(m.group(1)), float(m.group(2)))
    if parser.canvas is None:
        raise ValueError("no canvas found: no svg.edges viewBox and no .canvas size")
    if not parser.nodes and not parser.layers:
        raise ValueError("no nodes or layer bars found in the canvas")

    width, height = parser.canvas
    tokens = extract_root_tokens(parser.style_text)
    pal = build_palette(tokens)
    stratum_left = 24.0
    m = re.search(r"\.stratum\s*\{[^}]*?left:\s*([\d.]+)px;", parser.style_text, re.S)
    if m:
        stratum_left = float(m.group(1))

    out = []
    add = out.append
    add('<?xml version="1.0" encoding="UTF-8"?>')
    add(f"<!-- Generated by scripts/to_svg.py from {esc_attr(source_name)} — light theme; fonts not embedded -->")
    add(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{_num(width)}" height="{_num(height)}" '
        f'viewBox="0 0 {_num(width)} {_num(height)}">'
    )
    if parser.title.strip():
        add(f"<title>{escape(parser.title.strip())}</title>")
    add("<defs>")
    add(
        f'<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<path d="M24 0 H0 V24" fill="none" stroke="{pal["rule"]}" stroke-width="1"/>'
        f"</pattern>"
    )
    # One marker per (kind, colour) actually used by the edges.
    markers = {}
    for e in parser.edges:
        stroke, _, _ = edge_style(e["cls"], pal)
        for ref in (e["marker_start"], e["marker_end"]):
            if not ref:
                continue
            kind = "open" if "open" in ref else "ar"
            markers[(kind, stroke)] = True
    for (kind, stroke) in sorted(markers):
        mid = f"{kind}-{stroke[1:]}"
        if kind == "ar":
            add(
                f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" '
                f'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
                f'<path d="M0 0 L10 5 L0 10 z" fill="{stroke}"/></marker>'
            )
        else:
            add(
                f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" '
                f'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
                f'<path d="M1 1 L9 5 L1 9" fill="none" stroke="{stroke}" '
                f'stroke-width="1.5"/></marker>'
            )
    add("</defs>")
    add(f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" fill="{pal["paper"]}"/>')
    add(
        f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" fill="url(#grid)"/>'
    )

    # -- groups ------------------------------------------------------------
    for g in parser.groups:
        st = g["style"]
        x, y = st.get("left", 0), st.get("top", 0)
        w, h = st.get("width", 0), st.get("height", 0)
        stroke, sw, dash, fill, fill_op, label_col, radius, icon, lx, ly = (
            group_style(g["classes"], pal)
        )
        attrs = (
            f'x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
            f'rx="{radius}" fill="{fill or "none"}" '
            + (f'fill-opacity="{_num(fill_op)}" ' if fill and fill_op < 1 else "")
            + f'stroke="{stroke}" stroke-width="{_num(sw)}" '
            + (f'stroke-dasharray="{dash}" ' if dash else "")
            + 'data-kind="group"'
        )
        add(f"<rect {attrs}/>")
        label = (g["label"] or "").strip()
        img_src = _pick_light_img(g["label_imgs"]) if g["label_imgs"] else ""
        tx = x + lx + (icon + 6 if img_src else 0)
        ty = y + ly + icon / 2 + 4
        if img_src:
            emit_icon(
                add, img_src, x + lx, y + ly, icon, icon,
                "group-label-icon", pal["ink"],
            )
        if label:
            add(
                f'<text x="{_num(tx)}" y="{_num(ty)}" font-family="{esc_attr(DISPLAY)}" '
                f'font-size="12" font-weight="600" fill="{label_col}" '
                f'data-kind="group-label">{escape(label)}</text>'
            )

    # -- stratum labels (NTP) ----------------------------------------------
    for s in parser.strata:
        text = (s["text"] or "").strip()
        if not text:
            continue
        add(
            f'<text x="{_num(stratum_left)}" y="{_num(s["style"].get("top", 0) + 11)}" '
            f'font-family="{esc_attr(MONO)}" font-size="11" '
            f'letter-spacing="0.4" fill="{pal["muted"]}" data-kind="stratum">'
            f"{esc_attr(text)}</text>"
        )

    # -- layer bars (Windows) ----------------------------------------------
    for layer in parser.layers:
        st = layer["style"]
        x, y = st.get("left", 0), st.get("top", 0)
        w, h = st.get("width", 0), st.get("height", 0)
        add(
            f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
            f'rx="10" fill="{pal["layer"]}" data-kind="layer"/>'
        )
        img_src = _pick_light_img(layer["imgs"]) if layer["imgs"] else ""
        if img_src:
            px, py = x + 20, y + (h - 40) / 2
            add(
                f'<rect x="{_num(px)}" y="{_num(py)}" width="40" height="40" rx="8" '
                f'fill="#ffffff" data-kind="layer-plate"/>'
            )
            emit_icon(
                add, img_src, px + 7, py + 7, 26, 26, "layer-icon", pal["ink"]
            )
        lname = (layer["lname"] or "").strip()
        if lname:
            add(
                f'<text x="{_num(x + w / 2)}" y="{_num(y + h / 2 + 5)}" '
                f'text-anchor="middle" font-family="{esc_attr(DISPLAY)}" '
                f'font-size="15" font-weight="600" fill="#ffffff" data-kind="layer-label">'
                f"{esc_attr(lname)}</text>"
            )

    # -- edges ---------------------------------------------------------------
    def marker_ref(ref, stroke):
        if not ref:
            return ""
        kind = "open" if "open" in ref else "ar"
        return f'url(#{kind}-{stroke[1:]})'

    for e in parser.edges:
        stroke, sw, dash = edge_style(e["cls"], pal)
        attrs = (
            f'd="{esc_attr(e["d"])}" fill="none" stroke="{stroke}" '
            f'stroke-width="{_num(sw)}" '
            + (f'stroke-dasharray="{dash}" ' if dash else "")
            + (f'marker-start="{marker_ref(e["marker_start"], stroke)}" '
               if e["marker_start"] else "")
            + (f'marker-end="{marker_ref(e["marker_end"], stroke)}" '
               if e["marker_end"] else "")
            + 'data-kind="edge"'
        )
        add(f"<path {attrs}/>")
    for t in parser.edge_texts:
        text = (t["text"] or "").strip()
        if not text:
            continue
        if "div-label" in t["cls"]:
            add(
                f'<text x="{_num(t["x"])}" y="{_num(t["y"])}" '
                f'text-anchor="{t["anchor"]}" font-family="{esc_attr(MONO)}" '
                f'font-size="10" letter-spacing="0.8" fill="{pal["muted"]}" '
                f'data-kind="edge-label">{escape(text)}</text>'
            )
        else:
            fill = pal["accent"] if "a" in t["cls"] else pal["neutral"]
            add(
                f'<text x="{_num(t["x"])}" y="{_num(t["y"])}" '
                f'text-anchor="{t["anchor"]}" font-family="{esc_attr(MONO)}" '
                f'font-size="10.5" letter-spacing="0.4" fill="{fill}" '
                f'stroke="{pal["paper"]}" stroke-width="4" paint-order="stroke" '
                f'stroke-linejoin="round" data-kind="edge-label">{escape(text)}</text>'
            )

    # -- nodes ---------------------------------------------------------------
    for node in parser.nodes:
        st = node["style"]
        left, top = st.get("left", 0), st.get("top", 0)
        width = st.get("width", 132)
        cx = left + width / 2
        tile_cls = node["tile_classes"]
        img_src = _pick_light_img(node["imgs"]) if node["imgs"] else ""
        if "bare" in tile_cls:
            img_size = 44 if "res" in tile_cls else 60
            ix, iy = cx - img_size / 2, top + (60 - img_size) / 2
        else:
            fill = pal["graphite"] if "dark" in tile_cls else "#ffffff"
            add(
                f'<rect x="{_num(cx - 30)}" y="{_num(top)}" width="60" height="60" '
                f'rx="12" fill="{fill}" stroke="{pal["rule-2"]}" stroke-width="1" '
                f'data-kind="node-tile"/>'
            )
            img_size = 44 if "wide" in tile_cls else 34
            ix, iy = cx - img_size / 2, top + (60 - img_size) / 2
        if img_src:
            emit_icon(
                add, img_src, ix, iy, img_size, img_size, "node-icon", pal["ink"]
            )
        name_lines = _text_lines(node["name"])
        y = top + 79
        for line in name_lines:
            if line:
                add(
                    f'<text x="{_num(cx)}" y="{_num(y)}" text-anchor="middle" '
                    f'font-family="{esc_attr(DISPLAY)}" font-size="13" '
                    f'font-weight="600" fill="{pal["ink"]}" stroke="{pal["paper"]}" '
                    f'stroke-width="3" paint-order="stroke" stroke-linejoin="round" '
                    f'data-kind="node-name">{escape(line)}</text>'
                )
            y += 15
        role_lines = _text_lines(node["role"])
        y = top + 94
        for line in role_lines:
            if line:
                add(
                    f'<text x="{_num(cx)}" y="{_num(y)}" text-anchor="middle" '
                    f'font-family="{esc_attr(MONO)}" font-size="9.5" '
                    f'letter-spacing="0.4" fill="{pal["muted"]}" stroke="{pal["paper"]}" '
                    f'stroke-width="3" paint-order="stroke" stroke-linejoin="round" '
                    f'data-kind="node-role">{escape(line)}</text>'
                )
            y += 12

    add("</svg>")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Convert a built diagram-for-muse HTML file to standalone SVG."
    )
    ap.add_argument("input", help="built HTML from scripts/build.py")
    ap.add_argument("output", help="SVG file to write")
    ap.add_argument(
        "--dark",
        action="store_true",
        help="not supported yet: the converter only emits the light theme",
    )
    args = ap.parse_args(argv)
    if args.dark:
        ap.error("--dark is not supported yet: to_svg.py only emits the light theme")
    try:
        with open(args.input, encoding="utf-8") as fh:
            html_text = fh.read()
    except OSError as exc:
        print(f"to_svg.py: cannot read {args.input}: {exc}", file=sys.stderr)
        return 2
    try:
        svg = convert(html_text, args.input)
    except ValueError as exc:
        print(f"to_svg.py: {exc}", file=sys.stderr)
        return 1
    try:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(svg)
    except OSError as exc:
        print(f"to_svg.py: cannot write {args.output}: {exc}", file=sys.stderr)
        return 2
    print(f"built {args.output} ({len(svg.encode('utf-8'))} bytes)")
    print(
        f"icons: {_ICON_STATS['inlined']} inlined as nested SVG, "
        f"{_ICON_STATS['raster']} raster <image>, "
        f"{_ICON_STATS['unparsable']} unparsable kept as <image>"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
