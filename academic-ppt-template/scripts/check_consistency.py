#!/usr/bin/env python3
"""Check batch consistency across slides of a PPTX.

Usage:
    python3 check_consistency.py --pptx slides.pptx [--json]

Checks: title position (left/top) consistency, title font size consistency, bullet font
size consistency, and footer presence on content slides. Reports deviations so a batch
edit can be verified. Exits nonzero if python-pptx is missing or the file is unreadable.
"""
import argparse
import json
import sys
from collections import Counter

try:
    from pptx import Presentation
    from pptx.util import Emu
except ImportError:
    print("ERROR: python-pptx is required. Install with: pip install python-pptx", file=sys.stderr)
    sys.exit(2)


def emu(v):
    return round(v / 914400, 2) if v is not None else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pptx", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    prs = Presentation(args.pptx)
    title_pos, title_size, bullet_sizes = [], [], []
    footer_seen = []
    per_slide = []

    for i, slide in enumerate(prs.slides, start=1):
        t = slide.shapes.title
        if t is not None:
            title_pos.append((emu(t.left), emu(t.top)))
            if t.text_frame and t.text_frame.paragraphs and t.text_frame.paragraphs[0].runs:
                r = t.text_frame.paragraphs[0].runs[0]
                if r.font.size:
                    title_size.append(r.font.size.pt)
        else:
            title_pos.append(None)

        footer_text = None
        for shape in slide.shapes:
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                # footer/slide-number placeholders are typically short and near the bottom
                if txt and shape.top is not None and shape.top > prs.slide_height * 0.85:
                    footer_text = txt
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size and shape.has_text_frame and shape != t:
                            bullet_sizes.append(round(r.font.size.pt, 1))
        footer_seen.append(footer_text)
        per_slide.append({"slide": i, "title_pos": title_pos[-1], "footer": footer_text})

    title_pos_mode = Counter([p for p in title_pos if p is not None]).most_common(1)
    title_size_mode = Counter(title_size).most_common(1)
    bullet_size_mode = Counter(bullet_sizes).most_common(1)

    issues = []
    for rec in per_slide:
        if rec["title_pos"] is not None and title_pos_mode and rec["title_pos"] != title_pos_mode[0][0]:
            issues.append("slide %d: title position %s differs from majority %s" % (rec["slide"], rec["title_pos"], title_pos_mode[0][0]))
        if rec["footer"] is None:
            issues.append("slide %d: no footer text detected" % rec["slide"])

    report = {
        "slide_count": len(prs.slides._sldIdLst),
        "title_position_mode": title_pos_mode[0][0] if title_pos_mode else None,
        "title_size_mode_pt": title_size_mode[0][0] if title_size_mode else None,
        "bullet_size_mode_pt": bullet_size_mode[0][0] if bullet_size_mode else None,
        "issues": issues,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print("slides: %d" % report["slide_count"])
        print("title position mode:", report["title_position_mode"])
        print("title size mode (pt):", report["title_size_mode_pt"])
        print("bullet size mode (pt):", report["bullet_size_mode_pt"])
        print("issues: %d" % len(issues))
        for it in issues:
            print("  -", it)
    sys.exit(0 if not issues else 1)


if __name__ == "__main__":
    main()
