#!/usr/bin/env python3
"""Build an editable PPTX from a page-outline JSON and a template or an existing deck.

Usage:
    python3 build_pptx.py --outline outline.json [--template template.pptx] --out out.pptx
    python3 build_pptx.py --outline outline.json --deck starting.pptx --drop-from 3 --out out.pptx

--template builds a fresh deck on the template's master/layout. --deck opens an existing
starting deck and adapts it: --drop-from N removes slides from index N (0-based) onward,
then the outline slides are appended, keeping the deck's master/layout and any slides
before N. Slides are laid onto master/layout placeholders (title, body, picture) without
replacing the master; speaker notes are written to each slide's notes pane. Exits nonzero
on error.
"""
import argparse
import json
import os
import sys

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
    from pptx.dml.color import RGBColor
except ImportError as exc:  # pragma: no cover
    print("ERROR: python-pptx is required. Install with: pip install python-pptx", file=sys.stderr)
    sys.exit(2)


LAYOUT_KEYWORDS = {
    "title": ["title slide", "title"],
    "section": ["section header", "section"],
    "two_content": ["two content", "comparison"],
    "picture_caption": ["picture with caption", "picture", "caption"],
    "table": ["title and content", "content", "blank"],
    "content": ["title and content", "content", "title and text"],
    "blank": ["blank"],
}

# Placeholder type indices (PowerPoint / python-pptx)
PP_TITLE = 13  # CENTER_TITLE
PP_SUBTITLE = 14  # SUBTITLE
PP_BODY = 2  # BODY
PP_TITLE_TEXT = 1  # TITLE


def _norm(name):
    return (name or "").lower().replace("_", " ")


def pick_layout(prs, layout_kind):
    layouts = list(prs.slide_layouts)
    keywords = LAYOUT_KEYWORDS.get(layout_kind, ["title and content"])
    for kw in keywords:
        for layout in layouts:
            if kw in _norm(layout.name):
                return layout
    # fallback: layout with a body placeholder, else first layout
    for layout in layouts:
        for ph in layout.placeholders:
            if ph.placeholder_format.idx in (PP_BODY, PP_TITLE_TEXT):
                return layout
    return layouts[0] if layouts else None


def set_text(shape, text, size=None, bold=False):
    """Write text into a placeholder/textframe, preserving first-paragraph run."""
    if text is None or text == "":
        return
    tf = shape.text_frame if hasattr(shape, "text_frame") else None
    if tf is None:
        return
    tf.word_wrap = True
    tf.text = str(text)
    if size is not None:
        for para in tf.paragraphs:
            for run in para.runs:
                run.font.size = Pt(size)
                run.font.bold = bold


def add_bullets(tf, bullets):
    tf.clear()
    for i, b in enumerate(bullets):
        text = b.get("text", "") if isinstance(b, dict) else str(b)
        level = int(b.get("level", 0)) if isinstance(b, dict) else 0
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = text
        p.level = min(level, 2)


def find_placeholder(slide, idx, skip_first=False):
    found = 0
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == idx:
            if not skip_first or found > 0:
                return ph
            found += 1
    return None


def _warn_overflow(text, kind, limit=120):
    if text and len(str(text)) > limit:
        print("WARN: %s too long (%d chars) - may overflow: %s..." % (kind, len(str(text)), str(text)[:60]),
              file=sys.stderr)


