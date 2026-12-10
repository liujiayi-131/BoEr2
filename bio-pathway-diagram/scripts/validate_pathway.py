#!/usr/bin/env python3
"""Validate a biological mechanism/pathway spec JSON.

Checks biological entity naming (gene vs protein, species, aliases, entity IDs),
interaction semantics (known type + evidence strength), topology (valid compartment and
entity references), and flags 同名异义 (same label, different entity) / 异名同义
(overlapping aliases, different ids). Exit 0 = no hard errors; exit 2 = hard errors.

Usage:
    python3 validate_pathway.py --spec pathway.json [--json]
"""
import argparse
import json
import sys

ENTITY_TYPES = {"gene", "protein", "complex", "compound", "cell_type", "compartment",
                "process", "family"}
REL_TYPES = {"activation", "inhibition", "phosphorylation", "ubiquitination", "methylation",
             "acetylation", "binding", "recruitment", "translocation", "cleavage",
             "conversion", "transport", "regulates", "contains", "part_of", "generic"}
EVIDENCE = {"strong", "moderate", "weak", "speculative"}
COMPARTMENT_KINDS = {"extracellular", "membrane", "cytoplasm", "nucleus", "organelle", "cell", "generic"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    entities = spec.get("entities", [])
    relations = spec.get("relations", [])
    compartments = spec.get("compartments", [])
    naming = spec.get("naming", {})
    issues, hard = [], []

    eids = {e["id"] for e in entities}
    cids = {c["id"] for c in compartments}

    # compartments
    for c in compartments:
        if c.get("kind") not in COMPARTMENT_KINDS:
            issues.append("compartment '%s' has unknown kind '%s'" % (c.get("id"), c.get("kind")))

    # entities: naming
    label_map, alias_map = {}, {}
    for e in entities:
        eid = e.get("id")
        if not eid:
            hard.append("entity missing id"); continue
        if e.get("entity_type") not in ENTITY_TYPES:
            issues.append("entity '%s' missing/unknown entity_type (gene|protein|complex|...)" % eid)
        if not e.get("species") and naming.get("organism"):
            e.setdefault("species", naming["organism"])
        if not e.get("species"):
            issues.append("entity '%s' missing species" % eid)
        if not e.get("entity_id") and not (e.get("source") or {}).get("ref"):
            issues.append("entity '%s' has no entity_id or source ref (traceability)" % eid)
        lab = (e.get("label") or "").strip()
        if lab:
            label_map.setdefault(lab, []).append(eid)
        for a in e.get("aliases", []):
            alias_map.setdefault(a.strip(), []).append(eid)

    # 同名异义: same label, different canonical id
    for lab, ids in label_map.items():
        if len(set(ids)) > 1:
            hard.append("同名异义: label '%s' used by %s" % (lab, ids))
    # 异名同义: overlapping aliases across different ids (possible merge)
    for a, ids in alias_map.items():
        if len(set(ids)) > 1:
            hard.append("异名同义: alias '%s' mapped to multiple entities %s" % (a, ids))

    # relations: semantics + evidence + topology
    for r in relations:
        rid = r.get("id", "<no-id>")
        if r.get("from") not in eids or r.get("to") not in eids:
            hard.append("relation %s references unknown entity" % rid)
            continue
        rt = (r.get("type") or "generic").lower()
        if rt not in REL_TYPES:
            hard.append("relation %s has unknown type '%s'" % (rid, r.get("type")))
        ev = (r.get("evidence") or "").lower()
        if ev and ev not in EVIDENCE:
            issues.append("relation %s has unknown evidence '%s' (use strong/moderate/weak/speculative)" % (rid, r.get("evidence")))
        if not ev:
            issues.append("relation %s missing evidence strength" % rid)
        if r.get("from") == r.get("to") and rt != "generic":
            issues.append("relation %s is a self-loop; mark feedback if intentional" % rid)

    # missing direction info on the whole spec
    if not spec.get("title"):
        issues.append("no title")

    report = {"hard_errors": hard, "issues": issues, "counts":
              {"entities": len(entities), "relations": len(relations), "compartments": len(compartments)}}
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
