#!/usr/bin/env python3
"""Build an editable PPTX from a page-outline JSON and a template, implementing the
template-application / figure-adaptation / batch-consistency rules.

Usage:
    python3 build_pptx.py --outline outline.json [--template template.pptx] \
        --out out.pptx [--report build_report.json]

What it does beyond a plain text dump:
  * picks a layout per slide role and records the chosen layout name + placeholder use;
  * writes title/body/picture into the real placeholders (inherits theme fonts/colors);
  * figures: fills the picture placeholder (or a default container) with aspect-ratio-
    preserving "contain" fit, or "cover" center-crop when fig.fit.mode=cover;
  * places captions directly under the picture bottom (not a fixed y);
  * records the theme fonts/colors and a per-slide layout map to --report.
Exits nonzero on hard errors; warnings go to stderr.
"""
import argparse
import json
import os
import sys
import zipfile
import re
from xml.etree import ElementTree as ET

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
    from pptx.enum.shapes import PP_PLACEHOLDER_TYPE as PT
except ImportError as exc:  # pragma: no cover
    print("ERROR: python-pptx is required. Install with: pip install python-pptx", file=sys.stderr)
    sys.exit(2)

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

LAYOUT_KEYWORDS = {
    "title": ["title slide", "title"],
    "section": ["section header", "section"],
    "two_content": ["two content", "comparison"],
    "picture_caption": ["picture with caption", "picture", "caption"],
    "table": ["title and content", "content", "blank"],
    "content": ["title and content", "content", "title and text"],
    "blank": ["blank"],
}

def _norm(name):
    return (name or "").lower().replace("_", " ")


def pick_layout(prs, layout_kind):
    layouts = list(prs.slide_layouts)
    keywords = LAYOUT_KEYWORDS.get(layout_kind, ["title and content"])
    for kw in keywords:
        for layout in layouts:
            if kw in _norm(layout.name):
                return layout
    for layout in layouts:
        for ph in layout.placeholders:
            if ph.placeholder_format.type in (PT.BODY, PT.OBJECT, PT.TITLE):
                return layout
    return layouts[0] if layouts else None


def theme_fonts_colors(path):
    fonts, colors = {}, {}
    try:
        with zipfile.ZipFile(path) as z:
            theme = [n for n in z.namelist() if re.search(r"theme/theme\d+\.xml$", n)]
            if not theme:
                return fonts, colors
            root = ET.fromstring(z.read(theme[0]))
            for tag in ("majorFont", "minorFont"):
                el = root.find(".//a:fontScheme/a:%s" % tag, NS)
                if el is None:
                    continue
                latin = el.find("a:latin", NS)
                ea = el.find("a:ea", NS)
                fonts[tag] = {
                    "latin": latin.get("typeface") if latin is not None else None,
                    "ea": ea.get("typeface") if ea is not None else None,
                }
            clr = root.find(".//a:clrScheme", NS)
            if clr is not None:
                for child in clr:
                    tag = child.tag.split("}")[1]
                    for sub in ("a:srgbClr", "a:sysClr"):
                        s = child.find(sub, NS)
                        if s is not None:
                            colors[tag] = s.get("val") or s.get("lastClr")
                            break
    except Exception:
        pass
    return fonts, colors


def set_text(shape, text, size=None, bold=False):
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


def find_ph_by_type(slide, types, skip=0):
    """Return the nth placeholder of a given type (skip=0 -> first)."""
    found = 0
    for ph in slide.placeholders:
        if ph.placeholder_format.type in types:
            if found >= skip:
                return ph
            found += 1
    return None


def _warn_overflow(text, kind, limit=120):
    if text and len(str(text)) > limit:
        print("WARN: %s too long (%d chars) - may overflow: %s..." % (kind, len(str(text)), str(text)[:60]),
              file=sys.stderr)


def image_size_px(src):
    try:
        from PIL import Image
        with Image.open(src) as im:
            return im.size
    except Exception:
        return None


