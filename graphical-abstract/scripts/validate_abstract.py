#!/usr/bin/env python3
"""Validate a graphical abstract spec JSON.

Checks panel-keypoint mapping (role/keypoint + figure vs caption), data encoding
(channel/field/unit/min-max + entity encoding references), and entity/relation references.
Exit 0 = no hard errors; exit 2 = hard errors.

Usage:
    python3 validate_abstract.py --spec abstract.json [--json]
"""
import argparse
import json
import sys

ROLES = {"question", "method", "result", "conclusion"}
CHANNELS = {"color", "brightness", "length", "area"}
REL_TYPES = {"arrow", "inhibit", "contain", "causal"}


def _luminance(hexc):
    """Relative luminance of a #RRGGBB color (grayscale-print readability proxy)."""
    h = (hexc or "").lstrip("#")
    if len(h) != 6:
        return None
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return None
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    panels = spec.get("panels", [])
    entities = spec.get("entities", [])
    relations = spec.get("relations", [])
    encodings = spec.get("data_encoding", [])
    issues, hard = [], []

    pids = {p["id"] for p in panels}
    eids = {e["id"] for e in entities}
    enc_fields = {d["field"] for d in encodings}

    # panels
    seen_roles = set()
    for p in panels:
        if p.get("role") not in ROLES:
            hard.append("panel %s unknown role '%s'" % (p.get("id"), p.get("role")))
        else:
            seen_roles.add(p["role"])
        if not p.get("keypoint"):
            issues.append("panel %s missing keypoint" % p.get("id"))
        if not p.get("caption_only"):
            issues.append("panel %s missing caption_only (figure vs caption division)" % p.get("id"))
    if not seen_roles:
        hard.append("no panels with role")
    if "result" not in seen_roles:
        issues.append("no result panel (graphical abstract needs a core result)")

    # data encoding
    enc_range = {}
    for d in encodings:
        if d.get("channel") not in CHANNELS:
            hard.append("data_encoding channel '%s' invalid" % d.get("channel"))
        if not d.get("field") or not d.get("unit"):
            hard.append("data_encoding missing field/unit")
        if d.get("min", 0) >= d.get("max", 1):
            issues.append("data_encoding '%s' min>=max" % d.get("field"))
        enc_range[d.get("field")] = (d.get("min"), d.get("max"))

    # entities
    for e in entities:
        eid = e.get("id")
        if e.get("panel") not in pids:
            hard.append("entity '%s' references unknown panel '%s'" % (eid, e.get("panel")))
        enc = e.get("encoding") or {}
        if enc.get("field"):
            if enc["field"] not in enc_fields:
                hard.append("entity '%s' encoding field '%s' not in data_encoding" % (eid, enc["field"]))
            if enc.get("value") is None:
                issues.append("entity '%s' encoding missing value" % eid)
            else:
                mn, mx = enc_range.get(enc["field"], (None, None))
                if mn is not None and mx is not None and not (mn <= enc["value"] <= mx):
                    issues.append("entity '%s' encoding value %s outside [%s, %s] of '%s' "
                                  "(legend/colorbar will not match the value label)"
                                  % (eid, enc["value"], mn, mx, enc["field"]))
        if not (e.get("source") or {}).get("ref"):
            issues.append("entity '%s' has no source ref" % eid)

    # relations
    edge_types = {}
    for r in relations:
        rid = r.get("id", "<no-id>")
        if r.get("from") not in eids or r.get("to") not in eids:
            hard.append("relation %s references unknown entity" % rid)
        if r.get("type") not in REL_TYPES:
            issues.append("relation %s missing/invalid type (arrow/inhibit/contain/causal)" % rid)
        if not (r.get("source") or {}).get("ref"):
            issues.append("relation %s has no source ref (direction/causality not verifiable)" % rid)
        key = (r.get("from"), r.get("to"))
        t = r.get("type")
        if key in edge_types:
            prev = edge_types[key]
            neg = {"inhibit"}
            pos = {"arrow", "causal"}
            if (t in neg and prev in pos) or (t in pos and prev in neg):
                issues.append("relation '%s'->'%s' has conflicting types (%s vs %s) — check direction/causality"
                              % (key[0], key[1], prev, t))
        edge_types[key] = t

    # legend ↔ entity category consistency (fallback color means category not in legend)
    legend_items = (spec.get("legend") or {}).get("items") or []
    legend_cats = {it.get("category") for it in legend_items}
    for e in entities:
        cat = e.get("category")
        if cat and legend_cats and cat not in legend_cats:
            issues.append("entity '%s' category '%s' not in legend.items (falls back to default color)"
                          % (e.get("id"), cat))

    # grayscale-print distinguishability of categorical legend colors
    lum = {}
    for it in legend_items:
        c = it.get("color")
        if c:
            L = _luminance(c)
            if L is not None:
                lum[it.get("category") or c] = (L, c)
    cats = list(lum.items())
    for i in range(len(cats)):
        for j in range(i + 1, len(cats)):
            if abs(cats[i][1][0] - cats[j][1][0]) < 0.05:
                issues.append("legend colors '%s' and '%s' may be indistinguishable in grayscale print"
                              % (cats[i][1][1], cats[j][1][1]))

    # caption
    if not spec.get("caption"):
        issues.append("no caption (figure-caption division required)")

    report = {"hard_errors": hard, "issues": issues, "counts":
              {"panels": len(panels), "entities": len(entities), "relations": len(relations),
               "data_encoding": len(encodings)}}
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print("hard=%d issues=%d" % (len(hard), len(issues)))
        for h in hard:
            print("  [HARD]", h)
        for i in issues:
            print("  [warn]", i)
    sys.exit(2 if hard else 0)


if __name__ == "__main__":
    main()
