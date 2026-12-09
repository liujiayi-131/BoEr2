#!/usr/bin/env python3
"""Render an entity-relation schematic (JSON) to a layered, editable SVG.

Usage:
    python3 render_schematic.py --spec spec.json --out figure.svg

The spec follows assets/entity-relation-schema.json: entities (label/type/category/
color/shape/source), relations (from/to/type/direction/source), legend items, optional
data categories.

The SVG is a genuine editable source:
  * entities/edges/labels/legend are in separate <g> layer groups;
  * text is <text> elements (not paths) with a replaceable font-family;
  * arrow heads / T-bars / dots are <marker> defs so edge styles stay editable.

Layout is a layered (left-to-right topological) placement; positions are recorded in the
returned report so they can be re-verified. Exits nonzero on schema errors.
"""
import argparse
import json
import os
import sys
from html import escape


# shape -> svg generator; each returns the inner <g> markup for one node
def _rect(x, y, w, h, rx, fill, stroke):
    return ('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" ry="%g" '
            'fill="%s" stroke="%s" stroke-width="1.2"/>' % (x, y, w, h, rx, rx, fill, stroke))


def _ellipse(cx, cy, rx, ry, fill, stroke):
    return ('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" stroke="%s" stroke-width="1.2"/>'
            % (cx, cy, rx, ry, fill, stroke))


def _polygon(points, fill, stroke):
    pts = " ".join("%g,%g" % p for p in points)
    return '<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.2"/>' % (pts, fill, stroke)


def _diamond(cx, cy, rx, ry, fill, stroke):
    return _polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)], fill, stroke)


def _hexagon(cx, cy, rx, ry, fill, stroke):
    pts = [(cx + rx, cy), (cx + rx / 2, cy + ry), (cx - rx / 2, cy + ry),
           (cx - rx, cy), (cx - rx / 2, cy - ry), (cx + rx / 2, cy - ry)]
    return _polygon(pts, fill, stroke)


# relation type -> (marker_end, marker_start) marker ids
REL_MARKERS = {
    "activation": ("arrow", None),
    "activates": ("arrow", None),
    "inhibition": ("bar", None),
    "inhibits": ("bar", None),
    "binding": ("dot", None),
    "binds": ("dot", None),
    "conversion": ("arrow", None),
    "converts": ("arrow", None),
    "transport": ("arrow", None),
    "regulates": ("arrow", None),
    "contains": ("diamond", None),
    "part_of": ("diamond", None),
    "generic": ("arrow", None),
}


def _norm_rel(t):
    return (t or "generic").lower().replace(" ", "_").replace("-", "_")


def node_size(label, shape):
    chars = len(label or "")
    w = max(44, chars * 7.0 + 28)
    h = 34.0 if shape not in ("circle", "ellipse") else max(44, w)
    if shape == "circle":
        h = w
    if shape == "diamond":
        w *= 1.35
    return w, h


def escape_text(t):
    return escape(str(t), quote=False)


def assign_layers(entities, relations):
    """Topological (longest-path) layering with cycle breaking. Returns {id: layer}."""
    eids = {e["id"] for e in entities}
    succ = {}
    indeg = {eid: 0 for eid in eids}
    for r in relations:
        f, t = r.get("from"), r.get("to")
        if f not in eids or t not in eids:
            continue
        succ.setdefault(f, []).append(t)
        indeg[t] = indeg.get(t, 0) + 1
    layer = {}
    # roots
    queue = [eid for eid in eids if indeg.get(eid, 0) == 0]
    for eid in queue:
        layer[eid] = 0
    seen = set(queue)
    idx = 0
    while idx < len(queue):
        u = queue[idx]; idx += 1
        for v in succ.get(u, []):
            layer[v] = max(layer.get(v, 0), layer.get(u, 0) + 1)
            indeg[v] -= 1
            if indeg[v] == 0 and v not in seen:
                seen.add(v); queue.append(v)
    # cycle remainder: assign to the max existing layer
    rest = [eid for eid in eids if eid not in layer]
    max_l = max(layer.values()) if layer else 0
    for eid in rest:
        layer[eid] = max_l + 1
    return layer


def layout(entities, relations):
    layers = assign_layers(entities, relations)
    order = sorted(layers.items(), key=lambda kv: (kv[1], kv[0]))
    by_layer = {}
    for eid, l in order:
        by_layer.setdefault(l, []).append(eid)
    sizes = {e["id"]: node_size(e.get("label", ""), e.get("shape", "rounded")) for e in entities}
    positions = {}
    x = 30.0
    col_gap = 44.0
    row_gap = 26.0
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
    canvas_w = x + 20.0
    return positions, canvas_w, canvas_h


def node_shape_markup(shape, cx, cy, w, h, fill, stroke):
    rx, ry = w / 2, h / 2
    if shape == "circle":
        return _ellipse(cx, cy, rx, ry, fill, stroke)
    if shape == "ellipse":
        return _ellipse(cx, cy, rx * 1.1, ry * 0.7, fill, stroke)
    if shape == "diamond":
        return _diamond(cx, cy, rx, ry, fill, stroke)
    if shape == "hexagon":
        return _hexagon(cx, cy, rx, ry, fill, stroke)
    if shape == "rect":
        return _rect(cx - rx, cy - ry, w, h, 2, fill, stroke)
    return _rect(cx - rx, cy - ry, w, h, 10, fill, stroke)  # rounded default