def compute_fit(src, box_w_in, box_h_in, mode):
    """Return (disp_w_in, disp_h_in, crop_box_or_None, left_in, top_in).

    contain: scale whole image inside box, centered.
    cover: center-crop to box aspect, then fill the box.
    """
    size = image_size_px(src)
    if not size or size[0] <= 0 or size[1] <= 0:
        return box_w_in, box_h_in, None, 0.0, 0.0
    w, h = size
    src_ratio = w / h
    box_ratio = box_w_in / box_h_in
    if mode == "cover":
        if src_ratio >= box_ratio:
            crop_h = h
            crop_w = int(h * box_ratio)
        else:
            crop_w = w
            crop_h = int(w / box_ratio)
        left = (w - crop_w) // 2
        top = (h - crop_h) // 2
        return box_w_in, box_h_in, (left, top, left + crop_w, top + crop_h), 0.0, 0.0
    # contain
    if src_ratio >= box_ratio:
        dw, dh = box_w_in, box_w_in / src_ratio
    else:
        dw, dh = box_h_in * src_ratio, box_h_in
    return dw, dh, None, 0.0, 0.0


def place_figure(slide, src, fig, prs):
    """Place one figure into the picture placeholder (or a default container) with a
    contain/cover fit, then add its caption under the picture. Returns a decision dict."""
    fit = fig.get("fit") or {}
    mode = fit.get("mode", "contain")
    # container: picture placeholder if present, else a default box under the title
    ph = find_ph_by_type(slide, {PT.PICTURE})
    if ph is None:
        ph = find_ph_by_type(slide, {PT.OBJECT})
    if ph is not None:
        box_left, box_top = ph.left, ph.top
        box_w, box_h = ph.width, ph.height
        used_placeholder = True
    else:
        box_left, box_top = Inches(0.6), Inches(2.0)
        box_w, box_h = Inches(7.8), Inches(4.4)
        used_placeholder = False

    # explicit container size overrides the placeholder
    if fit.get("width_in") and fit.get("height_in"):
        box_w, box_h = Inches(fit["width_in"]), Inches(fit["height_in"])

    dw, dh, crop_box, _, _ = compute_fit(src, box_w / 914400, box_h / 914400, mode)
    left = int(box_left + (box_w - dw * 914400) / 2)
    top = int(box_top + (box_h - dh * 914400) / 2)

    actual_src = src
    if mode == "cover" and crop_box:
        # crop to the box aspect, then fill the box exactly
        try:
            from PIL import Image
            out = os.path.splitext(src)[0] + "_cover.png"
            with Image.open(src) as im:
                im.crop(crop_box).save(out)
            actual_src = out
            left, top = int(box_left), int(box_top)
            dw, dh = box_w / 914400, box_h / 914400
        except Exception as exc:
            print("WARN: cover crop failed (%s): %s; falling back to contain" % (src, exc), file=sys.stderr)
            dw, dh, crop_box, _, _ = compute_fit(src, box_w / 914400, box_h / 914400, "contain")
            left = int(box_left + (box_w - dw * 914400) / 2)
            top = int(box_top + (box_h - dh * 914400) / 2)

    slide.shapes.add_picture(actual_src, left, top, width=int(dw * 914400))

    decision = {
        "source": src, "mode": mode, "used_placeholder": used_placeholder,
        "target_in": [round(dw, 3), round(dh, 3)], "crop_box": crop_box,
        "caption": fig.get("caption"),
    }
    if fig.get("caption"):
        cap_top = int(top + dh * 914400 + Inches(0.08))
        cap = slide.shapes.add_textbox(int(box_left), cap_top, int(box_w), Inches(0.5))
        set_text(cap, fig["caption"], size=10)
    return decision


