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

# scientific values worth tracing: number + unit/percent. Bare integers (e.g. n=3) are
# excluded to avoid noise; single-letter ambiguous units (m/l/g/M) are also dropped so the
# check stays high-signal. `(?!\w)` works for non-word units like % while still preventing
# partial matches (e.g. "3 m" inside "3 minutes").
_UNIT_NUM = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|％|℃|°c|K|nm|µm|μm|mm|cm|ml|mg|μg|µg|kg|mM|μM|µM|nM|min|h|s|×)(?!\w)",
    re.IGNORECASE)


def _numbers(text):
    """Normalized (lowercased, space-stripped) scientific value tokens in text."""
    out = []
    for m in _UNIT_NUM.finditer(text or ""):
        tok = m.group(0).lower().replace(" ", "")
        out.append(tok)
    return out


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
            if kind in ("figure", "table", "data") and not (e.get("verbatim") or "").strip():
                warn("slide %s: %s evidence has empty verbatim (quote needed for traceability)"
                     % (sid, kind))

        # claim numeric values must trace to the evidence record (anti fabrication/rounding)
        ev_parts = []
        for e in evidence:
            for k in ("verbatim", "note", "conditions", "unit"):
                if e.get(k):
                    ev_parts.append(str(e[k]))
        ev_text = " ".join(ev_parts).lower().replace(" ", "")
        for num in _numbers(s.get("claim", "")):
            if num not in ev_text:
                warn("slide %s: claim value '%s' not found in evidence (check fabrication/rounding)"
                     % (sid, num))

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
