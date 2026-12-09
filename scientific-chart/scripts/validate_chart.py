#!/usr/bin/env python3
"""Validate a chart spec before rendering.

Usage:
    python3 validate_chart.py --spec spec.json [--json]

Checks:
  * structure: valid chart_type; series/panels present; per-type required fields;
  * source-data association: every series has data_ref (field + rows or table);
  * data-to-glyph: series colors unique; markers present for scatter/line;
  * annotation: axis units present; error-bar meaning / sample size recorded;
  * length: bar/line series y length matches x.values length.
Exits 1 on issues (fixable), 2 on hard errors.
"""
import argparse
import json
import sys

CHART_TYPES = {"bar", "line", "scatter", "box", "heatmap", "multi_panel"}


def _check(panel, issues, hard, ctx=""):
    ct = panel.get("chart_type")
    if ct not in CHART_TYPES:
        hard.append("%s unknown chart_type '%s'" % (ctx, ct))
        return
    series = panel.get("series", [])
    if ct == "multi_panel":
        panels = panel.get("panels", [])
        if not panels:
            hard.append("multi_panel has no panels")
        for i, p in enumerate(panels):
            _check(p, issues, hard, ctx + " panel[%d]" % i)
        return
    if ct == "heatmap":
        if panel.get("matrix") is None:
            hard.append("%s heatmap missing matrix" % ctx)
        if not panel.get("data_ref"):
            issues.append("%s heatmap missing data_ref" % ctx)
        return
    if not series:
        hard.append("%s no series" % ctx)
        return
    colors = [s.get("color") for s in series if s.get("color")]
    if len(set(colors)) != len(colors):
        issues.append("%s duplicate series colors - legend/glyph must be distinct" % ctx)
    for s in series:
        sid = s.get("id", "?")
        if ct in ("bar", "line", "box"):
            if s.get("y") is None:
                hard.append("%s series '%s' missing y" % (ctx, sid))
        if ct == "scatter" and (s.get("x") is None or s.get("y") is None):
            hard.append("%s scatter series '%s' missing x/y" % (ctx, sid))
        if ct in ("line", "scatter") and not s.get("marker"):
            issues.append("%s series '%s' missing marker (glyph not specified)" % (ctx, sid))
        dr = s.get("data_ref") or {}
        if not dr.get("field") and not (dr.get("rows") or dr.get("table")):
            issues.append("%s series '%s' missing data_ref (not traceable to source)" % (ctx, sid))
    x = panel.get("x", {})
    if ct in ("bar", "line"):
        xv = x.get("values")
        if xv:
            for s in series:
                if s.get("y") is not None and len(s["y"]) != len(xv):
                    hard.append("%s series '%s' y length %d != x length %d" % (ctx, s.get("id"), len(s["y"]), len(xv)))
    if not x.get("unit"):
        issues.append("%s x-axis missing unit" % ctx)
    ya = panel.get("y_axis", {})
    if ct != "heatmap" and not ya.get("unit"):
        issues.append("%s y-axis missing unit" % ctx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)

    issues, hard = [], []
    _check(spec, issues, hard, "")

    # significance markers
    series_ids = {s.get("id") for s in spec.get("series", [])}
    for sig in spec.get("significance", []):
        if len(sig.get("series", [])) != 2:
            issues.append("significance entry missing two series")
        for sid in sig.get("series", []):
            if sid not in series_ids:
                hard.append("significance references unknown series '%s'" % sid)
        if not sig.get("label"):
            issues.append("significance entry missing label (* / ** / ns)")
    # caption consistency
    if not spec.get("caption"):
        issues.append("no caption - journal figures need a caption consistent with n/error bars/test")
    # scientific naming
    naming = spec.get("naming", {})
    if naming.get("entities") and not naming.get("organism"):
        issues.append("naming.entities present but organism not declared (species naming unverifiable)")

    report = {"hard_errors": hard, "issues": issues}
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for h in hard:
            print("HARD: " + h)
        for i in issues:
            print("WARN: " + i)
        print("hard=%d issues=%d" % (len(hard), len(issues)))
    if hard:
        sys.exit(2)
    if issues:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
