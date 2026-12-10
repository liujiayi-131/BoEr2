#!/usr/bin/env python3
"""Produce a per-slide text diff between two versions of a PPTX.

Usage:
    python3 diff_slides.py --old slides_v1.pptx --new slides_v2.pptx --out diff.md

Extracts each slide's title, body and notes text with python-pptx, aligns pages by
index, and reports added/removed/unchanged per page. Exits nonzero on error.
"""
import argparse
import sys

try:
    from pptx import Presentation
except ImportError:
    print("ERROR: python-pptx is required. Install with: pip install python-pptx", file=sys.stderr)
    sys.exit(2)


def slide_text(prs):
    out = []
    for i, slide in enumerate(prs.slides, start=1):
        parts = []
        if slide.shapes.title and slide.shapes.title.text:
            parts.append("[T] " + slide.shapes.title.text)
        for shape in slide.shapes:
            if shape.has_text_frame and shape != getattr(slide.shapes, "title", None):
                txt = "\n".join(p.text for p in shape.text_frame.paragraphs if p.text.strip())
                if txt:
                    parts.append(txt)
        if slide.has_notes_slide:
            nt = slide.notes_slide.notes_text_frame.text
            if nt.strip():
                parts.append("[notes] " + nt)
        out.append((i, "\n".join(parts)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect-pages", default=None,
                    help="comma-separated page numbers expected to change (e.g. '3,5'); "
                         "exit nonzero if any change falls outside this set")
    args = ap.parse_args()

    old = slide_text(Presentation(args.old))
    new = slide_text(Presentation(args.new))

    lines = ["# Slide diff", "", "old: %s" % args.old, "new: %s" % args.new, ""]
    max_pages = max(len(old), len(new))
    changed_pages = []
    for idx in range(max_pages):
        o = old[idx][1] if idx < len(old) else None
        n = new[idx][1] if idx < len(new) else None
        page = idx + 1
        if o == n:
            lines.append("## Slide %d — unchanged" % page)
        elif o is None:
            lines.append("## Slide %d — ADDED" % page)
            lines.append("```\n%s\n```" % (n or ""))
            changed_pages.append(page)
        elif n is None:
            lines.append("## Slide %d — REMOVED" % page)
            lines.append("```\n%s\n```" % (o or ""))
            changed_pages.append(page)
        else:
            lines.append("## Slide %d — CHANGED" % page)
            lines.append("### old\n```\n%s\n```" % (o or ""))
            lines.append("### new\n```\n%s\n```" % (n or ""))
            changed_pages.append(page)
    lines.append("")
    lines.append("Changed pages: %s" % (", ".join(map(str, changed_pages)) or "none"))

    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote diff -> %s (changed pages: %s)" % (args.out, changed_pages or "none"))

    # verify changes stay within the intended page set (iteration safety)
    if args.expect_pages:
        expected = set()
        for part in args.expect_pages.split(","):
            part = part.strip()
            if part.isdigit():
                expected.add(int(part))
        unexpected = [p for p in changed_pages if p not in expected]
        if unexpected:
            print("WARN: changes outside expected pages: %s (expected %s)"
                  % (sorted(unexpected), sorted(expected)), file=sys.stderr)
            sys.exit(1)
        print("OK: all changes within expected pages %s" % sorted(expected))


if __name__ == "__main__":
    main()
