#!/usr/bin/env python3
"""Render a biological mechanism/pathway diagram (JSON) to (a) a layered editable SVG
and (b) PDF + PNG via matplotlib.

Usage:
    python3 render_pathway.py --spec pathway.json --out figure.svg \
        [--pdf figure.pdf] [--png figure.png] [--report render_report.json]

Design:
  * biological entities carry entity_type/species/aliases/entity_id/compartment;
  * interactions map to distinguishable markers + endpoint styles, and evidence strength
    controls the line style (solid / dashed / dotted), so a reader can separate
    "experimentally supported" from "speculative" connections;
  * compartments (extracellular -> membrane -> cytoplasm -> nucleus) are drawn as labeled
    bands, and entities are placed inside their compartment, so topology carries meaning;
  * the SVG is hand-written and layered (<g> per layer, <text> editable); PDF/PNG are
    produced by matplotlib from the same layout (no cairosvg/Inkscape needed).
Exits nonzero on schema/reference errors.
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
from matplotlib import font_manager as fm  # noqa: E402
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


# ---- interaction semantics ----
# marker = arrowhead style at the target end; label = default edge annotation.
REL_MARKERS = {
    "activation": "arrow", "activates": "arrow",
    "inhibition": "bar", "inhibits": "bar",
    "phosphorylation": "arrow", "phosphorylates": "arrow",
    "ubiquitination": "arrow", "ubiquitinates": "arrow",
    "methylation": "arrow", "acetylation": "arrow",
    "binding": "dot", "binds": "dot",
    "recruitment": "arrow", "recruits": "arrow",
    "translocation": "arrow", "translocates": "arrow",
    "cleavage": "arrow", "cleaves": "arrow",
    "conversion": "arrow", "transport": "arrow", "regulates": "arrow",
    "contains": "diamond", "part_of": "diamond",
    "generic": "arrow",
}
REL_LABEL = {
    "activation": "activates", "inhibition": "inhibits",
    "phosphorylation": "P", "ubiquitination": "Ub",
    "methylation": "Me", "acetylation": "Ac",
    "binding": "binds", "recruitment": "recruits", "translocation": "translocates",
    "cleavage": "cleaves", "conversion": "converts", "transport": "transports",
    "regulates": "regulates", "contains": "contains", "generic": "",
}
# evidence strength -> line style (SVG dasharray / matplotlib linestyle)
EVIDENCE_DASH = {"strong": None, "moderate": "6,3", "weak": "2,3", "speculative": "2,3"}
EVIDENCE_MP = {"strong": "-", "moderate": (0, (5, 3)), "weak": (0, (1, 3)), "speculative": (0, (1, 3))}


def _norm(t):
    return (t or "generic").lower().replace(" ", "_").replace("-", "_")


def node_size(label, shape):
    chars = len(label or "")
    w = max(48, chars * 7.2 + 30)
    h = 36.0
    if shape == "circle":
        h = w
    if shape == "diamond":
        w *= 1.35
    return w, h


def escape_text(t):
    return escape(str(t), quote=False)


def assign_layers(entities, relations):
    eids = {e["id"] for e in entities}
    succ, indeg = {}, {eid: 0 for eid in eids}
    for r in relations:
        f, t = r.get("from"), r.get("to")
        if f not in eids or t not in eids:
            continue
        succ.setdefault(f, []).append(t)
        indeg[t] = indeg.get(t, 0) + 1
    layer, queue, seen = {}, [eid for eid in eids if indeg.get(eid, 0) == 0], set()
    for eid in queue:
        layer[eid] = 0
    seen = set(queue)
    i = 0
    while i < len(queue):
        u = queue[i]; i += 1
        for v in succ.get(u, []):
            layer[v] = max(layer.get(v, 0), layer.get(u, 0) + 1)
            indeg[v] -= 1
            if indeg[v] == 0 and v not in seen:
                seen.add(v); queue.append(v)
    rest = [eid for eid in eids if eid not in layer]
    max_l = max(layer.values()) if layer else 0
    for eid in rest:
        layer[eid] = max_l + 1
    return layer


def layout(entities, relations, compartments):
    layers = assign_layers(entities, relations)
    sizes = {e["id"]: node_size(e.get("label", ""), e.get("shape", "rounded")) for e in entities}
    positions, comp_boxes = {}, []
    if compartments:
        by_comp = {}
        for e in entities:
            cid = e.get("compartment") or compartments[0]["id"]
            by_comp.setdefault(cid, []).append(e["id"])
        band_h, margin, x_gap = 96.0, 28.0, 46.0
        max_w = 0.0
        y = margin
        for c in compartments:
            ids = by_comp.get(c["id"], [])
            ids.sort(key=lambda eid: (layers.get(eid, 0), eid))
            x = margin
            for eid in ids:
                w, h = sizes[eid]
                positions[eid] = (x, y + 22.0, w, h)
                x += w + x_gap
            max_w = max(max_w, x + margin)
            y += band_h
        canvas_w, canvas_h = max_w, y + margin
        for i, c in enumerate(compartments):
            cy = margin + i * band_h
            comp_boxes.append({"id": c["id"], "label": c.get("label", c["id"]),
                               "kind": c.get("kind", ""),
                               "x": 6.0, "y": cy - 10.0, "w": canvas_w - 12.0, "h": band_h - 6.0})
    else:
        by_layer = {}
        for eid, l in sorted(layers.items(), key=lambda kv: (kv[1], kv[0])):
            by_layer.setdefault(l, []).append(eid)
        x, col_gap, row_gap = 30.0, 44.0, 26.0
        canvas_h = 0.0
        for l in sorted(by_layer):
            ids = by_layer[l]
            col_w = max(sizes[eid][0] for eid in ids)
            total_h = sum(sizes[eid][1] for eid in ids) + row_gap * (len(ids) - 1)
            yy = 40.0
            for eid in ids:
                w, h = sizes[eid]
                positions[eid] = (x, yy, w, h)
                yy += h + row_gap
            canvas_h = max(canvas_h, total_h + 60.0)
            x += col_w + col_gap
        canvas_w = x + 20.0
    return positions, canvas_w, canvas_h, comp_boxes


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


def _edge_label(r):
    if r.get("label"):
        lab = r["label"]
    else:
        lab = REL_LABEL.get(_norm(r.get("type")), "")
    if _norm(r.get("evidence")) == "speculative":
        lab = (lab + "?") if lab else "?"
    return lab


def layout_legend(items, canvas_w, top_y):
    """Wrap legend items into rows; return list of (x, y, item) so the full legend fits."""
    placed = []
    x, y = 30.0, top_y
    for it in items:
        lab = it.get("label", "")
        w = 14 + 6 + len(lab) * 5.4 + 24
        if x + w > canvas_w - 12 and x > 30.0:
            x = 30.0
            y += 18.0
        placed.append((x, y, it))
        x += w
    return placed


def entity_text_style_svg(entity_type):
    s = ""
    if entity_type == "gene":
        s += ' font-style="italic"'
    elif entity_type == "complex":
        s += ' font-weight="bold"'
    elif entity_type == "family":
        s += ' font-style="italic" font-weight="bold"'
    return s


def entity_text_style_mp(entity_type):
    return {"style": "italic" if entity_type in ("gene", "family") else "normal",
            "fontweight": "bold" if entity_type in ("complex", "family") else "normal"}


def edge_legend_data(relations):
    """Distinct interaction types and evidence values actually used -> compact legend glyphs."""
    used_t, used_e = set(), set()
    for r in relations:
        used_t.add(_norm(r.get("type")))
        used_e.add(_norm(r.get("evidence")))
    order = ["activation", "inhibition", "binding", "phosphorylation", "ubiquitination",
             "methylation", "acetylation", "recruitment", "translocation", "contains"]
    types = [(t, REL_LABEL.get(t, t)) for t in order if t in used_t]
    glyph = {"activation": "arrow", "inhibition": "bar", "binding": "dot",
             "phosphorylation": "arrowP", "ubiquitination": "arrowUb",
             "methylation": "arrowMe", "acetylation": "arrowAc",
             "recruitment": "arrow", "translocation": "arrow", "contains": "diamond"}
    types = [(glyph.get(t, "arrow"), lab) for t, lab in types]
    evidence = []
    for e, lab in (("strong", "strong"), ("moderate", "moderate"), ("weak", "weak"), ("speculative", "speculative")):
        if e in used_e:
            evidence.append(("solid" if e == "strong" else ("dashed" if e == "moderate" else "dotted"), lab))
    return types, evidence


def svg_edge_glyph(x, y, glyph, font):
    if glyph == "bar":
        return '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6" marker-end="url(#bar)"/>' % (x, y, x + 26, y)
    if glyph == "dot":
        return '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6" marker-start="url(#dot)" marker-end="url(#dot)"/>' % (x, y, x + 26, y)
    if glyph == "diamond":
        return '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6" marker-end="url(#diamond)"/>' % (x, y, x + 26, y)
    if glyph in ("arrowP", "arrowUb", "arrowMe", "arrowAc"):
        lab = {"arrowP": "P", "arrowUb": "Ub", "arrowMe": "Me", "arrowAc": "Ac"}[glyph]
        return ('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6" marker-end="url(#arrow)"/>'
                '<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="9" fill="#333">%s</text>'
                % (x, y, x + 26, y, x + 13, y - 4, font, lab))
    if glyph in ("solid", "dashed", "dotted"):
        dash = {"solid": None, "dashed": "6,3", "dotted": "2,3"}[glyph]
        a = 'stroke-dasharray="%s"' % dash if dash else ""
        return '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6" %s/>' % (x, y, x + 26, y, a)
    return '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6" marker-end="url(#arrow)"/>' % (x, y, x + 26, y)


def draw_edge_glyph_mp(ax, x, y, glyph):
    if glyph == "bar":
        ax.plot([x, x + 26], [y, y], color="#333", lw=1.6)
        ax.plot([x + 26, x + 26], [y - 4, y + 4], color="#333", lw=2.2)
    elif glyph == "dot":
        ax.plot([x, x + 26], [y, y], color="#333", lw=1.6)
        ax.add_patch(Circle((x, y), 2.6, facecolor="#333", edgecolor="none"))
        ax.add_patch(Circle((x + 26, y), 2.6, facecolor="#333", edgecolor="none"))
    elif glyph == "diamond":
        ax.plot([x, x + 26], [y, y], color="#333", lw=1.6)
        ax.add_patch(Polygon([(x + 26, y - 4), (x + 30, y), (x + 26, y + 4), (x + 22, y)],
                             closed=True, facecolor="#fff", edgecolor="#333", lw=1))
    elif glyph in ("arrowP", "arrowUb", "arrowMe", "arrowAc"):
        lab = {"arrowP": "P", "arrowUb": "Ub", "arrowMe": "Me", "arrowAc": "Ac"}[glyph]
        ax.add_patch(FancyArrowPatch((x, y), (x + 26, y), arrowstyle="-|>", color="#333",
                                     lw=1.6, mutation_scale=12))
        ax.text(x + 13, y + 5, lab, ha="center", va="bottom", fontsize=8, color="#333")
    elif glyph in ("solid", "dashed", "dotted"):
        ls = {"solid": "-", "dashed": (0, (5, 3)), "dotted": (0, (1, 3))}[glyph]
        ax.plot([x, x + 26], [y, y], color="#333", lw=1.6, linestyle=ls)
    else:
        ax.add_patch(FancyArrowPatch((x, y), (x + 26, y), arrowstyle="-|>", color="#333",
                                     lw=1.6, mutation_scale=12))


# ---- SVG ----
def _shape_svg(shape, cx, cy, w, h, fill, stroke):
    rx, ry = w / 2, h / 2
    if shape == "circle":
        return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx, cy, rx, ry, fill, stroke))
    if shape == "ellipse":
        return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx, cy, rx * 1.1, ry * 0.72, fill, stroke))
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


def build_svg(spec, positions, canvas_w, canvas_h, entities, relations, legend, comp_boxes, font,
              legend_placements=None, edge_legend=None):
    markers = (
        '<defs>\n'
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker>\n'
        '<marker id="bar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
        'orient="auto"><path d="M1,1 L1,9" stroke="#333" stroke-width="2.5"/></marker>\n'
        '<marker id="dot" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" '
        'orient="auto"><circle cx="5" cy="5" r="4" fill="#333"/></marker>\n'
        '<marker id="diamond" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="8" markerHeight="8" '
        'orient="auto"><path d="M0,5 L5,0 L10,5 L5,10 z" fill="#fff" stroke="#333"/></marker>\n'
        '</defs>\n')
    comp_parts = []
    for cb in comp_boxes:
        comp_parts.append('<rect x="%g" y="%g" width="%g" height="%g" fill="#F2F5F9" '
                          'stroke="#AEB6BF" stroke-width="1" stroke-dasharray="4,3" rx="6"/>'
                          % (cb["x"], cb["y"], cb["w"], cb["h"]))
        comp_parts.append('<text x="%g" y="%g" font-family="%s" font-size="12" font-style="italic" '
                          'fill="#444">%s</text>' % (cb["x"] + 8, cb["y"] + 16, font, escape_text(cb["label"])))
    edge_parts = []
    for r in relations:
        u, v = r["from"], r["to"]
        sx, sy, tx, ty = edge_endpoints(u, v, positions)
        rt = _norm(r.get("type"))
        m_end = REL_MARKERS.get(rt, "arrow")
        m_start = "dot" if rt in ("binding",) else None
        dash = EVIDENCE_DASH.get(_norm(r.get("evidence")), "2,3")
        attrs = 'x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6"' % (sx, sy, tx, ty)
        if dash:
            attrs += ' stroke-dasharray="%s"' % dash
        attrs += ' marker-end="url(#%s)"' % m_end
        if m_start:
            attrs += ' marker-start="url(#%s)"' % m_start
        edge_parts.append('<line %s/>' % attrs)
        lab = _edge_label(r)
        if lab:
            mx, my = (sx + tx) / 2, (sy + ty) / 2 - 6
            edge_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="10" '
                              'fill="#333">%s</text>' % (mx, my, font, escape_text(lab)))
    node_parts, label_parts = [], []
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        node_parts.append(_shape_svg(e.get("shape", "rounded"), cx, cy, w, h, fill, "#333333"))
        label_parts.append('<text x="%g" y="%g" text-anchor="middle" dominant-baseline="middle" '
                           'font-family="%s" font-size="12" fill="#111"%s>%s</text>'
                           % (cx, cy + 1, font, entity_text_style_svg(e.get("entity_type")),
                              escape_text(e.get("label", ""))))
    legend_parts = ['<g id="legend">']
    for lx, ly, it in (legend_placements or []):
        legend_parts.append('<g transform="translate(%g,%g)"><rect x="0" y="-7" width="14" height="14" '
                            'rx="3" fill="%s" stroke="#333" stroke-width="1"/><text x="20" y="5" '
                            'font-family="%s" font-size="11" fill="#111">%s</text></g>'
                            % (lx, ly, it.get("color", "#4F81BD"), font, escape_text(it.get("label", ""))))
    legend_parts.append('</g>')
    # edge-type + evidence legend (from the relations actually present)
    if edge_legend:
        types, evidence = edge_legend["types"], edge_legend["evidence"]
        ey1, ey2 = edge_legend["top"], edge_legend["top"] + 18.0
        ex = 30.0
        edge_legend_parts = ['<g id="edge-legend">',
                             '<text x="%g" y="%g" font-family="%s" font-size="10" font-weight="bold" '
                             'fill="#333">Edges:</text>' % (ex, ey1 + 4, font)]
        ex += 52
        for glyph, lab in types:
            edge_legend_parts.append(svg_edge_glyph(ex, ey1, glyph, font))
            edge_legend_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#333">%s</text>'
                                     % (ex + 34, ey1 + 4, font, escape_text(lab)))
            ex += 34 + len(lab) * 5.4 + 18
        ex = 30.0
        edge_legend_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" font-weight="bold" '
                                 'fill="#333">Evidence:</text>' % (ex, ey2 + 4, font))
        ex += 66
        for glyph, lab in evidence:
            edge_legend_parts.append(svg_edge_glyph(ex, ey2, glyph, font))
            edge_legend_parts.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#333">%s</text>'
                                     % (ex + 34, ey2 + 4, font, escape_text(lab)))
            ex += 34 + len(lab) * 5.4 + 18
        edge_legend_parts.append('</g>')
        legend_parts.extend(edge_legend_parts)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g" '
            'font-family="%s">\n' % (canvas_w, canvas_h, canvas_w, canvas_h, font)
            + markers
            + '<g id="compartments">\n' + "\n".join(comp_parts) + "\n</g>\n"
            + '<g id="edges">\n' + "\n".join(edge_parts) + "\n</g>\n"
            + '<g id="nodes">\n' + "\n".join(node_parts) + "\n</g>\n"
            + '<g id="labels">\n' + "\n".join(label_parts) + "\n</g>\n"
            + "\n".join(legend_parts) + "\n</svg>\n")


# ---- matplotlib (PDF/PNG) ----
def _patch(shape, cx, cy, w, h, fill):
    if shape == "circle":
        return Ellipse((cx, cy), w, w, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "ellipse":
        return Ellipse((cx, cy), w * 1.1, h * 0.72, facecolor=fill, edgecolor="#333", lw=1.2)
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


def _draw_edge_mp(ax, r, positions):
    u, v = r["from"], r["to"]
    sx, sy, tx, ty = edge_endpoints(u, v, positions)
    dx, dy = tx - sx, ty - sy
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    shrink = 26.0
    p1 = (sx + ux * shrink, sy + uy * shrink)
    p2 = (tx - ux * shrink, ty - uy * shrink)
    rt = _norm(r.get("type"))
    ls = EVIDENCE_MP.get(_norm(r.get("evidence")), (0, (1, 3)))
    if rt in ("inhibition",):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6, linestyle=ls)
        px, py = -uy, ux
        b = 8.0
        ax.plot([p2[0] - px * b, p2[0] + px * b], [p2[1] - py * b, p2[1] + py * b],
                color="#333", lw=2.5)
    elif rt in ("binding",):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6, linestyle=ls)
        ax.add_patch(Circle(p1, radius=4, facecolor="#333", edgecolor="none"))
        ax.add_patch(Circle(p2, radius=4, facecolor="#333", edgecolor="none"))
    elif rt in ("contains",):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6, linestyle=ls)
        ax.add_patch(Polygon([(p2[0], p2[1] - 5), (p2[0] + 5, p2[1]), (p2[0], p2[1] + 5), (p2[0] - 5, p2[1])],
                             closed=True, facecolor="#fff", edgecolor="#333", lw=1.2))
    else:
        style = "<->" if r.get("direction") == "bidirectional" else "-|>"
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, color="#333", lw=1.6,
                                     linestyle=ls, shrinkA=0, shrinkB=0, mutation_scale=14))
    lab = _edge_label(r)
    if lab:
        mx, my = (sx + tx) / 2, (sy + ty) / 2 - 8
        ax.text(mx, my, lab, ha="center", va="center", fontsize=9, color="#333")


def draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, legend, comp_boxes,
                    out_pdf, out_png, dpi, legend_placements=None, edge_legend=None):
    fig = plt.figure(figsize=(canvas_w / 96, canvas_h / 96))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(canvas_h, 0)
    ax.axis("off")
    for cb in comp_boxes:
        ax.add_patch(Rectangle((cb["x"], cb["y"]), cb["w"], cb["h"], facecolor="#F2F5F9",
                               edgecolor="#AEB6BF", lw=1, linestyle=(0, (4, 3))))
        ax.text(cb["x"] + 8, cb["y"] + 16, cb["label"], ha="left", va="center", fontsize=11,
                style="italic", color="#444")
    for r in relations:
        _draw_edge_mp(ax, r, positions)
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        ax.add_patch(_patch(e.get("shape", "rounded"), cx, cy, w, h, fill))
        st = entity_text_style_mp(e.get("entity_type"))
        ax.text(cx, cy, e.get("label", ""), ha="center", va="center", fontsize=10, color="#111",
                style=st["style"], fontweight=st["fontweight"])
    for lx, ly, it in (legend_placements or []):
        ax.add_patch(Rectangle((lx, ly - 7), 14, 14, facecolor=it.get("color", "#4F81BD"),
                               edgecolor="#333", lw=1))
        ax.text(lx + 20, ly, it.get("label", ""), ha="left", va="center", fontsize=9, color="#111")
    if edge_legend:
        types, evidence = edge_legend["types"], edge_legend["evidence"]
        ey1, ey2 = edge_legend["top"], edge_legend["top"] + 18.0
        ex = 30.0
        ax.text(ex, ey1 + 4, "Edges:", ha="left", va="center", fontsize=9, color="#333", fontweight="bold")
        ex += 52
        for glyph, lab in types:
            draw_edge_glyph_mp(ax, ex, ey1, glyph)
            ax.text(ex + 34, ey1 + 4, lab, ha="left", va="center", fontsize=9, color="#333")
            ex += 34 + len(lab) * 5.0 + 18
        ex = 30.0
        ax.text(ex, ey2 + 4, "Evidence:", ha="left", va="center", fontsize=9, color="#333", fontweight="bold")
        ex += 66
        for glyph, lab in evidence:
            draw_edge_glyph_mp(ax, ex, ey2, glyph)
            ax.text(ex + 34, ey2 + 4, lab, ha="left", va="center", fontsize=9, color="#333")
            ex += 34 + len(lab) * 5.0 + 18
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
    compartments = spec.get("compartments", [])
    legend = {it["category"]: it for it in spec.get("legend", {}).get("items", [])}
    eids = {e["id"] for e in entities}
    cids = {c["id"] for c in compartments}
    for r in relations:
        if r.get("from") not in eids or r.get("to") not in eids:
            print("ERROR: relation %s references unknown entity" % r.get("id"), file=sys.stderr)
            sys.exit(1)
    for e in entities:
        if e.get("compartment") and e["compartment"] not in cids:
            print("ERROR: entity %s references unknown compartment '%s'" % (e.get("id"), e.get("compartment")),
                  file=sys.stderr)
            sys.exit(1)

    positions, nat_w, nat_h, comp_boxes = layout(entities, relations, compartments)
    legend_items = spec.get("legend", {}).get("items", [])
    edge_types, edge_evidence = edge_legend_data(relations)
    # reserve bottom space: color legend rows + edge/evidence legend (2 rows)
    nrows_color = 1
    if legend_items:
        est = layout_legend(legend_items, nat_w, 0.0)
        nrows_color = max(1, int(round(max(y for _, y, _ in est) / 18.0)) + 1)
    color_legend_h = (22 + 18 * (nrows_color - 1) + 8) if legend_items else 0.0
    edge_legend_h = 46.0 if (edge_types or edge_evidence) else 0.0
    nat_h_total = nat_h + color_legend_h + edge_legend_h

    width_mm = (spec.get("canvas") or {}).get("width_mm", 174)
    target_w = width_mm / 25.4 * 96
    scale = target_w / nat_w
    positions = {k: (v[0] * scale, v[1] * scale, v[2] * scale, v[3] * scale) for k, v in positions.items()}
    comp_boxes = [{**cb, "x": cb["x"] * scale, "y": cb["y"] * scale,
                   "w": cb["w"] * scale, "h": cb["h"] * scale} for cb in comp_boxes]
    canvas_w, canvas_h = nat_w * scale, nat_h_total * scale
    color_top = nat_h * scale + 8.0
    legend_placements = layout_legend(legend_items, canvas_w, color_top) if legend_items else []
    edge_top = color_top + 18 * nrows_color + 6
    edge_legend = {"types": edge_types, "evidence": edge_evidence, "top": edge_top} \
        if (edge_types or edge_evidence) else None

    svg = build_svg(spec, positions, canvas_w, canvas_h, entities, relations, legend, comp_boxes,
                    args.font, legend_placements, edge_legend)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)

    draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, legend, comp_boxes,
                    args.pdf, args.png, args.dpi, legend_placements, edge_legend)

    report = {
        "output": args.out,
        "canvas": {"width_px": round(canvas_w, 1), "height_px": round(canvas_h, 1), "width_mm": width_mm},
        "entities": len(entities), "relations": len(relations), "compartments": len(compartments),
        "layers": assign_layers(entities, relations),
        "positions": {k: {"x": round(v[0], 1), "y": round(v[1], 1)} for k, v in positions.items()},
    }
    rpath = args.report or args.out + ".report.json"
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("Wrote %s (%d entities, %d relations, %d compartments)"
          % (args.out, len(entities), len(relations), len(compartments)))
    if args.pdf:
        print("Wrote PDF -> %s" % args.pdf)
    if args.png:
        print("Wrote PNG -> %s" % args.png)


if __name__ == "__main__":
    main()
