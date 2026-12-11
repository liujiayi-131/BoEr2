#!/usr/bin/env python3
"""Validate a page-outline JSON before generating the PPTX.

Checks structure, per-page evidence presence, and common "section-label" mistakes.
Exits 0 when the outline is usable; nonzero on hard errors. Warnings are printed to
stderr but do not fail unless they are structural.
"""
import argparse
import json
import re
import sys


SECTION_WORDS = re.compile(
    r"^(结果|讨论|方法|实验|引言|结论|展望|背景|results|discussion|methods?|"
    r"introduction|conclusion|outlook|background)\s*$", re.IGNORECASE)

ROLES = {"title", "motivation", "gap", "method", "result", "comparison", "limitation", "conclusion"}
GOALS = {"novelty", "correctness", "progress-risk", "funding", "teaching"}
AUDIENCES = {"advisor", "reviewer", "peer", "funder", "collaborator", "manager"}
STRENGTHS = {"strong", "moderate", "weak", "speculative"}


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)


def warn(msg):
    print("WARN: " + msg, file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    args = ap.parse_args()

    with open(args.outline, encoding="utf-8") as f:
        outline = json.load(f)

    errors = 0
    slides = outline.get("slides")
    if not isinstance(slides, list) or not slides:
        fail("slides is empty or missing")
        sys.exit(1)

    narrative = outline.get("narrative", {})
    for k in ("research_question", "method_core", "key_results", "conclusion"):
        if not narrative.get(k):
            fail("narrative.%s is missing" % k)
            errors += 1

    goal = outline.get("goal", {})
    if goal.get("type") not in GOALS:
        fail("goal.type '%s' not in %s" % (goal.get("type"), sorted(GOALS))); errors += 1
    if not (goal.get("objective") or "").strip():
        fail("goal.objective is missing (must be a checkable objective)"); errors += 1
    if goal.get("conclusion_strength") not in {"strong", "moderate", "hedged"}:
        warn("goal.conclusion_strength '%s' not in strong/moderate/hedged" % goal.get("conclusion_strength"))

    audience = outline.get("audience", {})
    if audience.get("type") not in AUDIENCES:
        fail("audience.type '%s' not in %s" % (audience.get("type"), sorted(AUDIENCES))); errors += 1
    if audience.get("prior_knowledge") not in {"high", "mid", "low"}:
        warn("audience.prior_knowledge '%s' not in high/mid/low" % audience.get("prior_knowledge"))

    qa = outline.get("qa", [])
    if not isinstance(qa, list) or not qa:
        warn("qa is empty - prepare at least mechanism/data/control/limitation questions")
    for q in qa:
        if not (q.get("question") or "").strip() or not (q.get("answer_line") or "").strip():
            warn("qa entry missing question or answer_line")

    max_slides = outline.get("max_slides")
    if max_slides and len(slides) > int(max_slides):
        fail("slide count %d exceeds max_slides %d" % (len(slides), int(max_slides)))
        errors += 1

    for s in slides:
        sid = s.get("id", "?")
        title = (s.get("title") or "").strip()
        if not title:
            fail("slide %s: empty title" % sid); errors += 1
        elif SECTION_WORDS.match(title):
            warn("slide %s: title '%s' looks like a section label, not a claim" % (sid, title))

        role = s.get("role")
        if role not in ROLES:
            warn("slide %s: role '%s' not in %s" % (sid, role, sorted(ROLES)))
        if role == "result" and not (s.get("figures") or s.get("tables")):
            warn("slide %s: result page has no figure/table - a result claim needs evidence" % sid)

        if not (s.get("claim") or "").strip():
            fail("slide %s: empty claim" % sid); errors += 1

        strength = s.get("evidence_strength")
        if strength not in STRENGTHS:
            warn("slide %s: evidence_strength '%s' not in %s" % (sid, strength, sorted(STRENGTHS)))

        bullets = s.get("bullets", [])
        if len(bullets) > 5:
            warn("slide %s: %d bullets exceed 5" % (sid, len(bullets)))
        for b in bullets:
            text = b.get("text", "") if isinstance(b, dict) else str(b)
            if len(text) > 120:
                warn("slide %s: bullet too long (%d chars)" % (sid, len(text)))

        evidence = s.get("evidence", [])
        if not evidence:
            fail("slide %s: no evidence (every page must trace to paper)" % sid); errors += 1
        for e in evidence:
            for k in ("kind", "ref", "location"):
                if not e.get(k):
                    fail("slide %s: evidence missing '%s'" % (sid, k)); errors += 1
            kind = e.get("kind")
            if kind == "figure" and not e.get("ref", "").lower().startswith(("fig", "figure")):
                warn("slide %s: figure evidence ref '%s' does not look like Fig. N" % (sid, e.get("ref")))
            if kind in ("figure", "table", "data") and not (e.get("unit") or e.get("conditions")):
                warn("slide %s: %s evidence lacks unit/conditions - risk of losing numbers' context"
                     % (sid, kind))

        notes = s.get("speaker_notes", {})
        for k in ("transition", "emphasis", "supplement", "risk"):
            if k not in notes:
                warn("slide %s: speaker_notes.%s missing" % (sid, k))
            elif not (notes.get(k) or "").strip():
                warn("slide %s: speaker_notes.%s is empty" % (sid, k))

    if errors:
        print("FAIL: %d error(s)" % errors)
        sys.exit(1)
    print("OK: %d slides, evidence present on all pages" % len(slides))


if __name__ == "__main__":
    main()
