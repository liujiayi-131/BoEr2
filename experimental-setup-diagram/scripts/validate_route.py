#!/usr/bin/env python3
"""Validate an experimental-setup / technical-route spec JSON.

Checks step numbering (unique, source-traceable), flow semantics (sequence/branch/join/
loop/terminate/dependency/material_flow), phase/lane references, milestone references, and
endpoint presence. Exit 0 = no hard errors; exit 2 = hard errors.

Usage:
    python3 validate_route.py --spec route.json [--json]
"""
import argparse
import json
import sys

ENTITY_TYPES = {"start", "end", "step", "decision", "milestone", "input", "output",
                "apparatus", "deliverable", "process"}
REL_TYPES = {"sequence", "branch", "join", "loop", "terminate", "dependency", "material_flow"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    entities = spec.get("entities", [])
    relations = spec.get("relations", [])
    phases = spec.get("phases", [])
    issues, hard = [], []

    eids = {e["id"] for e in entities}
    pids = {p["id"] for p in phases}

    # phases
    for p in phases:
        for m in p.get("milestones", []):
            if m not in eids:
                hard.append("phase %s milestone '%s' is not an entity" % (p.get("id"), m))

    # entities
    step_nums = {}
    for e in entities:
        eid = e.get("id")
        if not eid:
            hard.append("entity missing id"); continue
        if e.get("entity_type") not in ENTITY_TYPES:
            hard.append("entity '%s' unknown entity_type '%s'" % (eid, e.get("entity_type")))
        if e.get("phase") and e["phase"] not in pids:
            hard.append("entity '%s' references unknown phase '%s'" % (eid, e.get("phase")))
        if not (e.get("source") or {}).get("ref"):
            issues.append("entity '%s' has no source ref (traceability)" % eid)
        num = e.get("step_number")
        if e.get("entity_type") == "step" and not num:
            issues.append("step '%s' missing step_number (numbering vs source)" % eid)
        if num:
            if num in step_nums:
                hard.append("duplicate step_number '%s' (%s vs %s)" % (num, step_nums[num], eid))
            step_nums[num] = eid

    # endpoints
    if not any(e.get("entity_type") == "start" for e in entities):
        issues.append("no start entity")
    if not any(e.get("entity_type") == "end" for e in entities):
        issues.append("no end entity (termination condition should be explicit)")

    # technical route: inputs/outputs + material flow
    if spec.get("kind") == "technical_route":
        has_input = any(e.get("entity_type") == "input" for e in entities)
        has_output = any(e.get("entity_type") == "output" for e in entities)
        if not has_input:
            issues.append("technical_route: no input entity (阶段输入未表达)")
        if not has_output:
            issues.append("technical_route: no output entity (阶段输出未表达)")

    # relations
    for r in relations:
        rid = r.get("id", "<no-id>")
        if r.get("from") not in eids or r.get("to") not in eids:
            hard.append("relation %s references unknown entity" % rid)
            continue
        rt = (r.get("type") or "sequence").lower()
        if rt not in REL_TYPES:
            hard.append("relation %s unknown type '%s'" % (rid, r.get("type")))
        if rt == "branch" and not r.get("label"):
            issues.append("branch relation %s missing condition label (yes/no)" % rid)
        if rt == "loop" and r.get("direction") not in ("backward", "bidirectional"):
            issues.append("loop relation %s should be direction=backward" % rid)
        if rt == "loop" and not r.get("termination"):
            issues.append("loop relation %s missing termination condition" % rid)
        if not (r.get("source") or {}).get("ref"):
            issues.append("relation %s has no source ref" % rid)

    report = {"hard_errors": hard, "issues": issues, "counts":
              {"entities": len(entities), "relations": len(relations), "phases": len(phases)}}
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
