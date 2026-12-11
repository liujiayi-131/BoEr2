#!/usr/bin/env python3
"""Render an experimental-setup / technical-route diagram (JSON) to (a) a layered editable SVG
and (b) PDF + PNG via matplotlib.

Usage:
    python3 render_route.py --spec route.json --out figure.svg \
        [--pdf figure.pdf] [--png figure.png] [--report render_report.json]

Design:
  * entities are steps / decisions / milestones / inputs / outputs / apparatus / endpoints,
    with step_number for 1:1 correspondence to the source text;
  * flow relations (sequence / branch / join / loop / terminate / dependency / material_flow)
    map to distinguishable arrows + line styles (loop & dependency dashed, branch labeled
    yes/no, material_flow tinted), so progression vs feedback vs dependency is visible;
  * phases are drawn as labeled swimlanes (goal/methods annotated), carrying the technical-route
    structure instead of a flat parallel listing;
  * the SVG is hand-written and layered; PDF/PNG are produced by matplotlib from the same layout.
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


REL_MARKERS = {"sequence": "arrow", "branch": "arrow", "join": "arrow", "loop": "arrow",
               "terminate": "arrow", "dependency": "arrow", "material_flow": "arrow"}
REL_DASH = {"sequence": None, "branch": None, "join": None, "loop": "6,3",
            "terminate": None, "dependency": "6,3", "material_flow": None}
REL_COLOR = {"material_flow": "#2E7D32", "loop": "#C0504D", "dependency": "#8A6D3B"}
REL_DEFAULT_LABEL = {"loop": "loop", "branch": ""}
# light, print-safe tint per phase (data encoding: color = phase membership); the renderer
# assigns these deterministically so the agent does not need to hardcode colors in the spec.
PHASE_PALETTE = ["#E8F0FA", "#EDF7EC", "#FDF3E7", "#F3E8F5", "#E7F5F5", "#F5EFE0"]


def _norm(t):
    return (t or "sequence").lower().replace(" ", "_").replace("-", "_")


def node_size(label, shape):
    chars = len(label or "")
    w = max(48, chars * 7.2 + 34)
    h = 38.0
    if shape == "circle":
        h = w
    if shape in ("diamond", "hexagon"):
        w *= 1.4
    return w, h


def display_label(e):
    lab = e.get("label", "")
    num = e.get("step_number")
    if num and e.get("entity_type") == "step" and not lab.startswith(str(num) + "."):
        return "%s. %s" % (num, lab)
    return lab


def escape_text(t):
    return escape(str(t), quote=False)


def assign_layers(entities, relations):
    eids = {e["id"] for e in entities}
    succ, indeg = {}, {eid: 0 for eid in eids}
    for r in relations:
        if _norm(r.get("type")) == "loop":
            continue  # feedback edges must not determine the forward flow order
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


def layout(entities, relations, phases):
    layers = assign_layers(entities, relations)
    sizes = {e["id"]: node_size(display_label(e), e.get("shape", "rounded")) for e in entities}
    positions, lane_boxes = {}, []
    if phases:
        by_lane = {}
        for e in entities:
            lid = e.get("phase") or phases[0]["id"]
            by_lane.setdefault(lid, []).append(e["id"])
        band_h, margin, x_gap = 132.0, 28.0, 46.0
        max_w = 0.0
        y = margin
        for p in phases:
            ids = by_lane.get(p["id"], [])
            ids.sort(key=lambda eid: (layers.get(eid, 0), eid))
            x = margin
            for eid in ids:
                w, h = sizes[eid]
                positions[eid] = (x, y + 54.0, w, h)
                x += w + x_gap
            max_w = max(max_w, x + margin)
            y += band_h
        canvas_w, canvas_h = max_w, y + margin
        for i, p in enumerate(phases):
            cy = margin + i * band_h
            lane_boxes.append({"id": p["id"], "label": p.get("label", p["id"]),
                               "goal": p.get("goal", ""), "methods": p.get("methods", ""),
                               "color": p.get("color") or PHASE_PALETTE[i % len(PHASE_PALETTE)],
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
    return positions, canvas_w, canvas_h, lane_boxes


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
    lab = r.get("label") or REL_DEFAULT_LABEL.get(_norm(r.get("type")), "")
    if _norm(r.get("type")) == "loop" and r.get("termination"):
        lab = (lab + " 直到 " + r["termination"]) if lab else ("直到 " + r["termination"])
    return lab


def _edge_label_pos(r, sx, sy, tx, ty):
    # branch labels ("是/否") sit below the edge so they stay clear of the nodes
    # the second branch can pass between; other labels stay just above the line.
    mx, my = (sx + tx) / 2, (sy + ty) / 2
    if _norm(r.get("type")) == "branch":
        return mx, my + 24
    return mx, my - 6


def _branch_blocked(u, v, positions):
    """A horizontal-ish branch edge is blocked when a third node sits between its
    endpoints, so a straight line would run through that node."""
    sx, sy, tx, ty = edge_endpoints(u, v, positions)
    if abs(tx - sx) < abs(ty - sy):
        return False
    x0, x1 = sorted((sx, tx))
    y0, y1 = sorted((sy, ty))
    for eid, (x, y, w, h) in positions.items():
        if eid in (u, v):
            continue
        if x + w > x0 + 2 and x < x1 - 2 and y < y1 + 2 and y + h > y0 - 2:
            return True
    return False


def _branch_polyline(u, v, positions, drop=26):
    """Route a blocked branch edge below the row: out of the source, down, across,
    up into the target, so it never crosses the intermediate node."""
    sx, sy, tx, ty = edge_endpoints(u, v, positions)
    xu, yu, wu, hu = positions[u]
    xt, yt, wt, ht = positions[v]
    y_dip = max(yu + hu, yt + ht) + drop - 6
    return [(sx, sy), (sx, y_dip), (tx, y_dip), (tx, ty)]


def layout_legend(items, canvas_w, top_y):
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


def edge_legend_data(relations):
    used = {_norm(r.get("type")) for r in relations}
    order = ["sequence", "branch", "loop", "dependency", "terminate", "join", "material_flow"]
    labels = {"sequence": "sequence", "branch": "branch (yes/no)", "loop": "loop/feedback",
              "dependency": "dependency", "terminate": "terminate", "join": "join",
              "material_flow": "material flow"}
    return [(t, labels[t]) for t in order if t in used]


def estimate_flow_rows(entries, canvas_w):
    """Number of rows the flow legend needs at the given (scaled) canvas width."""
    ex, rows = 76.0, 1
    for _t, lab in entries:
        w = 26 + 8 + len(lab) * 5.4 + 16
        if ex + w > canvas_w - 12 and ex > 76:
            rows += 1
            ex = 46.0 + w
        else:
            ex += w
    return rows


# ---- SVG ----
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


def build_svg(spec, positions, canvas_w, canvas_h, entities, relations, legend, lane_boxes, font,
              legend_placements=None, edge_legend=None):
    markers = (
        '<defs>\n'
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker>\n'
        '<marker id="arrowGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#2E7D32"/></marker>\n'
        '</defs>\n')
    lane_parts = []
    for lb in lane_boxes:
        lane_parts.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s" '
                          'stroke="#AEB6BF" stroke-width="1" stroke-dasharray="4,3" rx="6"/>'
                          % (lb["x"], lb["y"], lb["w"], lb["h"], lb.get("color", "#F2F5F9")))
        lane_parts.append('<text x="%g" y="%g" font-family="%s" font-size="12" font-weight="bold" '
                          'fill="#333">%s</text>' % (lb["x"] + 8, lb["y"] + 16, font, escape_text(lb["label"])))
        if lb.get("goal"):
            lane_parts.append('<text x="%g" y="%g" font-family="%s" font-size="9" fill="#555">目标：%s</text>'
                              % (lb["x"] + 8, lb["y"] + 29, font, escape_text(lb["goal"])))
        if lb.get("methods"):
            lane_parts.append('<text x="%g" y="%g" font-family="%s" font-size="9" fill="#555">方法：%s</text>'
                              % (lb["x"] + 8, lb["y"] + 42, font, escape_text(lb["methods"])))
    edge_parts = []
    for r in relations:
        u, v = r["from"], r["to"]
        sx, sy, tx, ty = edge_endpoints(u, v, positions)
        rt = _norm(r.get("type"))
        m_end = "arrow" if rt != "material_flow" else "arrowGreen"
        color = REL_COLOR.get(rt, "#333")
        dash = REL_DASH.get(rt)
        dip = rt == "branch" and _branch_blocked(u, v, positions)
        if dip:
            pts = _branch_polyline(u, v, positions)
            d = "M%g,%g L%g,%g L%g,%g L%g,%g" % (pts[0][0], pts[0][1], pts[1][0], pts[1][1],
                                                  pts[2][0], pts[2][1], pts[3][0], pts[3][1])
            attrs = 'd="%s" fill="none" stroke="%s" stroke-width="1.6"' % (d, color)
            if dash:
                attrs += ' stroke-dasharray="%s"' % dash
            attrs += ' marker-end="url(#%s)"' % m_end
            edge_parts.append('<path %s/>' % attrs)
        else:
            attrs = 'x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="1.6"' % (sx, sy, tx, ty, color)
            if dash:
                attrs += ' stroke-dasharray="%s"' % dash
            attrs += ' marker-end="url(#%s)"' % m_end
            edge_parts.append('<line %s/>' % attrs)
        lab = _edge_label(r)
        if lab:
            if dip:
                mx, my = (pts[1][0] + pts[2][0]) / 2, pts[1][1] - 5
            else:
                mx, my = _edge_label_pos(r, sx, sy, tx, ty)
            edge_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="10" '
                              'fill="%s">%s</text>' % (mx, my, font, color, escape_text(lab)))
    node_parts, label_parts = [], []
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category") or e.get("entity_type")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        shape = e.get("shape") or {"start": "circle", "end": "circle", "decision": "diamond",
                                   "milestone": "hexagon", "input": "parallelogram",
                                   "output": "parallelogram"}.get(e.get("entity_type"), "rounded")
        node_parts.append(_shape_svg(shape, cx, cy, w, h, fill, "#333333"))
        label_parts.append('<text x="%g" y="%g" text-anchor="middle" dominant-baseline="middle" '
                           'font-family="%s" font-size="11" fill="#111">%s</text>'
                           % (cx, cy + 1, font, escape_text(display_label(e))))
    legend_parts = ['<g id="legend">']
    for lx, ly, it in (legend_placements or []):
        legend_parts.append('<g transform="translate(%g,%g)"><rect x="0" y="-7" width="14" height="14" '
                            'rx="3" fill="%s" stroke="#333" stroke-width="1"/><text x="20" y="5" '
                            'font-family="%s" font-size="11" fill="#111">%s</text></g>'
                            % (lx, ly, it.get("color", "#4F81BD"), font, escape_text(it.get("label", ""))))
    legend_parts.append('</g>')
    if edge_legend:
        edge_parts2 = ['<g id="edge-legend">']
        ex = 30.0
        ey = edge_legend["top"]
        edge_parts2.append('<text x="%g" y="%g" font-family="%s" font-size="10" font-weight="bold" '
                           'fill="#333">Flow:</text>' % (ex, ey + 4, font))
        ex += 46
        for t, lab in edge_legend["entries"]:
            w = 26 + 8 + len(lab) * 5.4 + 16
            if ex + w > canvas_w - 12 and ex > 76:
                ex = 46.0
                ey += 18.0
            dash = "6,3" if t in ("loop", "dependency") else None
            color = REL_COLOR.get(t, "#333")
            a = 'stroke-dasharray="6,3"' if dash else ""
            edge_parts2.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="1.6" %s '
                               'marker-end="url(#arrow)"/>' % (ex, ey, ex + 26, ey, color, a))
            edge_parts2.append('<text x="%g" y="%g" font-family="%s" font-size="10" fill="#333">%s</text>'
                               % (ex + 34, ey + 4, font, escape_text(lab)))
            ex += w
        edge_parts2.append('</g>')
        legend_parts.extend(edge_parts2)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g" '
            'font-family="%s">\n' % (canvas_w, canvas_h, canvas_w, canvas_h, font)
            + markers
            + '<g id="lanes">\n' + "\n".join(lane_parts) + "\n</g>\n"
            + '<g id="edges">\n' + "\n".join(edge_parts) + "\n</g>\n"
            + '<g id="nodes">\n' + "\n".join(node_parts) + "\n</g>\n"
            + '<g id="labels">\n' + "\n".join(label_parts) + "\n</g>\n"
            + "\n".join(legend_parts) + "\n</svg>\n")


# ---- matplotlib ----
def _patch(shape, cx, cy, w, h, fill):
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


def _draw_edge_mp(ax, r, positions):
    u, v = r["from"], r["to"]
    sx, sy, tx, ty = edge_endpoints(u, v, positions)
    rt = _norm(r.get("type"))
    color = REL_COLOR.get(rt, "#333")
    ls = (0, (5, 3)) if rt in ("loop", "dependency") else "-"
    style = "<->" if r.get("direction") == "bidirectional" else "-|>"
    dip = rt == "branch" and _branch_blocked(u, v, positions)
    if dip:
        pts = _branch_polyline(u, v, positions)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ax.plot(xs, ys, color=color, lw=1.6, linestyle=ls, solid_capstyle="round")
        ax.annotate("", xy=pts[3], xytext=pts[2],
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, mutation_scale=14))
    else:
        dx, dy = tx - sx, ty - sy
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        shrink = 26.0
        p1 = (sx + ux * shrink, sy + uy * shrink)
        p2 = (tx - ux * shrink, ty - uy * shrink)
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, color=color, lw=1.6,
                                     linestyle=ls, shrinkA=0, shrinkB=0, mutation_scale=14))
    lab = _edge_label(r)
    if lab:
        if dip:
            mx, my = (pts[1][0] + pts[2][0]) / 2, pts[1][1] - 5
        else:
            mx, my = _edge_label_pos(r, sx, sy, tx, ty)
        ax.text(mx, my, lab, ha="center", va="center", fontsize=9, color=color)


def draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, legend, lane_boxes,
                    out_pdf, out_png, dpi, legend_placements=None, edge_legend=None):
    fig = plt.figure(figsize=(canvas_w / 96, canvas_h / 96))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(canvas_h, 0)
    ax.axis("off")
    for lb in lane_boxes:
        ax.add_patch(Rectangle((lb["x"], lb["y"]), lb["w"], lb["h"], facecolor=lb.get("color", "#F2F5F9"),
                               edgecolor="#AEB6BF", lw=1, linestyle=(0, (4, 3))))
        ax.text(lb["x"] + 8, lb["y"] + 16, lb["label"], ha="left", va="center", fontsize=11,
                color="#333", fontweight="bold")
        if lb.get("goal"):
            ax.text(lb["x"] + 8, lb["y"] + 29, "目标：" + lb["goal"], ha="left", va="center",
                    fontsize=8, color="#555")
        if lb.get("methods"):
            ax.text(lb["x"] + 8, lb["y"] + 42, "方法：" + lb["methods"], ha="left", va="center",
                    fontsize=8, color="#555")
    for r in relations:
        _draw_edge_mp(ax, r, positions)
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category") or e.get("entity_type")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        shape = e.get("shape") or {"start": "circle", "end": "circle", "decision": "diamond",
                                   "milestone": "hexagon", "input": "parallelogram",
                                   "output": "parallelogram"}.get(e.get("entity_type"), "rounded")
        ax.add_patch(_patch(shape, cx, cy, w, h, fill))
        ax.text(cx, cy, display_label(e), ha="center", va="center", fontsize=9.5, color="#111")
    for lx, ly, it in (legend_placements or []):
        ax.add_patch(Rectangle((lx, ly - 7), 14, 14, facecolor=it.get("color", "#4F81BD"),
                               edgecolor="#333", lw=1))
        ax.text(lx + 20, ly, it.get("label", ""), ha="left", va="center", fontsize=9, color="#111")
    if edge_legend:
        ex = 30.0
        ey = edge_legend["top"]
        ax.text(ex, ey + 4, "Flow:", ha="left", va="center", fontsize=9, color="#333", fontweight="bold")
        ex += 46
        for t, lab in edge_legend["entries"]:
            w = 26 + 8 + len(lab) * 5.0 + 16
            if ex + w > canvas_w - 12 and ex > 76:
                ex = 46.0
                ey += 18.0
            color = REL_COLOR.get(t, "#333")
            ls = (0, (5, 3)) if t in ("loop", "dependency") else "-"
            ax.add_patch(FancyArrowPatch((ex, ey), (ex + 26, ey), arrowstyle="-|>", color=color,
                                         lw=1.6, linestyle=ls, mutation_scale=12))
            ax.text(ex + 34, ey + 4, lab, ha="left", va="center", fontsize=9, color="#333")
            ex += w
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
    phases = spec.get("phases", [])
    legend = {it["category"]: it for it in spec.get("legend", {}).get("items", [])}
    eids = {e["id"] for e in entities}
    pids = {p["id"] for p in phases}
    for r in relations:
        if r.get("from") not in eids or r.get("to") not in eids:
            print("ERROR: relation %s references unknown entity" % r.get("id"), file=sys.stderr)
            sys.exit(1)
    for e in entities:
        if e.get("phase") and e["phase"] not in pids:
            print("ERROR: entity %s references unknown phase '%s'" % (e.get("id"), e.get("phase")),
                  file=sys.stderr)
            sys.exit(1)

    positions, nat_w, nat_h, lane_boxes = layout(entities, relations, phases)
    legend_items = spec.get("legend", {}).get("items", [])
    edge_entries = edge_legend_data(relations)

    width_mm = (spec.get("canvas") or {}).get("width_mm", 174)
    target_w = width_mm / 25.4 * 96
    scale = target_w / nat_w
    positions = {k: (v[0] * scale, v[1] * scale, v[2] * scale, v[3] * scale) for k, v in positions.items()}
    lane_boxes = [{**lb, "x": lb["x"] * scale, "y": lb["y"] * scale,
                   "w": lb["w"] * scale, "h": lb["h"] * scale} for lb in lane_boxes]
    canvas_w = nat_w * scale  # == target_w

    # reserve legend height using the SCALED canvas width (legend wraps in scaled space)
    color_placements = layout_legend(legend_items, canvas_w, 0.0) if legend_items else []
    nrows_color = max(1, int(round(max(y for _, y, _ in color_placements) / 18.0)) + 1) if color_placements else 0
    nrows_flow = estimate_flow_rows(edge_entries, canvas_w) if edge_entries else 0
    color_h = (nrows_color * 18 + 14) if nrows_color else 0
    flow_h = (nrows_flow * 18 + 14) if nrows_flow else 0
    canvas_h = nat_h * scale + color_h + flow_h

    color_top = nat_h * scale + 8.0
    legend_placements = layout_legend(legend_items, canvas_w, color_top) if legend_items else []
    edge_top = color_top + nrows_color * 18 + 6
    edge_legend = {"entries": edge_entries, "top": edge_top} if edge_entries else None

    svg = build_svg(spec, positions, canvas_w, canvas_h, entities, relations, legend, lane_boxes,
                    args.font, legend_placements, edge_legend)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)

    draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, legend, lane_boxes,
                    args.pdf, args.png, args.dpi, legend_placements, edge_legend)

    report = {
        "output": args.out,
        "canvas": {"width_px": round(canvas_w, 1), "height_px": round(canvas_h, 1), "width_mm": width_mm},
        "entities": len(entities), "relations": len(relations), "phases": len(phases),
        "layers": assign_layers(entities, relations),
    }
    rpath = args.report or args.out + ".report.json"
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("Wrote %s (%d entities, %d relations, %d phases)"
          % (args.out, len(entities), len(relations), len(phases)))
    if args.pdf:
        print("Wrote PDF -> %s" % args.pdf)
    if args.png:
        print("Wrote PNG -> %s" % args.png)


if __name__ == "__main__":
    main()
