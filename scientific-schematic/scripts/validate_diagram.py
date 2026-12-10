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

REL_TYPES = {"activation", "activates", "inhibition", "inhibits", "represses", "suppresses",
             "binding", "binds", "interacts", "contains", "part_of", "conversion", "converts",
             "transport", "regulates", "generic"}
DIRECTIONS = {"forward", "backward", "bidirectional", "unknown"}

# bilingual polarity keywords; only activation/inhibition are directional enough for
# high-signal automated checking (the rubric's #1 failure: 抑制画成激活).
ACTIVATION_WORDS = ["activates", "activate", "activation", "induces", "induce", "promotes",
                    "promote", "upregulates", "up-regulates", "stimulates", "stimulate",
                    "enhances", "enhance", "drives", "increases", "increase",
                    "激活", "促进", "诱导", "上调", "活化", "增强", "提高", "驱动"]
INHIBITION_WORDS = ["inhibits", "inhibit", "inhibition", "represses", "repress", "suppresses",
                    "suppress", "downregulates", "down-regulates", "decreases", "decrease",
                    "blocks", "block", "attenuates", "attenuate", "reduces", "reduce", "impairs",
                    "抑制", "阻断", "下调", "失活", "降低", "减弱", "削弱"]


def _norm_rel(t):
    return (t or "").strip().lower().replace("-", "").replace(" ", "_")


def _rel_group(t):
    t = _norm_rel(t)
    if t in ("activation", "activates"):
        return "activation"
    if t in ("inhibition", "inhibits", "represses", "suppresses"):
        return "inhibition"
    if t in ("binding", "binds", "interacts"):
        return "binding"
    if t in ("contains", "part_of"):
        return "contains"
    if t in ("conversion", "converts"):
        return "conversion"
    if t == "transport":
        return "transport"
    return None  # regulates/generic: ambiguous, skip keyword check


def _has_any(text, words):
    return any(w in text for w in words)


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
    elab = {}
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
        elab[eid] = e.get("label", "")
        if not e.get("label"):
            issues.append("entity '%s' missing label" % eid)
        if not (e.get("source") or {}).get("ref"):
            issues.append("entity '%s' missing source.ref (untraceable)" % eid)

    for r in relations:
        rid = r.get("id")
        if not rid:
            hard.append("relation missing id")
        if r.get("from") not in eids:
            hard.append("relation '%s' from '%s' not in entities" % (rid, r.get("from")))
        if r.get("to") not in eids:
            hard.append("relation '%s' to '%s' not in entities" % (rid, r.get("to")))
        if r.get("from") == r.get("to"):
            issues.append("relation '%s' is a self-loop (from==to)" % rid)
        if _norm_rel(r.get("type")) not in REL_TYPES:
            hard.append("relation '%s' unknown type '%s'" % (rid, r.get("type")))
        if (r.get("direction") or "").lower() not in DIRECTIONS:
            issues.append("relation '%s' unknown direction '%s'" % (rid, r.get("direction")))
        if not (r.get("source") or {}).get("ref"):
            issues.append("relation '%s' missing source.ref (untraceable)" % rid)

        # polarity: relation type must not contradict the source verbatim wording
        # (check verbatim only; the relation's own label mirrors the type and would mask errors)
        text = ((r.get("source") or {}).get("verbatim", "") or "").lower()
        grp = _rel_group(r.get("type"))
        if grp == "activation" and _has_any(text, INHIBITION_WORDS) and not _has_any(text, ACTIVATION_WORDS):
            issues.append("relation '%s': type=activation but wording suggests inhibition" % rid)
        if grp == "inhibition" and _has_any(text, ACTIVATION_WORDS) and not _has_any(text, INHIBITION_WORDS):
            issues.append("relation '%s': type=inhibition but wording suggests activation" % rid)

        # upstream/downstream order: verbatim should list from-label before to-label
        vtxt = (r.get("source") or {}).get("verbatim", "")
        fl, tl = elab.get(r.get("from"), ""), elab.get(r.get("to"), "")
        if vtxt and fl and tl and fl != tl and len(fl) >= 3 and len(tl) >= 3:
            v = vtxt.lower()
            fi, ti = v.find(fl.lower()), v.find(tl.lower())
            if fi != -1 and ti != -1 and ti < fi:
                issues.append("relation '%s': verbatim lists '%s' before '%s' (check from/to direction)"
                              % (rid, tl, fl))

    # containment must be acyclic (contains/part_of)
    contains = [(r.get("from"), r.get("to")) for r in relations
                if _norm_rel(r.get("type")) in ("contains", "part_of")]
    if contains:
        def _has_cycle(edges):
            adj = {}
            for a, b in edges:
                adj.setdefault(a, []).append(b)
            visiting, visited = set(), set()
            def dfs(n):
                if n in visiting:
                    return True
                if n in visited:
                    return False
                visiting.add(n)
                for m in adj.get(n, []):
                    if dfs(m):
                        return True
                visiting.discard(n); visited.add(n)
                return False
            return any(dfs(n) for n in list(adj))
        if _has_cycle(contains):
            issues.append("contains/part_of relations form a cycle (containment must be acyclic)")

    # legend-data consistency
    legend_cats = [it.get("category") for it in legend_items]
    if len(set(legend_cats)) != len(legend_cats):
        issues.append("duplicate legend category")
    colors = [it.get("color") for it in legend_items if it.get("color")]
    if len(set(colors)) != len(colors):
        issues.append("duplicate legend colors - each category needs a distinct color")
    shapes = [it.get("shape") for it in legend_items if it.get("shape")]
    if len(set(shapes)) != len(shapes):
        issues.append("duplicate legend shapes - each category needs a distinct shape")

    used_cats = {e.get("category") for e in entities if e.get("category")}
    for cat in used_cats:
        if cat not in legend_cats:
            issues.append("entity category '%s' has no legend item" % cat)
    for cat in legend_cats:
        if cat not in used_cats:
            issues.append("legend category '%s' is never used by any entity" % cat)

    # an entity that pins its own shape must agree with its category's legend shape
    legend_by_cat = {it.get("category"): it for it in legend_items if it.get("category")}
    for e in entities:
        cat, eshape = e.get("category"), e.get("shape")
        lshape = (legend_by_cat.get(cat) or {}).get("shape") if cat else None
        if cat and eshape and lshape and eshape != lshape:
            issues.append("entity '%s' shape '%s' != legend shape '%s' for category '%s'"
                          % (e.get("id"), eshape, lshape, cat))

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
