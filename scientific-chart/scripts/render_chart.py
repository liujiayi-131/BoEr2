#!/usr/bin/env python3
"""Render a source-value chart spec (JSON) to an editable SVG + a raster PNG, and emit a
source-data mapping report.

Usage:
    python3 render_chart.py --spec spec.json --out figure.svg --png figure.png \
        [--report data_mapping.json]

Chart types: bar, line, scatter, box, heatmap, multi_panel (see assets/chart-schema.json).
Every series carries color/marker (glyph) and data_ref {field, rows, table, unit}, so the
output can be traced back to source data. Exits nonzero on error.
"""
import argparse
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402

# CJK-capable font so Chinese labels don't render as boxes
_CJK = ["Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Serif CJK JP", "Droid Sans Fallback",
        "WenQuanYi Zen Hei", "SimHei", "Microsoft YaHei", "Source Han Sans SC"]
_avail = {f.name for f in fm.fontManager.ttflist}
for _f in _CJK:
    if _f in _avail:
        matplotlib.rcParams["font.family"] = _f
        break
matplotlib.rcParams["axes.unicode_minus"] = False
# editable text in SVG (text elements, not paths)
matplotlib.rcParams["svg.fonttype"] = "none"


def _mm_in(mm):
    return mm / 25.4


def _series_meta(s, x_values, mapping):
    mapping.append({
        "id": s.get("id", "?"),
        "label": s.get("label", ""),
        "color": s.get("color"),
        "marker": s.get("marker"),
        "linestyle": s.get("linestyle", "-"),
        "x_values": x_values if x_values is not None else s.get("x"),
        "values": s.get("y"),
        "yerr": s.get("yerr"),
        "data_ref": s.get("data_ref", {}),
    })


def _glyph_map(s, x_values, glyphs, n=None):
    """Record each glyph (bar/point) with its exact source cell — table/field/row — so the
    figure can be traced glyph-by-glyph back to the source data (bidirectional trace)."""
    y = s.get("y") or []
    n = len(y) if n is None else n
    dr = s.get("data_ref") or {}
    rows = dr.get("rows") or []
    xs = x_values if x_values is not None else s.get("x")
    for j in range(n):
        yv = y[j] if j < len(y) else None
        xv = xs[j] if isinstance(xs, (list, tuple)) and j < len(xs) else (j + 1)
        src = None
        if dr:
            src = {"table": dr.get("table"), "field": dr.get("field")}
            if isinstance(rows, list) and j < len(rows):
                src["row"] = rows[j]
        glyphs.append({"series": s.get("id", "?"), "x_value": xv, "value": yv, "source": src})


def _draw_significance(ax, spec, series, xs, bar_tops=None):
    """Draw significance brackets (bar: between two series at x_index; line/scatter: text
    label above the two series at x_index)."""
    sigs = spec.get("significance", [])
    if not sigs:
        return
    sindex = {s.get("id"): i for i, s in enumerate(series)}
    ymax = ax.get_ylim()[1] if ax.get_ylim()[1] else 1.0
    yrange = (ymax - ax.get_ylim()[0]) or 1.0
    for k, sig in enumerate(sigs):
        a, b = sig.get("series", [None, None])
        j = sig.get("x_index", 0)
        if a not in sindex or b not in sindex:
            continue
        ia, ib = sindex[a], sindex[b]
        label = sig.get("label", "*")
        if bar_tops is not None:
            x1, y1 = bar_tops.get((ia, j), (xs[j], series[ia].get("y", [0])[j]))
            x2, y2 = bar_tops.get((ib, j), (xs[j], series[ib].get("y", [0])[j]))
        else:
            x1 = x2 = xs[j]
            y1 = series[ia].get("y", [0])[j] if series[ia].get("y") else 0
            y2 = series[ib].get("y", [0])[j] if series[ib].get("y") else 0
        step = yrange * (0.06 + 0.05 * k)
        ytop = max(y1, y2) + step
        ax.plot([x1, x1, x2, x2], [y1 + step * 0.4, ytop, ytop, y2 + step * 0.4],
                color="#333", lw=1.0)
        ax.text((x1 + x2) / 2, ytop + yrange * 0.02, label, ha="center", va="bottom", fontsize=10)


