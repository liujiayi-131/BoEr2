#!/usr/bin/env python3
"""Inspect a PPTX template: slide size, masters/layouts, placeholders, theme fonts/colors.

Usage:
    python3 inspect_template.py --template template.pptx [--json]

Reports the structure an agent must respect when applying the template: which layouts
exist, their placeholder geometry, and the theme's major/minor fonts and color scheme.
Exits nonzero if the file is missing or not a valid pptx.
"""
import argparse
import json
import sys
import zipfile
import re
from xml.etree import ElementTree as ET

try:
    from pptx import Presentation
    from pptx.util import Emu
except ImportError:
    print("ERROR: python-pptx is required. Install with: pip install python-pptx", file=sys.stderr)
    sys.exit(2)

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
PT_TO_IDX = {
    "title": 13, "subtitle": 14, "body": 2, "content": 2, "chart": 12,
    "table": 12, "picture": 8, "date": 6, "footer": 4, "slideNumber": 5, "slideNum": 5,
}


def emu_to_in(v):
    try:
        return round(v / 914400, 2)
    except Exception:
        return None


def _theme_fonts_colors(path):
    """Extract major/minor fonts (Latin + East Asian) and theme colors from theme1.xml."""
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
            clr = root.find(".//a:colorScheme", NS)
            if clr is not None:
                for child in clr:
                    tag = child.tag.split("}")[1]
                    val = None
                    for sub in ("a:srgbClr", "a:sysClr"):
                        s = child.find(sub, NS)
                        if s is not None:
                            val = s.get("val") or s.get("lastClr")
                            break
                    colors[tag] = val
    except Exception:
        pass
    return fonts, colors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    prs = Presentation(args.template)
    report = {
        "file": args.template,
        "slide_size_in": {"width": emu_to_in(prs.slide_width), "height": emu_to_in(prs.slide_height)},
        "layouts": [],
    }
    for i, layout in enumerate(prs.slide_layouts):
        phs = []
        for ph in layout.placeholders:
            phs.append({
                "idx": ph.placeholder_format.idx,
                "type": ph.placeholder_format.type,
                "name": ph.name,
                "left_in": emu_to_in(ph.left), "top_in": emu_to_in(ph.top),
                "width_in": emu_to_in(ph.width), "height_in": emu_to_in(ph.height),
            })
        report["layouts"].append({"index": i, "name": layout.name, "placeholders": phs})

    fonts, colors = _theme_fonts_colors(args.template)
    report["theme_fonts"] = fonts
    report["theme_colors"] = colors

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print("slide size: %s x %s in" % (report["slide_size_in"]["width"], report["slide_size_in"]["height"]))
        for layout in report["layouts"]:
            print("layout[%d] %s (%d placeholders)" % (layout["index"], layout["name"], len(layout["placeholders"])))
            for ph in layout["placeholders"]:
                print("   ph idx=%s type=%s name=%s pos=(%.2f,%.2f) size=(%.2f,%.2f)"
                      % (ph["idx"], ph["type"], ph["name"], ph["left_in"], ph["top_in"], ph["width_in"], ph["height_in"]))
        print("theme fonts:", fonts)
        print("theme colors:", colors)


if __name__ == "__main__":
    main()
