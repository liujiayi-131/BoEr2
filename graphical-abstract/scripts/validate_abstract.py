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
    for d in encodings:
        if d.get("channel") not in CHANNELS:
            hard.append("data_encoding channel '%s' invalid" % d.get("channel"))
        if not d.get("field") or not d.get("unit"):
            hard.append("data_encoding missing field/unit")
        if d.get("min", 0) >= d.get("max", 1):
            issues.append("data_encoding '%s' min>=max" % d.get("field"))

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
        if not (e.get("source") or {}).get("ref"):
            issues.append("entity '%s' has no source ref" % eid)

    # relations
    for r in relations:
        rid = r.get("id", "<no-id>")
        if r.get("from") not in eids or r.get("to") not in eids:
            hard.append("relation %s references unknown entity" % rid)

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
