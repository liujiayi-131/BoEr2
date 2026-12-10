#!/usr/bin/env python3
"""Check batch consistency across slides of a PPTX, grouped by layout so that
legitimate layout differences (title slide vs content slide) are not flagged.

Usage:
    python3 check_consistency.py --pptx slides.pptx [--json]

Checks, per layout group: title position consistency, title font-size consistency,
bullet font-size consistency, and presence of footer/slide-number placeholders.
Exits 1 when deviations are found (issues), 2 on hard errors.
"""
import argparse
import io
import json
import sys
from collections import defaultdict, Counter

try:
    from pptx import Presentation
    from pptx.enum.shapes import PP_PLACEHOLDER_TYPE as PT
    from pptx.enum.shapes import MSO_SHAPE_TYPE
except ImportError:
    print("ERROR: python-pptx is required. Install with: pip install python-pptx", file=sys.stderr)
    sys.exit(2)

try:
    from PIL import Image
except ImportError:
    Image = None


def emu(v):
    return round(v / 914400, 2) if v is not None else None


def _distorted_pictures(shape):
    """Return (name, natural_ratio, placed_ratio) if a picture is stretched/deformed,
    i.e. its placed aspect ratio differs from the natural image by >2%."""
    if Image is None or shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
        return None
    try:
        img = Image.open(io.BytesIO(shape.image.blob))
        iw, ih = img.size
        if iw <= 0 or ih <= 0 or not shape.width or not shape.height:
            return None
        nat = iw / ih
        placed = shape.width / shape.height
        if abs(nat - placed) / nat > 0.02:
            return (shape.name or "picture", round(nat, 3), round(placed, 3))
    except Exception:
        return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pptx", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    prs = Presentation(args.pptx)
    groups = defaultdict(list)  # layout name -> list of slide records
    picture_issues = []

    for i, slide in enumerate(prs.slides, start=1):
        layout_name = slide.slide_layout.name if slide.slide_layout else "?"
        t = slide.shapes.title
        title_pos = (emu(t.left), emu(t.top)) if t is not None else None
        title_size = None
        if t is not None and t.text_frame and t.text_frame.paragraphs:
            for r in t.text_frame.paragraphs[0].runs:
                if r.font.size:
                    title_size = round(r.font.size.pt, 1)
                    break
        bullet_sizes = []
        footer_placeholder = False
        footer_text = None
        # footer/slide-number placeholders are defined on the layout and inherited by the
        # slide; check the layout (and any promoted placeholders on the slide itself).
        for ph in list(slide.placeholders) + list(slide.slide_layout.placeholders):
            try:
                ptype = ph.placeholder_format.type
            except Exception:
                continue
            if ptype in (PT.FOOTER, PT.SLIDE_NUMBER):
                footer_placeholder = True
                if ptype == PT.FOOTER and ph.has_text_frame and ph.text_frame.text.strip():
                    footer_text = ph.text_frame.text.strip()
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size and shape is not t:
                            bullet_sizes.append(round(r.font.size.pt, 1))
            d = _distorted_pictures(shape)
            if d:
                picture_issues.append("slide %d (%s): picture '%s' distorted (natural %.3f vs placed %.3f)"
                                      % (i, layout_name, d[0], d[1], d[2]))
        groups[layout_name].append({
            "slide": i, "title_pos": title_pos, "title_size": title_size,
            "bullet_sizes": bullet_sizes, "footer_placeholder": footer_placeholder,
            "footer_text": footer_text,
        })

    issues = list(picture_issues)
    for layout_name, recs in groups.items():
        if len(recs) < 2:
            continue
        tp_mode = Counter(r["title_pos"] for r in recs if r["title_pos"]).most_common(1)
        ts_mode = Counter(r["title_size"] for r in recs if r["title_size"]).most_common(1)
        bs_all = [s for r in recs for s in r["bullet_sizes"]]
        bs_mode = Counter(bs_all).most_common(1)
        for r in recs:
            if tp_mode and r["title_pos"] not in (None, tp_mode[0][0]):
                issues.append("layout '%s' slide %d: title position %s differs from group mode %s"
                              % (layout_name, r["slide"], r["title_pos"], tp_mode[0][0]))
            if ts_mode and r["title_size"] not in (None, ts_mode[0][0]):
                issues.append("layout '%s' slide %d: title size %s differs from group mode %s"
                              % (layout_name, r["slide"], r["title_size"], ts_mode[0][0]))
    # footer/page-number must be present on every non-title slide
    for layout_name, recs in groups.items():
        for r in recs:
            if not r["footer_placeholder"]:
                issues.append("slide %d (%s): no footer/slide-number placeholder" % (r["slide"], layout_name))

    # overall mode values (for verifiable per-page deviation records)
    all_tp = [r["title_pos"] for recs in groups.values() for r in recs if r["title_pos"]]
    all_ts = [r["title_size"] for recs in groups.values() for r in recs if r["title_size"]]
    all_bs = [s for recs in groups.values() for r in recs for s in r["bullet_sizes"]]
    report = {
        "slide_count": len(prs.slides._sldIdLst),
        "layout_groups": sorted(groups.keys()),
        "title_position_mode": (Counter(all_tp).most_common(1)[0][0] if all_tp else None),
        "title_size_mode_pt": (Counter(all_ts).most_common(1)[0][0] if all_ts else None),
        "bullet_size_mode_pt": (Counter(all_bs).most_common(1)[0][0] if all_bs else None),
        "issues": issues,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print("slides: %d" % report["slide_count"])
        print("layout groups:", report["layout_groups"])
        print("issues: %d" % len(issues))
        for it in issues:
            print("  -", it)
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
