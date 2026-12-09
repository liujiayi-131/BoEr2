#!/usr/bin/env python3
"""Redraw a chart from paper data (table/text values), for figures that may be redrawn.

Usage:
    python3 redraw_chart.py --spec chart.json --out chart.png
    # chart.json:
    # {"type":"line|bar|scatter|errorbar","title":"...","x_label":"...","y_label":"...",
    #  "x":[280,300,320],"series":[{"label":"New","y":[82,88,85],"yerr":[2,2,2]}]}

Rules: data must come from the paper's table/text (do not fabricate); record the source
in the outline evidence. Exits nonzero if matplotlib is missing or the spec is invalid.
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="chart spec JSON file")
    ap.add_argument("--out", required=True, help="output PNG path")
    args = ap.parse_args()

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("ERROR: matplotlib is required. Install with: pip install matplotlib", file=sys.stderr)
        sys.exit(2)

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)

    ctype = spec.get("type", "line")
    x = spec.get("x")
    series = spec.get("series", [])
    if x is None or not series:
        print("ERROR: chart spec needs 'x' and 'series'", file=sys.stderr)
        sys.exit(1)

    # pick a CJK-capable font if title has CJK and one is available
    try:
        from matplotlib import font_manager
        for name in ("Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei", "Arial Unicode MS"):
            if any(name.lower() in f.name.lower() for f in font_manager.fontManager.ttflist):
                plt.rcParams["font.sans-serif"] = [name]
                break
        plt.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass

    fig, ax = plt.subplots(figsize=(6, 3.6), dpi=150)
    for s in series:
        y = s.get("y")
        yerr = s.get("yerr")
        label = s.get("label")
        if ctype == "bar":
            # simple grouped bar: draw each series as its own bars offset by index
            import numpy as np
            xi = np.arange(len(x)) if x else np.arange(len(y))
            ax.bar(xi, y, label=label)
        elif ctype == "errorbar":
            ax.errorbar(x, y, yerr=yerr, label=label, marker="o", capsize=3)
        elif ctype == "scatter":
            ax.scatter(x, y, label=label)
        else:  # line
            ax.plot(x, y, marker="o", label=label)

    if spec.get("title"):
        ax.set_title(spec["title"], fontsize=10)
    if spec.get("x_label"):
        ax.set_xlabel(spec["x_label"])
    if spec.get("y_label"):
        ax.set_ylabel(spec["y_label"])
    if any(s.get("label") for s in series):
        ax.legend(fontsize=8)
    ax.grid(alpha=0.3, linestyle="--")
    fig.tight_layout()
    fig.savefig(args.out)
    plt.close(fig)
    print("Wrote chart -> %s" % args.out)


if __name__ == "__main__":
    main()
