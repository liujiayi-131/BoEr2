#!/usr/bin/env python3
"""Render an entity-relation schematic (JSON) to (a) a layered editable SVG and (b) PDF
and PNG via matplotlib.

Usage:
    python3 render_schematic.py --spec spec.json --out figure.svg \
        [--pdf figure.pdf] [--png figure.png] [--report render_report.json]

Design notes:
  * the SVG is hand-written: entities/edges/labels/legend are separate <g> layers, text is
    <text> (editable), fonts replaceable via the root font-family — the editable source;
  * PDF/PNG are produced by matplotlib from the SAME layout, so no cairosvg/Inkscape is
    needed in the runtime (only matplotlib + Pillow, plus poppler for EPS/TIFF later);
  * the canvas is scaled to spec.canvas.width_mm so exports meet the target physical width.

Layout is a layered (topological) left-to-right placement. Exits nonzero on schema errors.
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
matplotlib.rcParams["svg.fonttype"] = "none"  # editable <text> (kept for any matplotlib SVG)


REL_MARKERS = {
    "activation": ("arrow", None), "activates": ("arrow", None),
    "inhibition": ("bar", None), "inhibits": ("bar", None),
    "binding": ("dot", None), "binds": ("dot", None),
    "conversion": ("arrow", None), "converts": ("arrow", None),
    "transport": ("arrow", None), "regulates": ("arrow", None),
    "contains": ("diamond", None), "part_of": ("diamond", None),
    "generic": ("arrow", None),
}


def _norm_rel(t):
    return (t or "generic").lower().replace(" ", "_").replace("-", "_")


def node_size(label, shape):
    chars = len(label or "")
    w = max(44, chars * 7.0 + 28)
    h = 34.0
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


def layout(entities, relations):
    layers = assign_layers(entities, relations)
    by_layer = {}
    for eid, l in sorted(layers.items(), key=lambda kv: (kv[1], kv[0])):
        by_layer.setdefault(l, []).append(eid)
    sizes = {e["id"]: node_size(e.get("label", ""), e.get("shape", "rounded")) for e in entities}
    positions = {}
    x, col_gap, row_gap = 30.0, 44.0, 26.0
    canvas_h = 0.0
    for l in sorted(by_layer):
        ids = by_layer[l]
        col_w = max(sizes[eid][0] for eid in ids)
        total_h = sum(sizes[eid][1] for eid in ids) + row_gap * (len(ids) - 1)
        y = 40.0
        for eid in ids:
            w, h = sizes[eid]
            positions[eid] = (x, y, w, h)
            y += h + row_gap
        canvas_h = max(canvas_h, total_h + 60.0)
        x += col_w + col_gap
    return positions, x + 20.0, canvas_h


def _scale(positions, scale):
    return {k: (v[0] * scale, v[1] * scale, v[2] * scale, v[3] * scale) for k, v in positions.items()}


def _shape_svg(shape, cx, cy, w, h, fill, stroke):
    rx, ry = w / 2, h / 2
    if shape == "circle":
        return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx, cy, rx, ry, fill, stroke))
    if shape == "ellipse":
        return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
                % (cx, cy, rx * 1.1, ry * 0.7, fill, stroke))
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


def edge_endpoints(u, v, positions):
    x1, y1, w1, h1 = positions[u]
    x2, y2, w2, h2 = positions[v]
    cx1, cy1 = x1 + w1 / 2, y1 + h1 / 2
    cx2, cy2 = x2 + w2 / 2, y2 + h2 / 2
    if cx1 < cx2:
        return x1 + w1, cy1, x2, cy2
    return x1, cy1, x2 + w2, cy2


# ---- matplotlib rendering (for PDF/PNG) ----
def _patch(shape, cx, cy, w, h, fill):
    if shape == "circle":
        return Ellipse((cx, cy), w, w, facecolor=fill, edgecolor="#333", lw=1.2)
    if shape == "ellipse":
        return Ellipse((cx, cy), w * 1.1, h * 0.7, facecolor=fill, edgecolor="#333", lw=1.2)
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
    rt = _norm_rel(r.get("type"))
    bidirectional = r.get("direction") == "bidirectional"
    if rt in ("inhibition",):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6)
        px, py = -uy, ux
        b = 8.0
        ax.plot([p2[0] - px * b, p2[0] + px * b], [p2[1] - py * b, p2[1] + py * b], color="#333", lw=2.5)
    elif rt in ("binding",):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6)
        ax.add_patch(Circle(p2, radius=4, facecolor="#333", edgecolor="none"))
    elif rt in ("contains",):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333", lw=1.6)
        ax.add_patch(Polygon([(p2[0], p2[1] - 5), (p2[0] + 5, p2[1]), (p2[0], p2[1] + 5), (p2[0] - 5, p2[1])],
                             closed=True, facecolor="#fff", edgecolor="#333", lw=1.2))
    else:
        style = "<->" if bidirectional else "-|>"
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, color="#333", lw=1.6,
                                     shrinkA=0, shrinkB=0, mutation_scale=14))
    if r.get("label"):
        mx, my = (sx + tx) / 2, (sy + ty) / 2 - 8
        ax.text(mx, my, r["label"], ha="center", va="center", fontsize=8, color="#333")


def draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, legend, out_pdf, out_png, dpi):
    fig = plt.figure(figsize=(canvas_w / 96, canvas_h / 96))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(canvas_h, 0)  # y-down to match SVG coordinates
    ax.axis("off")
    for r in relations:
        _draw_edge_mp(ax, r, positions)
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        ax.add_patch(_patch(e.get("shape", "rounded"), cx, cy, w, h, fill))
        ax.text(cx, cy, e.get("label", ""), ha="center", va="center", fontsize=10, color="#111")
    if spec.get("legend"):
        lx, ly = 30.0, canvas_h - 24.0
        for it in spec["legend"].get("items", []):
            ax.add_patch(Rectangle((lx, ly - 7), 14, 14, facecolor=it.get("color", "#4F81BD"),
                                   edgecolor="#333", lw=1))
            ax.text(lx + 20, ly, it.get("label", ""), ha="left", va="center", fontsize=9, color="#111")
            lx += 14 + len(it.get("label", "")) * 5.4 + 28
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
    for r in relations:
        if r.get("from") not in eids or r.get("to") not in eids:
            print("ERROR: relation %s references unknown entity" % r.get("id"), file=sys.stderr)
            sys.exit(1)

    positions, nat_w, nat_h = layout(entities, relations)
    # scale to the target physical width (default 174 mm at 96 px/inch)
    width_mm = (spec.get("canvas") or {}).get("width_mm", 174)
    target_w = width_mm / 25.4 * 96
    scale = target_w / nat_w
    positions = _scale(positions, scale)
    canvas_w, canvas_h = nat_w * scale, nat_h * scale

    # ---- hand-written layered editable SVG ----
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
    edge_parts = []
    for r in relations:
        u, v = r["from"], r["to"]
        sx, sy, tx, ty = edge_endpoints(u, v, positions)
        rt = _norm_rel(r.get("type"))
        m_end, m_start = REL_MARKERS.get(rt, REL_MARKERS["generic"])
        if r.get("direction") == "bidirectional":
            m_start = m_end
        attrs = 'x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6"' % (sx, sy, tx, ty)
        if m_end:
            attrs += ' marker-end="url(#%s)"' % m_end
        if m_start:
            attrs += ' marker-start="url(#%s)"' % m_start
        edge_parts.append('<line %s/>' % attrs)
        if r.get("label"):
            edge_parts.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="10" '
                              'fill="#333">%s</text>' % ((sx + tx) / 2, (sy + ty) / 2 - 6, args.font, escape_text(r["label"])))
    node_parts, label_parts = [], []
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        node_parts.append(_shape_svg(e.get("shape", "rounded"), cx, cy, w, h, fill, "#333333"))
        label_parts.append('<text x="%g" y="%g" text-anchor="middle" dominant-baseline="middle" '
                           'font-family="%s" font-size="12" fill="#111">%s</text>'
                           % (cx, cy + 1, args.font, escape_text(e.get("label", ""))))
    legend_parts = ['<g id="legend">']
    if spec.get("legend"):
        lx, ly = 30.0, canvas_h - 24.0
        for it in spec["legend"].get("items", []):
            legend_parts.append('<g transform="translate(%g,%g)"><rect x="0" y="-7" width="14" height="14" '
                                'rx="3" fill="%s" stroke="#333" stroke-width="1"/><text x="20" y="5" '
                                'font-family="%s" font-size="11" fill="#111">%s</text></g>'
                                % (lx, ly, it.get("color", "#4F81BD"), args.font, escape_text(it.get("label", ""))))
            lx += 14 + len(it.get("label", "")) * 6.2 + 28
    legend_parts.append('</g>')
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g" '
           'font-family="%s">\n' % (canvas_w, canvas_h, canvas_w, canvas_h, args.font)
           + markers
           + '<g id="edges">\n' + "\n".join(edge_parts) + "\n</g>\n"
           + '<g id="nodes">\n' + "\n".join(node_parts) + "\n</g>\n"
           + '<g id="labels">\n' + "\n".join(label_parts) + "\n</g>\n"
           + "\n".join(legend_parts) + "\n</svg>\n")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)

    # ---- PDF/PNG via matplotlib (same layout) ----
    draw_matplotlib(spec, positions, canvas_w, canvas_h, entities, relations, legend,
                    args.pdf, args.png, args.dpi)

    report = {
        "output": args.out,
        "canvas": {"width_px": round(canvas_w, 1), "height_px": round(canvas_h, 1),
                   "width_mm": width_mm},
        "entities": len(entities), "relations": len(relations),
        "layers": assign_layers(entities, relations),
        "positions": {k: {"x": round(v[0], 1), "y": round(v[1], 1)} for k, v in positions.items()},
    }
    rpath = args.report or args.out + ".report.json"
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("Wrote %s (%d entities, %d relations)" % (args.out, len(entities), len(relations)))
    if args.pdf:
        print("Wrote PDF -> %s" % args.pdf)
    if args.png:
        print("Wrote PNG -> %s" % args.png)


if __name__ == "__main__":
    main()