def build_slide(prs, layout, s):
    slide = prs.slides.add_slide(layout)
    title_ph = slide.shapes.title if hasattr(slide.shapes, "title") else None
    title = s.get("title", "")
    if title_ph is not None:
        set_text(title_ph, title)
    elif title:
        box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(0.9))
        set_text(box, title)
    _warn_overflow(title, "title", 80)

    # subtitle on title/blank slides
    subtitle_ph = find_placeholder(slide, PP_SUBTITLE)
    subtitle = s.get("subtitle") or s.get("claim")
    if subtitle_ph is not None and subtitle and s.get("layout") in ("title", "blank"):
        set_text(subtitle_ph, subtitle)
        _warn_overflow(subtitle, "subtitle", 100)

    bullets = s.get("bullets", [])
    body_ph = find_placeholder(slide, PP_BODY)
    if body_ph is None:
        body_ph = find_placeholder(slide, PP_TITLE_TEXT)

    if bullets and body_ph is not None and hasattr(body_ph, "text_frame"):
        # two-content: split bullets across the two body placeholders
        if s.get("layout") == "two_content" and len(bullets) > 1:
            mid = (len(bullets) + 1) // 2
            add_bullets(body_ph.text_frame, bullets[:mid])
            body2 = find_placeholder(slide, PP_BODY, skip_first=True)
            if body2 is not None and hasattr(body2, "text_frame"):
                add_bullets(body2.text_frame, bullets[mid:])
        else:
            add_bullets(body_ph.text_frame, bullets)
        for b in bullets:
            text = b.get("text", "") if isinstance(b, dict) else str(b)
            _warn_overflow(text, "bullet", 100)

    # figures (only when a picture placeholder or blank space is available)
    figures = s.get("figures", [])
    for i, fig in enumerate(figures):
        src = fig.get("source")
        if not src or not os.path.exists(src):
            continue
        try:
            left = Inches(0.6 + i * 0.2)
            top = Inches(2.0)
            slide.shapes.add_picture(src, left, top, width=Inches(8.0))
            if fig.get("caption"):
                cap = slide.shapes.add_textbox(Inches(0.6), Inches(6.6), Inches(8.0), Inches(0.6))
                set_text(cap, fig["caption"], size=10)
        except Exception as exc:
            print("WARN: figure skipped (%s): %s" % (src, exc), file=sys.stderr)

    # tables
    for t in s.get("tables", []):
        header = t.get("header", [])
        rows = t.get("rows", [])
        if not header:
            continue
        n_rows = len(rows) + 1
        n_cols = len(header)
        try:
            shape = slide.shapes.add_table(n_rows, n_cols, Inches(0.6), Inches(2.0),
                                           Inches(8.0), Inches(4.0))
            table = shape.table
            for c, h in enumerate(header):
                table.cell(0, c).text = str(h)
            for r, row in enumerate(rows, start=1):
                for c in range(n_cols):
                    table.cell(r, c).text = str(row[c]) if c < len(row) else ""
            if t.get("caption"):
                cap = slide.shapes.add_textbox(Inches(0.6), Inches(6.6), Inches(8.0), Inches(0.6))
                set_text(cap, t["caption"], size=10)
        except Exception as exc:
            print("WARN: table skipped: %s" % exc, file=sys.stderr)

    # speaker notes
    notes = s.get("speaker_notes", {})
    if notes and slide.has_notes_slide:
        lines = []
        for key in ("transition", "emphasis", "supplement", "risk"):
            val = notes.get(key)
            if val:
                lines.append("%s: %s" % (key.capitalize(), val))
        if lines:
            slide.notes_slide.notes_text_frame.text = "\n".join(lines)
    return slide


def _drop_from(prs, n):
    """Remove slides from index n (0-based) onward, keeping slides before n."""
    sldIdLst = prs.slides._sldIdLst
    entries = list(sldIdLst)
    for sldId in entries[n:]:
        rId = sldId.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        prs.part.drop_rel(rId)
        sldIdLst.remove(sldId)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    ap.add_argument("--template", default=None)
    ap.add_argument("--deck", default=None, help="existing starting deck to edit/adapt")
    ap.add_argument("--drop-from", type=int, default=None,
                    help="with --deck: remove slides from this 0-based index onward before appending")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.outline, encoding="utf-8") as f:
        outline = json.load(f)

    if args.deck:
        if not os.path.exists(args.deck):
            print("ERROR: deck not found: %s" % args.deck, file=sys.stderr)
            sys.exit(2)
        prs = Presentation(args.deck)
        total = len(prs.slides._sldIdLst)
        if args.drop_from is not None:
            if args.drop_from < 0 or args.drop_from > total:
                print("ERROR: --drop-from %d out of range [0, %d]" % (args.drop_from, total),
                      file=sys.stderr)
                sys.exit(2)
            if args.drop_from < total:
                _drop_from(prs, args.drop_from)
            print("Adapting deck: kept %d slides, dropped from index %d."
                  % (args.drop_from, args.drop_from))
        else:
            print("Adapting deck: appending to %d existing slides." % total)
    elif args.template and os.path.exists(args.template):
        prs = Presentation(args.template)
    else:
        if args.template:
            print("WARN: template not found (%s); using blank presentation." % args.template,
                  file=sys.stderr)
        prs = Presentation()

    for s in outline.get("slides", []):
        layout = pick_layout(prs, s.get("layout", "content"))
        if layout is None:
            print("ERROR: no slide layout available in template", file=sys.stderr)
            sys.exit(1)
        build_slide(prs, layout, s)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    prs.save(args.out)
    print("Wrote %d slides -> %s" % (len(outline.get("slides", [])), args.out))


if __name__ == "__main__":
    main()