def build_slide(prs, layout, s, figures_report):
    slide = prs.slides.add_slide(layout)
    layout_name = layout.name
    fallbacks = []
    title_ph = slide.shapes.title if hasattr(slide.shapes, "title") else None
    title = s.get("title", "")
    if title_ph is not None:
        set_text(title_ph, title)
    elif title:
        box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(0.9))
        set_text(box, title)
        fallbacks.append({"slide_id": s.get("id"), "reason": "no title placeholder",
                          "used": "textbox(0.5in,0.4in,9x0.9in)"})
    _warn_overflow(title, "title", 80)

    subtitle_ph = find_ph_by_type(slide, {PT.SUBTITLE})
    subtitle = s.get("subtitle") or s.get("claim")
    if subtitle_ph is not None and subtitle and s.get("layout") in ("title", "blank"):
        set_text(subtitle_ph, subtitle)
        _warn_overflow(subtitle, "subtitle", 100)

    bullets = s.get("bullets", [])
    body_ph = find_ph_by_type(slide, {PT.BODY, PT.OBJECT})

    if bullets and body_ph is not None and hasattr(body_ph, "text_frame"):
        if s.get("layout") == "two_content" and len(bullets) > 1:
            mid = (len(bullets) + 1) // 2
            add_bullets(body_ph.text_frame, bullets[:mid])
            body2 = find_ph_by_type(slide, {PT.BODY, PT.OBJECT}, skip=1)
            if body2 is not None and hasattr(body2, "text_frame"):
                add_bullets(body2.text_frame, bullets[mid:])
        else:
            add_bullets(body_ph.text_frame, bullets)
        for b in bullets:
            text = b.get("text", "") if isinstance(b, dict) else str(b)
            _warn_overflow(text, "bullet", 100)
    elif bullets:
        box = slide.shapes.add_textbox(Inches(0.6), Inches(1.6), Inches(11.5), Inches(5.0))
        add_bullets(box.text_frame, bullets)
        fallbacks.append({"slide_id": s.get("id"), "reason": "no body placeholder",
                          "used": "textbox(0.6in,1.6in,11.5x5.0in)"})

    for fig in s.get("figures", []):
        src = fig.get("source")
        if not src or not os.path.exists(src):
            print("WARN: figure source missing: %s" % src, file=sys.stderr)
            figures_report.append({"source": src, "error": "missing"})
            continue
        try:
            decision = place_figure(slide, src, fig, prs)
            decision["slide_id"] = s.get("id")
            figures_report.append(decision)
        except Exception as exc:
            print("WARN: figure skipped (%s): %s" % (src, exc), file=sys.stderr)
            figures_report.append({"source": src, "error": str(exc)})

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

    notes = s.get("speaker_notes", {})
    if notes and slide.has_notes_slide:
        lines = []
        for key in ("transition", "emphasis", "supplement", "risk"):
            val = notes.get(key)
            if val:
                lines.append("%s: %s" % (key.capitalize(), val))
        if lines:
            slide.notes_slide.notes_text_frame.text = "\n".join(lines)

    return {"slide_id": s.get("id"), "layout": layout_name,
            "role": s.get("role"), "title": title,
            "placeholder_fallbacks": fallbacks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    ap.add_argument("--template", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    with open(args.outline, encoding="utf-8") as f:
        outline = json.load(f)

    template_path = args.template
    if template_path and os.path.exists(template_path):
        prs = Presentation(template_path)
    else:
        if template_path:
            print("WARN: template not found (%s); using blank presentation." % template_path, file=sys.stderr)
        prs = Presentation()
        template_path = None

    layout_map, figures_report, placeholder_fallbacks = [], [], []
    for s in outline.get("slides", []):
        layout = pick_layout(prs, s.get("layout", "content"))
        if layout is None:
            print("ERROR: no slide layout available in template", file=sys.stderr)
            sys.exit(1)
        lm = build_slide(prs, layout, s, figures_report)
        layout_map.append(lm)
        placeholder_fallbacks.extend(lm.get("placeholder_fallbacks", []))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    prs.save(args.out)

    report = {
        "output": args.out,
        "template": template_path,
        "slide_count": len(outline.get("slides", [])),
        "layout_map": layout_map,
        "figures": figures_report,
        "placeholder_fallbacks": placeholder_fallbacks,
    }
    if template_path:
        fonts, colors = theme_fonts_colors(template_path)
        report["theme_fonts"] = fonts
        report["theme_colors"] = colors

    report_path = args.report or os.path.splitext(args.out)[0] + "_build_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    print("Wrote %d slides -> %s" % (len(outline.get("slides", [])), args.out))
    print("Build report -> %s" % report_path)


if __name__ == "__main__":
    main()
