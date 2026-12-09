#!/usr/bin/env python3
"""Validate an entity-relation schematic spec before rendering.

Usage:
    python3 validate_diagram.py --spec spec.json [--json]

Checks:
  * structural: unique entity ids, relations reference existing entities;
  * evidence: every entity and relation has a source.ref (traceability);
  * legend-data consistency: every entity category has a legend item; legend colors are
    unique; and when data.categories is present, legend categories match one-to-one.
Exits 1 on issues (fixable), 2 on hard schema errors.
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)

    issues = []
    hard = []

    entities = spec.get("entities", [])
    relations = spec.get("relations", [])
    legend_items = spec.get("legend", {}).get("items", [])
    data_cats = spec.get("data", {}).get("categories", [])

    if not entities:
        hard.append("no entities")
    if not relations:
        issues.append("no relations - a schematic needs at least one edge")

    eids = []
    seen = set()
    for e in entities:
        eid = e.get("id")
        if not eid:
            hard.append("entity missing id")
            continue
        if eid in seen:
            issues.append("duplicate entity id '%s'" % eid)
        seen.add(eid)
        eids.append(eid)
        if not e.get("label"):
            issues.append("entity '%s' missing label" % eid)
        if not (e.get("source") or {}).get("ref"):
            issues.append("entity '%s' missing source.ref (untraceable)" % eid)

    for r in relations:
        if not r.get("id"):
            hard.append("relation missing id")
        if r.get("from") not in eids:
            hard.append("relation '%s' from '%s' not in entities" % (r.get("id"), r.get("from")))
        if r.get("to") not in eids:
            hard.append("relation '%s' to '%s' not in entities" % (r.get("id"), r.get("to")))
        if not (r.get("source") or {}).get("ref"):
            issues.append("relation '%s' missing source.ref (untraceable)" % r.get("id"))

    # legend-data consistency
    legend_cats = [it.get("category") for it in legend_items]
    if len(set(legend_cats)) != len(legend_cats):
        issues.append("duplicate legend category")
    colors = [it.get("color") for it in legend_items if it.get("color")]
    if len(set(colors)) != len(colors):
        issues.append("duplicate legend colors - each category needs a distinct color")

    used_cats = {e.get("category") for e in entities if e.get("category")}
    for cat in used_cats:
        if cat not in legend_cats:
            issues.append("entity category '%s' has no legend item" % cat)
    for cat in legend_cats:
        if cat not in used_cats:
            issues.append("legend category '%s' is never used by any entity" % cat)

    if data_cats:
        if set(data_cats) != set(legend_cats):
            issues.append("data.categories %s != legend categories %s - legend must map 1:1 to data"
                          % (sorted(data_cats), sorted(legend_cats)))

    report = {
        "entities": len(entities),
        "relations": len(relations),
        "legend_items": len(legend_items),
        "data_categories": data_cats,
        "hard_errors": hard,
        "issues": issues,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for h in hard:
            print("HARD: " + h)
        for i in issues:
            print("WARN: " + i)
        print("entities=%d relations=%d legend=%d hard=%d issues=%d"
              % (len(entities), len(relations), len(legend_items), len(hard), len(issues)))

    if hard:
        sys.exit(2)
    if issues:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