def edge_endpoints(pos_u, pos_v, positions):
    """Return (x1,y1,x2,y2) from the facing edges of the two node boxes."""
    x1, y1, w1, h1 = positions[pos_u]
    x2, y2, w2, h2 = positions[pos_v]
    cx1, cy1 = x1 + w1 / 2, y1 + h1 / 2
    cx2, cy2 = x2 + w2 / 2, y2 + h2 / 2
    # left-to-right: start at right edge of u, end at left edge of v
    if cx1 < cx2:
        sx, sy = x1 + w1, cy1
        tx, ty = x2, cy2
    else:
        sx, sy = x1, cy1
        tx, ty = x2 + w2, cy2
    return sx, sy, tx, ty


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--font", default="Arial, Helvetica, sans-serif")
    ap.add_argument("--report", default=None)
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

    positions, canvas_w, canvas_h = layout(entities, relations)

    # markers
    markers = (
        '<defs>\n'
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker>\n'
        '<marker id="bar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
        'markerHeight="8" orient="auto"><path d="M1,1 L1,9" stroke="#333" stroke-width="2.5"/></marker>\n'
        '<marker id="dot" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" '
        'markerHeight="6" orient="auto"><circle cx="5" cy="5" r="4" fill="#333"/></marker>\n'
        '<marker id="diamond" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="8" '
        'markerHeight="8" orient="auto"><path d="M0,5 L5,0 L10,5 L5,10 z" fill="#fff" stroke="#333"/></marker>\n'
        '</defs>\n'
    )

    # edges
    edge_parts = []
    for r in relations:
        u, v = r["from"], r["to"]
        sx, sy, tx, ty = edge_endpoints(u, v, positions)
        rt = _norm_rel(r.get("type"))
        marker_end, marker_start = REL_MARKERS.get(rt, REL_MARKERS["generic"])
        if r.get("direction") == "bidirectional":
            marker_start = marker_end
        attrs = ('x1="%g" y1="%g" x2="%g" y2="%g" stroke="#333" stroke-width="1.6"'
                 % (sx, sy, tx, ty))
        if marker_end:
            attrs += ' marker-end="url(#%s)"' % marker_end
        if marker_start:
            attrs += ' marker-start="url(#%s)"' % marker_start
        edge_parts.append('<line %s/>' % attrs)
        if r.get("label"):
            mx, my = (sx + tx) / 2, (sy + ty) / 2 - 6
            edge_parts.append(
                '<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="10" fill="#333">%s</text>'
                % (mx, my, args.font, escape_text(r["label"])))

    # nodes + labels
    node_parts, label_parts = [], []
    for e in entities:
        x, y, w, h = positions[e["id"]]
        cx, cy = x + w / 2, y + h / 2
        cat = e.get("category")
        fill = (legend.get(cat, {}) or {}).get("color") or e.get("color") or "#4F81BD"
        stroke = "#333333"
        node_parts.append(node_shape_markup(e.get("shape", "rounded"), cx, cy, w, h, fill, stroke))
        label_parts.append(
            '<text x="%g" y="%g" text-anchor="middle" dominant-baseline="middle" '
            'font-family="%s" font-size="12" fill="#111">%s</text>'
            % (cx, cy + 1, args.font, escape_text(e.get("label", ""))))

    # legend
    legend_parts = []
    if spec.get("legend"):
        lx, ly = 30.0, canvas_h - 24.0
        for it in spec["legend"].get("items", []):
            legend_parts.append(
                '<g transform="translate(%g,%g)"><rect x="0" y="-7" width="14" height="14" rx="3" '
                'fill="%s" stroke="#333" stroke-width="1"/><text x="20" y="5" font-family="%s" '
                'font-size="11" fill="#111">%s</text></g>'
                % (lx, ly, it.get("color", "#4F81BD"), args.font, escape_text(it.get("label", ""))))
            lx += 14 + len(it.get("label", "")) * 6.2 + 28
        legend_parts.insert(0, '<g id="legend">')
        legend_parts.append('</g>')

    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" '
        'viewBox="0 0 %g %g" font-family="%s">\n' % (canvas_w, canvas_h, canvas_w, canvas_h, args.font)
        + markers
        + '<g id="edges">\n' + "\n".join(edge_parts) + "\n</g>\n"
        + '<g id="nodes">\n' + "\n".join(node_parts) + "\n</g>\n"
        + '<g id="labels">\n' + "\n".join(label_parts) + "\n</g>\n"
        + "\n".join(legend_parts) + "\n"
        + "</svg>\n"
    )

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)

    report = {
        "output": args.out,
        "canvas": {"width": round(canvas_w, 1), "height": round(canvas_h, 1)},
        "entities": len(entities),
        "relations": len(relations),
        "layers": assign_layers(entities, relations),
        "positions": {k: {"x": round(v[0], 1), "y": round(v[1], 1)} for k, v in positions.items()},
    }
    rpath = args.report or args.out + ".report.json"
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("Wrote SVG -> %s (%d entities, %d relations)" % (args.out, len(entities), len(relations)))


if __name__ == "__main__":
    main()
