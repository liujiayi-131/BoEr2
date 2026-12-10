#!/usr/bin/env python3
"""Render a graphical abstract (JSON) to (a) a layered editable SVG and (b) PDF + PNG.

Usage:
    python3 render_abstract.py --spec abstract.json --out figure.svg \
        [--pdf figure.pdf] [--png figure.png] [--report render_report.json]

Design:
  * panels are laid out on a grid, each carrying a role badge (question/method/result/
    conclusion), a title and a keypoint — the on-figure content, while caption-only info
    stays in spec.caption;
  * core results are mapped to visual channels: color / brightness (fill) and length / area
    (glyph size), each declared in data_encoding with a field + unit + min/max + palette;
  * a colorbar / size legend is drawn below the panels so legend, scale and units match the
    original data; viridis (colorblind- and grayscale-printable) is the default color palette;
  * the SVG is hand-written and layered (<g> per layer, editable <text>); PDF/PNG are produced
    by matplotlib from the same layout (no cairosvg/Inkscape).
"""
import argparse
import json
import math
import os
import sys
from html import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.cm as cm  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.colors import to_hex  # noqa: E402
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402

_CJK = ["Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Serif CJK JP", "Droid Sans Fallback",
        "WenQuanYi Zen Hei", "SimHei", "Microsoft YaHei", "Source Han Sans SC"]
_avail = {f.name for f in fm.fontManager.ttflist}
for _f in _CJK:
    if _f in _avail:
        matplotlib.rcParams["font.family"] = _f
        break
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["svg.fonttype"] = "none"

ROLE = {"question": ("问题", "#6C5CE7"), "method": ("方法", "#0984E3"),
        "result": ("结果", "#D63031"), "conclusion": ("结论", "#00B894")}
REL_MARKERS = {"arrow": "arrow", "inhibit": "bar", "contain": "diamond", "causal": "arrow"}
REL_DASH = {"causal": "6,3"}


def _colormap_hex(palette, t):
    t = max(0.0, min(1.0, t))
    name = palette or "viridis"
    try:
        cmap = matplotlib.colormaps.get_cmap(name)
    except Exception:
        cmap = cm.get_cmap(name)
    return to_hex(cmap(t))


def escape_text(t):
    return escape(str(t), quote=False)


def _resolve(e, data_encoding):
    enc = e.get("encoding") or {}
    for de in data_encoding:
        if de.get("field") == enc.get("field"):
            return de, enc.get("value")
    return None, None