def render_single(ax, spec, mapping, glyphs):
    """Render one panel (bar/line/scatter/box/heatmap) into ax; append glyph->data mapping."""
    ct = spec.get("chart_type", "bar")
    series = spec.get("series", [])
    x = spec.get("x", {})
    x_values = x.get("values")

    if ct == "bar":
        import numpy as np
        if not series:
            raise ValueError("bar chart needs series")
        n = len(x_values) if x_values else (len(series[0].get("y") or []) if series else 0)
        if n == 0:
            raise ValueError("bar chart needs x.values or series y")
        xs = np.arange(n)
        width = 0.8 / len(series)
        unit = spec.get("y_axis", {}).get("unit", "")

        def _vlabel(v):
            return ("%g %s" % (v, unit)).strip() if unit else "%g" % v

        bar_tops = {}
        for i, s in enumerate(series):
            y = s.get("y")
            if y is None or len(y) != n:
                raise ValueError("series '%s' y length must match x" % s.get("id"))
            pos = xs + i * width - (len(series) - 1) * width / 2
            bars = ax.bar(pos, y, width, yerr=s.get("yerr"), label=s.get("label"),
                          color=s.get("color"), capsize=3,
                          error_kw={"elinewidth": 1, "ecolor": "#333"})
            if spec.get("value_labels", True):
                ax.bar_label(bars, fmt=_vlabel, padding=2, fontsize=7.5, color="#333")
            for j, (px, yy) in enumerate(zip(pos, y)):
                bar_tops[(i, j)] = (px, yy)
            _series_meta(s, x_values, mapping)
            _glyph_map(s, x_values, glyphs, n)
        if x_values:
            ax.set_xticks(xs)
            ax.set_xticklabels([str(v) for v in x_values])
        _draw_significance(ax, spec, series, xs, bar_tops=bar_tops)
    elif ct == "line":
        import numpy as np
        n_pts = len(series[0].get("y") or []) if series else 0
        if isinstance(x_values, (list, tuple)) and x_values and all(isinstance(v, (int, float)) for v in x_values):
            xs = np.asarray(x_values, dtype=float)
        elif x_values:
            xs = np.arange(len(x_values))
        else:
            xs = np.arange(n_pts)
        for s in series:
            y = s.get("y")
            if y is None:
                raise ValueError("series '%s' missing y" % s.get("id"))
            if s.get("yerr") is not None:
                ax.errorbar(xs, y, yerr=s["yerr"], marker=s.get("marker", "o"),
                            color=s.get("color"), linestyle=s.get("linestyle", "-"),
                            label=s.get("label"), capsize=3)
            else:
                ax.plot(xs, y, marker=s.get("marker", "o"), color=s.get("color"),
                        linestyle=s.get("linestyle", "-"), label=s.get("label"))
            _series_meta(s, x_values, mapping)
            _glyph_map(s, x_values, glyphs, len(y))
        if x_values and not all(isinstance(v, (int, float)) for v in x_values):
            ax.set_xticks(range(len(x_values)))
            ax.set_xticklabels([str(v) for v in x_values])
        _draw_significance(ax, spec, series, xs)
    elif ct == "scatter":
        for s in series:
            if s.get("x") is None or s.get("y") is None:
                raise ValueError("scatter series '%s' needs x and y" % s.get("id"))
            ax.scatter(s["x"], s["y"], color=s.get("color"), marker=s.get("marker", "o"),
                       label=s.get("label"))
            _series_meta(s, None, mapping)
            _glyph_map(s, None, glyphs, len(s.get("y") or []))
        xs = series[0].get("x", range(len(series[0].get("y", [])))) if series else []
        _draw_significance(ax, spec, series, xs)
    elif ct == "box":
        from matplotlib.patches import Patch
        data = [s.get("y") for s in series]
        labels = [s.get("label", "") for s in series]
        colors = [s.get("color") for s in series]
        bp = ax.boxplot(data, labels=labels, patch_artist=True, showmeans=False)
        handles = []
        for patch, c, s in zip(bp["boxes"], colors, series):
            if c:
                patch.set_facecolor(c)
                handles.append(Patch(facecolor=c, edgecolor="#333", label=s.get("label", "")))
        if spec.get("legend", {}).get("show", True) and handles:
            ax.legend(handles=handles, loc=spec.get("legend", {}).get("position", "best"), frameon=False)
        for s in series:
            _series_meta(s, None, mapping)
    elif ct == "heatmap":
        m = spec.get("matrix")
        if m is None:
            raise ValueError("heatmap needs matrix")
        im = ax.imshow(m, aspect="auto", cmap=spec.get("cmap", "viridis"))
        col = spec.get("col_labels", [])
        row = spec.get("row_labels", [])
        ax.set_xticks(range(len(col))); ax.set_xticklabels([str(c) for c in col])
        ax.set_yticks(range(len(row))); ax.set_yticklabels([str(r) for r in row])
        if spec.get("colorbar", True):
            ax.figure.colorbar(im, ax=ax)
        mapping.append({"chart_type": "heatmap", "matrix": m, "row_labels": row,
                        "col_labels": col, "data_ref": spec.get("data_ref", {})})
        dr = spec.get("data_ref", {})
        for ri in range(len(m)):
            for ci in range(len(m[ri])):
                rlab = row[ri] if ri < len(row) else (ri + 1)
                clab = col[ci] if ci < len(col) else (ci + 1)
                glyphs.append({"heatmap_cell": [rlab, clab], "value": m[ri][ci],
                               "source": dr or None})
    else:
        raise ValueError("unknown chart_type '%s'" % ct)

    ax.set_xlabel(_label(x.get("label"), x.get("unit")))
    if ct != "heatmap":
        ax.set_ylabel(_label(spec.get("y_axis", {}).get("label", ""),
                             spec.get("y_axis", {}).get("unit", "")))
    if spec.get("title"):
        ax.set_title(spec["title"])
    if ct != "box" and series and spec.get("legend", {}).get("show", True):
        ax.legend(loc=spec.get("legend", {}).get("position", "best"), frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def _label(text, unit):
    if not text:
        return ""
    return "%s (%s)" % (text, unit) if unit else text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--png", default=None)
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)

    canvas = spec.get("canvas", {})
    w_in = _mm_in(canvas.get("width_mm", 174))
    h_in = _mm_in(canvas.get("height_mm", 90))
    export = spec.get("export", {})
    dpi = export.get("dpi", 600)

    mapping, glyphs = [], []
    if spec.get("chart_type") == "multi_panel":
        panels = spec.get("panels", [])
        n = len(panels)
        cols = int(n ** 0.5) or 1
        rows = (n + cols - 1) // cols
        fig, axes = plt.subplots(rows, cols, figsize=(w_in, h_in), squeeze=False)
        for ax, p in zip(axes.flat, panels):
            render_single(ax, p, mapping, glyphs)
        for ax in axes.flat[len(panels):]:
            ax.axis("off")
        fig.suptitle(spec.get("title", ""))
        fig.tight_layout()
    else:
        fig, ax = plt.subplots(figsize=(w_in, h_in))
        render_single(ax, spec, mapping, glyphs)
        fig.tight_layout()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    fig.savefig(args.out, format="svg", transparent=bool(export.get("transparent", False)))
    png_path = args.png
    if png_path:
        fig.savefig(png_path, format="png", dpi=dpi, transparent=bool(export.get("transparent", False)))
    if args.pdf:
        fig.savefig(args.pdf, format="pdf")
    plt.close(fig)

    rpath = args.report or args.out + ".mapping.json"
    report = {
        "output": args.out,
        "chart_type": spec.get("chart_type"),
        "series": mapping,
        "glyphs": glyphs,
        "x": spec.get("x", {}),
    }
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("Wrote %s (%s, %d series)" % (args.out, spec.get("chart_type"), len(mapping)))
    print("Mapping -> %s" % rpath)


if __name__ == "__main__":
    main()