def entity_fill(e, data_encoding, legend):
    de, value = _resolve(e, data_encoding)
    if de and value is not None and de.get("channel") in ("color", "brightness"):
        mn, mx = de.get("min", 0), de.get("max", 1)
        t = (value - mn) / (mx - mn) if mx > mn else 0.5
        if de.get("channel") == "color":
            return _colormap_hex(de.get("palette", "viridis"), t)
        g = 0.92 - 0.78 * max(0.0, min(1.0, t))
        return to_hex((g, g, g))
    cat = e.get("category") or e.get("entity_type")
    return (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"


def _base_size(label, shape):
    chars = len(label or "")
    w = max(44, chars * 7.0 + 26)
    h = 36.0
    if shape == "circle":
        h = w
    if shape in ("diamond", "hexagon"):
        w *= 1.4
    return w, h


def entity_size(e, data_encoding):
    w, h = _base_size(e.get("label", ""), e.get("shape", "rounded"))
    de, value = _resolve(e, data_encoding)
    if de and value is not None and de.get("channel") == "area":
        mn, mx = de.get("min", 0), de.get("max", 1)
        t = (value - mn) / (mx - mn) if mx > mn else 0.5
        factor = 0.55 + 0.85 * max(0.0, min(1.0, t))
        s = math.sqrt(factor)
        return w * s, h * s
    return w, h


def _bar_factor(e, data_encoding):
    """length channel -> bar height factor + (value, unit), so bars grow from a baseline."""
    de, value = _resolve(e, data_encoding)
    if de and value is not None and de.get("channel") == "length":
        mn, mx = de.get("min", 0), de.get("max", 1)
        t = (value - mn) / (mx - mn) if mx > mn else 0.5
        return 0.55 + 0.85 * max(0.0, min(1.0, t)), value, de.get("unit", "")
    return None, None, ""


def _value_str(e, data_encoding):
    de, value = _resolve(e, data_encoding)
    if de and value is not None:
        return "%g %s" % (value, de.get("unit", ""))
    return ""


def layout(spec, entities):
    panels = spec.get("panels", [])
    grid = (spec.get("canvas") or {}).get("grid")
    n = len(panels) or 1
    cols = 2 if n >= 2 else 1
    rows = int(math.ceil(n / cols))
    if grid and len(grid) == 2 and grid[0] > 0 and grid[1] > 0:
        cols, rows = int(grid[0]), int(grid[1])
    cell_w, cell_h = 340.0, 210.0
    margin, gap = 24.0, 14.0
    nat_w = margin * 2 + cols * cell_w + (cols - 1) * gap
    panel_grid_h = margin * 2 + rows * cell_h + (rows - 1) * gap
    header_h = 52.0
    positions, panel_boxes = {}, []
    for i, p in enumerate(panels):
        col, row = i % cols, i // cols
        px = margin + col * (cell_w + gap)
        py = margin + row * (cell_h + gap)
        panel_boxes.append({"id": p["id"], "title": p.get("title", ""), "role": p.get("role", ""),
                            "keypoint": p.get("keypoint", ""), "x": px, "y": py,
                            "w": cell_w, "h": cell_h})
        ents = [e for e in entities if e.get("panel") == p["id"]]
        ex, ey = px + 14.0, py + header_h + 8.0
        row_h = 0.0
        for e in ents:
            w, h = entity_size(e, spec.get("data_encoding", []))
            if ex + w > px + cell_w - 12 and ex > px + 14:
                ex = px + 14.0
                ey += row_h + 12.0
                row_h = 0.0
            positions[e["id"]] = (ex, ey, w, h)
            ex += w + 14.0
            row_h = max(row_h, h)
    return positions, nat_w, panel_grid_h, panel_boxes, cols, rows


def edge_endpoints(u, v, positions):
    x1, y1, w1, h1 = positions[u]
    x2, y2, w2, h2 = positions[v]
    cx1, cy1 = x1 + w1 / 2, y1 + h1 / 2
    cx2, cy2 = x2 + w2 / 2, y2 + h2 / 2
    dx, dy = cx2 - cx1, cy2 - cy1
    if abs(dx) >= abs(dy):
        if dx >= 0:
            return x1 + w1, cy1, x2, cy2
        return x1, cy1, x2 + w2, cy2
    if dy >= 0:
        return cx1, y1 + h1, cx2, y2
    return cx1, y1, cx2, y2 + h2


def _shape_svg(shape, cx, cy, w, h, fill, stroke):
    rx, ry = w / 2, h / 2
    if shape == "circle":
        return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx, cy, rx, ry, fill, stroke))
    if shape == "ellipse":
        return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx, cy, rx * 1.1, ry * 0.72, fill, stroke))
    if shape == "parallelogram":
        s = 9.0
        pts = "%g,%g %g,%g %g,%g %g,%g" % (cx - rx + s, cy - ry, cx + rx + s, cy - ry,
                                           cx + rx - s, cy + ry, cx - rx - s, cy + ry)
        return '<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.2"/>' % (pts, fill, stroke)
    if shape == "diamond":
        pts = "%g,%g %g,%g %g,%g %g,%g" % (cx, cy - ry, cx + rx, cy, cx, cy + ry, cx - rx, cy)
        return '<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.2"/>' % (pts, fill, stroke)
    if shape == "hexagon":
        pts = " ".join("%g,%g" % p for p in [(cx + rx, cy), (cx + rx / 2, cy + ry), (cx - rx / 2, cy + ry),
                                              (cx - rx, cy), (cx - rx / 2, cy - ry), (cx + rx / 2, cy - ry)])
        return '<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.2"/>' % (pts, fill, stroke)
    if shape == "rect":
        return ('<rect x="%g" y="%g" width="%g" height="%g" rx="2" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx - rx, cy - ry, w, h, fill, stroke))
    return ('<rect x="%g" y="%g" width="%g" height="%g" rx="10" fill="%s" stroke="%s" stroke-width="1.2"/>'
            % (cx - rx, cy - ry, w, h, fill, stroke))


def _shape_mp(shape, cx, cy, w, h, fill):
    if shape == "circle":
        return Ellipse((cx, cy), w, w, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "ellipse":
        return Ellipse((cx, cy), w * 1.1, h * 0.72, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "parallelogram":
        s = 9.0
        return Polygon([(cx - w / 2 + s, cy - h / 2), (cx + w / 2 + s, cy - h / 2),
                        (cx + w / 2 - s, cy + h / 2), (cx - w / 2 - s, cy + h / 2)],
                       closed=True, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "diamond":
        return Polygon([(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)],
                       closed=True, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "hexagon":
        return Polygon([(cx + w / 2, cy), (cx + w / 4, cy + h / 2), (cx - w / 4, cy + h / 2),
                        (cx - w / 2, cy), (cx - w / 4, cy - h / 2), (cx + w / 4, cy - h / 2)],
                       closed=True, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "rect":
        return FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=2",
                              facecolor=fill, edgecolor="#333", lw=1.2)
    return FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=10",
                          facecolor=fill, edgecolor="#333", lw=1.2)


def build_svg(spec, positions, canvas_w, canvas_h, entities, relations, panel_boxes,
              legend, font, data_legend_top, scale_bar=None):
    markers = (
        '<defs>\n'
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker>\n'
        '<marker id="bar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
        'orient="auto"><path d="M1,1 L1,9" stroke="#333" stroke-width="2.5"/></marker>\n'
        '<marker id="diamond" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="8" markerHeight="8" '
        'orient="auto"><path d="M0,5 L5,0 L10,5 L5,10 z" fill="#fff" stroke="#333"/></marker>\n'
        '</defs>\n')
    panel_parts = []
    for pi, pb in enumerate(panel_boxes):
        role_label, role_color = ROLE.get(pb["role"], ("", "#999"))
        panel_parts.append('<rect x="%g" y="%g" width="%g" height="%g" fill="#FFFFFF" '
                           'stroke="#B0B6BF" stroke-width="1.2" rx="8"/>' % (pb["x"], pb["y"], pb["w"], pb["h"]))
        panel_parts.append('<circle cx="%g" cy="%g" r="9" fill="#555"/>'
                           '<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="9" '
                           'fill="#fff">%d</text>'
                           % (pb["x"] + pb["w"] - 16, pb["y"] + 16, pb["x"] + pb["w"] - 16,
                              pb["y"] + 19, font, pi + 1))
        panel_parts.append('<rect x="%g" y="%g" width="%g" height="18" rx="4" fill="%s"/>'
                           % (pb["x"] + 10, pb["y"] + 8, len(role_label) * 12 + 14, role_color))
        panel_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#fff">%s</text>'
                           % (pb["x"] + 17, pb["y"] + 22, font, role_label))
        panel_parts.append('<text x="%g" y="%g" font-family="%s" font-size="13" font-weight="bold" '
                           'fill="#111">%s</text>' % (pb["x"] + 10 + len(role_label) * 12 + 26,
                                                      pb["y"] + 22, font, escape_text(pb["title"])))
        panel_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#444">%s</text>'
                           % (pb["x"] + 10, pb["y"] + 42, font, escape_text(pb["keypoint"])))
    edge_parts = []
    for r in relations:
        u, v = r["from"], r["to"]
        if u not in positions or v not in positions:
            continue
        sx, sy, tx, ty = edge_endpoints(u, v, positions)
        rt = (r.get("type") or "arrow").lower()
        m_end = REL_MARKERS.get(rt, "arrow")
        dash = REL_DASH.get(rt)
        attrs = 'x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6"' % (sx, sy, tx, ty)
        if dash:
            attrs += ' stroke-dasharray="%s"' % dash
        attrs += ' marker-end="url(#%s)"' % m_end
        edge_parts.append('<line %s/>' % attrs)
        if r.get("label"):
            mx, my = (sx + tx) / 2, (sy + ty) / 2 - 5
            edge_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="9" '
                              'fill="#333">%s</text>' % (mx, my, font, escape_text(r["label"])))
    node_parts, label_parts = [], []
    for e in entities:
        if e["id"] not in positions:
            continue
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        fill = entity_fill(e, spec.get("data_encoding", []), legend)
        shape = e.get("shape", "rounded")
        bf, bval, bunit = _bar_factor(e, spec.get("data_encoding", []))
        if bf is not None:
            bar_h = h * bf
            node_parts.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s" '
                              'stroke="#333" stroke-width="1.2"/>' % (x, y + h - bar_h, w, bar_h, fill))
            label_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" '
                               'font-size="8.5" fill="#111" font-weight="bold">%g %s</text>'
                               % (cx, y + h - bar_h - 5, font, bval, bunit))
            label_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" '
                               'font-size="8" fill="#111">%s</text>'
                               % (cx, y + h + 10, font, escape_text(e.get("label", ""))))
        else:
            node_parts.append(_shape_svg(shape, cx, cy, w, h, fill, "#333333"))
            label_parts.append('<text x="%g" y="%g" text-anchor="middle" dominant-baseline="middle" '
                               'font-family="%s" font-size="9" fill="#111">%s</text>'
                               % (cx, cy + 1, font, escape_text(e.get("label", ""))))
            vs = _value_str(e, spec.get("data_encoding", []))
            if vs:
                label_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" '
                                   'font-size="8" fill="#333" font-weight="bold">%s</text>'
                                   % (cx, cy + h / 2 + 10, font, vs))
    legend_parts = ['<g id="legend">']
    lx, ly = 30.0, data_legend_top + 8.0
    for it in spec.get("legend", {}).get("items", []):
        legend_parts.append('<g transform="translate(%g,%g)"><rect x="0" y="-7" width="14" height="14" '
                            'rx="3" fill="%s" stroke="#333" stroke-width="1"/><text x="20" y="5" '
                            'font-family="%s" font-size="10" fill="#111">%s</text></g>'
                            % (lx, ly, it.get("color", "#4F81BD"), font, escape_text(it.get("label", ""))))
        lx += 14 + len(it.get("label", "")) * 5.4 + 26
    legend_parts.append('</g>')
    # data legend: colorbar for color/brightness, size reference for length/area
    dl_parts = ['<g id="data-legend">']
    dlx, dly = 30.0, data_legend_top + 32.0
    for de in spec.get("data_encoding", []):
        ch = de.get("channel")
        field, unit = de.get("field", ""), de.get("unit", "")
        mn, mx = de.get("min", 0), de.get("max", 1)
        if ch in ("color", "brightness"):
            dl_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#333">%s (%s)</text>'
                            % (dlx, dly - 10, font, escape_text(field), escape_text(unit)))
            nseg, segw = 24, 5.0
            for i in range(nseg):
                t = i / (nseg - 1)
                c = _colormap_hex(de.get("palette", "viridis"), t) if ch == "color" \
                    else to_hex(((0.92 - 0.78 * t),) * 3)
                dl_parts.append('<rect x="%g" y="%g" width="%g" height="9" fill="%s"/>'
                                % (dlx + i * segw, dly, segw + 0.3, c))
            bar_w = nseg * segw
            dl_parts.append('<text x="%g" y="%g" font-family="%s" font-size="8" fill="#333">%g</text>'
                            % (dlx, dly + 20, font, mn))
            dl_parts.append('<text x="%g" y="%g" font-family="%s" font-size="8" fill="#333">%g</text>'
                            % (dlx + bar_w - 16, dly + 20, font, mx))
            dlx += bar_w + 40
        elif ch in ("length", "area"):
            dl_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#333">%s (%s)</text>'
                            % (dlx, dly - 10, font, escape_text(field), escape_text(unit)))
            for frac, lab in ((0.15, "小"), (0.55, "中"), (1.0, "大")):
                f = 0.45 + 1.55 * frac
                r = 6 + 8 * frac
                if ch == "length":
                    dl_parts.append('<rect x="%g" y="%g" width="%g" height="8" fill="#888"/>'
                                    % (dlx, dly, 10 + 26 * frac))
                else:
                    dl_parts.append('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="#888"/>'
                                    % (dlx + 10 + 18 * frac, dly + 6, r * 0.7, r * 0.7))
                dl_parts.append('<text x="%g" y="%g" font-family="%s" font-size="8" fill="#333">%s</text>'
                                % (dlx + 4, dly + 24, font, lab))
                dlx += 44
            dlx += 30
    dl_parts.append('</g>')
    scale_parts = []
    if scale_bar:
        px = float(scale_bar.get("px", 120))
        val, unit = scale_bar.get("value", ""), scale_bar.get("unit", "")
        sx = canvas_w - px - 24
        sy = data_legend_top - 24
        scale_parts.append('<g id="scale-bar">')
        scale_parts.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#111" stroke-width="1.4"/>'
                           % (sx, sy, sx + px, sy))
        scale_parts.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#111" stroke-width="1.4"/>'
                           % (sx, sy - 4, sx, sy + 4))
        scale_parts.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#111" stroke-width="1.4"/>'
                           % (sx + px, sy - 4, sx + px, sy + 4))
        scale_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="9" '
                           'fill="#111">%s %s</text>' % (sx + px / 2, sy - 6, font, val, unit))
        scale_parts.append('</g>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g" '
            'font-family="%s">\n' % (canvas_w, canvas_h, canvas_w, canvas_h, font)
            + markers
            + '<g id="panels">\n' + "\n".join(panel_parts) + "\n</g>\n"
            + '<g id="edges">\n' + "\n".join(edge_parts) + "\n</g>\n"
            + '<g id="nodes">\n' + "\n".join(node_parts) + "\n</g>\n"
            + '<g id="labels">\n' + "\n".join(label_parts) + "\n</g>\n"
            + "\n".join(legend_parts) + "\n"
            + "\n".join(dl_parts) + "\n"
            + "\n".join(scale_parts) + "\n</svg>\n")


def draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, panel_boxes,
                    legend, out_pdf, out_png, dpi, data_legend_top, scale_bar=None):
    fig = plt.figure(figsize=(canvas_w / 96, canvas_h / 96))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(canvas_h, 0)
    ax.axis("off")
    for pi, pb in enumerate(panel_boxes):
        role_label, role_color = ROLE.get(pb["role"], ("", "#999"))
        ax.add_patch(Rectangle((pb["x"], pb["y"]), pb["w"], pb["h"], facecolor="#FFFFFF",
                               edgecolor="#B0B6BF", lw=1.2))
        ax.add_patch(Circle((pb["x"] + pb["w"] - 16, pb["y"] + 16), 9, facecolor="#555"))
        ax.text(pb["x"] + pb["w"] - 16, pb["y"] + 19, str(pi + 1), ha="center", va="center",
                fontsize=8, color="#fff")
        ax.add_patch(Rectangle((pb["x"] + 10, pb["y"] + 8), len(role_label) * 12 + 14, 18,
                               facecolor=role_color))
        ax.text(pb["x"] + 17, pb["y"] + 20, role_label, ha="left", va="center", fontsize=9, color="#fff")
        ax.text(pb["x"] + 10 + len(role_label) * 12 + 26, pb["y"] + 20, pb["title"],
                ha="left", va="center", fontsize=12, color="#111", fontweight="bold")
        ax.text(pb["x"] + 10, pb["y"] + 40, pb["keypoint"], ha="left", va="center", fontsize=9, color="#444")
    for r in relations:
        u, v = r["from"], r["to"]
        if u not in positions or v not in positions:
            continue
        sx, sy, tx, ty = edge_endpoints(u, v, positions)
        dx, dy = tx - sx, ty - sy
        L = math.hypot(dx, dy) or 1
        p1 = (sx + dx / L * 20, sy + dy / L * 20)
        p2 = (tx - dx / L * 20, ty - dy / L * 20)
        rt = (r.get("type") or "arrow").lower()
        ls = (0, (5, 3)) if rt == "causal" else "-"
        if rt == "inhibit":
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6, linestyle=ls)
            ax.plot([p2[0], p2[0]], [p2[1] - 5, p2[1] + 5], color="#333", lw=2.2)
        elif rt == "contain":
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6, linestyle=ls)
            ax.add_patch(Polygon([(p2[0], p2[1] - 5), (p2[0] + 5, p2[1]), (p2[0], p2[1] + 5), (p2[0] - 5, p2[1])],
                                 closed=True, facecolor="#fff", edgecolor="#333", lw=1))
        else:
            ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", color="#333", lw=1.6,
                                         linestyle=ls, mutation_scale=12))
        if r.get("label"):
            ax.text((sx + tx) / 2, (sy + ty) / 2 - 6, r["label"], ha="center", va="center",
                    fontsize=8, color="#333")
    for e in entities:
        if e["id"] not in positions:
            continue
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        fill = entity_fill(e, spec.get("data_encoding", []), legend)
        shape = e.get("shape", "rounded")
        bf, bval, bunit = _bar_factor(e, spec.get("data_encoding", []))
        if bf is not None:
            bar_h = h * bf
            ax.add_patch(Rectangle((x, y + h - bar_h), w, bar_h, facecolor=fill, edgecolor="#333", lw=1.2))
            ax.text(cx, y + h - bar_h - 5, "%g %s" % (bval, bunit), ha="center", va="center",
                    fontsize=8, color="#111", fontweight="bold")
            ax.text(cx, y + h + 10, e.get("label", ""), ha="center", va="center", fontsize=8, color="#111")
        else:
            ax.add_patch(_shape_mp(shape, cx, cy, w, h, fill))
            ax.text(cx, cy, e.get("label", ""), ha="center", va="center", fontsize=8.5, color="#111")
            vs = _value_str(e, spec.get("data_encoding", []))
            if vs:
                ax.text(cx, cy + h / 2 + 10, vs, ha="center", va="center", fontsize=7.5, color="#333",
                        fontweight="bold")
    lx, ly = 30.0, data_legend_top + 8.0
    for it in spec.get("legend", {}).get("items", []):
        ax.add_patch(Rectangle((lx, ly - 7), 14, 14, facecolor=it.get("color", "#4F81BD"),
                               edgecolor="#333", lw=1))
        ax.text(lx + 20, ly, it.get("label", ""), ha="left", va="center", fontsize=8.5, color="#111")
        lx += 14 + len(it.get("label", "")) * 5.0 + 26
    dlx, dly = 30.0, data_legend_top + 32.0
    for de in spec.get("data_encoding", []):
        ch = de.get("channel")
        mn, mx = de.get("min", 0), de.get("max", 1)
        if ch in ("color", "brightness"):
            ax.text(dlx, dly - 8, "%s (%s)" % (de.get("field", ""), de.get("unit", "")),
                    ha="left", va="center", fontsize=9, color="#333")
            nseg, segw = 24, 5.0
            for i in range(nseg):
                t = i / (nseg - 1)
                c = _colormap_hex(de.get("palette", "viridis"), t) if ch == "color" else to_hex(((0.92 - 0.78 * t),) * 3)
                ax.add_patch(Rectangle((dlx + i * segw, dly), segw + 0.3, 9, facecolor=c, edgecolor="none"))
            bar_w = nseg * segw
            ax.text(dlx, dly + 18, "%g" % mn, ha="left", va="center", fontsize=8, color="#333")
            ax.text(dlx + bar_w - 14, dly + 18, "%g" % mx, ha="left", va="center", fontsize=8, color="#333")
            dlx += bar_w + 40
        elif ch in ("length", "area"):
            ax.text(dlx, dly - 8, "%s (%s)" % (de.get("field", ""), de.get("unit", "")),
                    ha="left", va="center", fontsize=9, color="#333")
            for frac, lab in ((0.15, "小"), (0.55, "中"), (1.0, "大")):
                r = 6 + 8 * frac
                if ch == "length":
                    ax.add_patch(Rectangle((dlx, dly), 10 + 26 * frac, 8, facecolor="#888"))
                else:
                    ax.add_patch(Ellipse((dlx + 10 + 18 * frac, dly + 6), r * 0.7, r * 0.7,
                                         facecolor="#888"))
                ax.text(dlx + 4, dly + 22, lab, ha="left", va="center", fontsize=8, color="#333")
                dlx += 44
            dlx += 30
    if scale_bar:
        px = float(scale_bar.get("px", 120))
        val, unit = scale_bar.get("value", ""), scale_bar.get("unit", "")
        sx = canvas_w - px - 24
        sy = data_legend_top - 24
        ax.plot([sx, sx + px], [sy, sy], color="#111", lw=1.4)
        ax.plot([sx, sx], [sy - 4, sy + 4], color="#111", lw=1.4)
        ax.plot([sx + px, sx + px], [sy - 4, sy + 4], color="#111", lw=1.4)
        ax.text(sx + px / 2, sy - 6, "%s %s" % (val, unit), ha="center", va="center", fontsize=8, color="#111")
    if out_pdf:
        os.makedirs(os.path.dirname(os.path.abspath(out_pdf)) or ".", exist_ok=True)
        fig.savefig(out_pdf, format="pdf")
    if out_png:
        fig.savefig(out_png, format="png", dpi=dpi)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--png", default=None)
    ap.add_argument("--report", default=None)
    ap.add_argument("--font", default="Arial, Helvetica, sans-serif")
    ap.add_argument("--dpi", type=int, default=600)
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    entities = spec.get("entities", [])
    relations = spec.get("relations", [])
    legend = {it["category"]: it for it in spec.get("legend", {}).get("items", [])}
    eids = {e["id"] for e in entities}
    pids = {p["id"] for p in spec.get("panels", [])}
    for e in entities:
        if e.get("panel") and e["panel"] not in pids:
            print("ERROR: entity %s references unknown panel '%s'" % (e.get("id"), e.get("panel")),
                  file=sys.stderr)
            sys.exit(1)
    for r in relations:
        if r.get("from") not in eids or r.get("to") not in eids:
            print("ERROR: relation %s references unknown entity" % r.get("id"), file=sys.stderr)
            sys.exit(1)

    positions, nat_w, panel_grid_h, panel_boxes, cols, rows = layout(spec, entities)
    legend_h = 66.0 if spec.get("data_encoding") else 34.0
    nat_h = panel_grid_h + legend_h

    width_mm = (spec.get("canvas") or {}).get("width_mm", 174)
    target_w = width_mm / 25.4 * 96
    scale = target_w / nat_w
    positions = {k: (v[0] * scale, v[1] * scale, v[2] * scale, v[3] * scale) for k, v in positions.items()}
    panel_boxes = [{**pb, "x": pb["x"] * scale, "y": pb["y"] * scale,
                    "w": pb["w"] * scale, "h": pb["h"] * scale} for pb in panel_boxes]
    canvas_w, canvas_h = nat_w * scale, nat_h * scale
    data_legend_top = panel_grid_h * scale
    scale_bar = spec.get("scale_bar")

    svg = build_svg(spec, positions, canvas_w, canvas_h, entities, relations, panel_boxes,
                    legend, args.font, data_legend_top, scale_bar)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)

    draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, panel_boxes,
                    legend, args.pdf, args.png, args.dpi, data_legend_top, scale_bar)

    report = {
        "output": args.out,
        "canvas": {"width_px": round(canvas_w, 1), "height_px": round(canvas_h, 1), "width_mm": width_mm},
        "panels": len(panel_boxes), "entities": len(entities), "relations": len(relations),
        "data_encoding": len(spec.get("data_encoding", [])),
    }
    rpath = args.report or args.out + ".report.json"
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("Wrote %s (%d panels, %d entities, %d relations)"
          % (args.out, len(panel_boxes), len(entities), len(relations)))
    if args.pdf:
        print("Wrote PDF -> %s" % args.pdf)
    if args.png:
        print("Wrote PNG -> %s" % args.png)


if __name__ == "__main__":
    main()
