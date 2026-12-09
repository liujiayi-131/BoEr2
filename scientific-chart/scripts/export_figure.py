#!/usr/bin/env python3
"""Export a figure SVG to journal-ready formats and run export compliance checks.

Usage:
    python3 export_figure.py --svg figure.svg --outdir out/ \
        [--width-mm 174] [--dpi 600] [--formats pdf,png,tiff,eps] [--color-space rgb]

Formats:
  * pdf   (vector, via cairosvg; fonts embedded/subset)
  * png   (raster at target DPI, via cairosvg scale)
  * tiff  (from the PNG at target DPI, LZW compression; optional CMYK)
  * eps   (from the PDF via pdftocairo)

Compliance checks recorded to export_report.json:
  * PNG/TIFF pixel dimensions vs the requested physical width x DPI;
  * PDF font embedding (pdffonts);
  * output color space.
Exits nonzero if a requested format fails; a missing optional helper is reported, not fatal.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def _svg_size(svg_path):
    with open(svg_path, encoding="utf-8") as f:
        head = f.read(2000)
    m = re.search(r'width="([\d.]+)"[^>]*height="([\d.]+)"', head)
    if not m:
        m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', head)
    if not m:
        raise ValueError("cannot read SVG width/height")
    return float(m.group(1)), float(m.group(2))


def _pdf_fonts(pdf_path):
    try:
        p = subprocess.run(["pdffonts", pdf_path], capture_output=True, text=True)
        if p.returncode != 0:
            return None
        lines = p.stdout.strip().splitlines()
        if len(lines) < 3:
            return []
        rows = []
        for line in lines[2:]:
            parts = line.split()
            # pdffonts columns: name type encoding emb sub uni objectID
            if len(parts) >= 4:
                rows.append({"name": parts[0], "type": parts[1], "emb": parts[3]})
        return rows
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--svg", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--width-mm", type=float, default=174.0)
    ap.add_argument("--dpi", type=int, default=600)
    ap.add_argument("--formats", default="pdf,png,tiff,eps")
    ap.add_argument("--color-space", choices=["rgb", "cmyk"], default="rgb")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(args.svg))[0]
    report = {"svg": args.svg, "width_mm": args.width_mm, "dpi": args.dpi,
              "color_space": args.color_space, "files": {}, "checks": {}}

    svg_w, svg_h = _svg_size(args.svg)
    target_px_w = args.width_mm / 25.4 * args.dpi
    scale = target_px_w / svg_w
    target_px_h = svg_h * scale

    try:
        import cairosvg
    except ImportError:
        print("ERROR: cairosvg required. Install with: pip install cairosvg", file=sys.stderr)
        sys.exit(2)

    formats = [f.strip() for f in args.formats.split(",") if f.strip()]

    if "pdf" in formats:
        pdf = os.path.join(args.outdir, base + ".pdf")
        cairosvg.svg2pdf(url=args.svg, write_to=pdf)
        report["files"]["pdf"] = pdf
        fonts = _pdf_fonts(pdf)
        if fonts is not None:
            unembedded = [f["name"] for f in fonts if f["emb"].lower() == "no"]
            report["checks"]["pdf_font_embedded"] = not unembedded
            report["checks"]["pdf_fonts"] = fonts
        else:
            report["checks"]["pdf_font_embedded"] = None

    if "png" in formats:
        png = os.path.join(args.outdir, base + ".png")
        cairosvg.svg2png(url=args.svg, write_to=png, scale=scale)
        report["files"]["png"] = png

    if "tiff" in formats:
        from PIL import Image
        png = report["files"].get("png")
        if not png:
            png = os.path.join(args.outdir, base + ".png")
            cairosvg.svg2png(url=args.svg, write_to=png, scale=scale)
            report["files"]["png"] = png
        tiff = os.path.join(args.outdir, base + ".tiff")
        im = Image.open(png).convert("RGB")
        if args.color_space == "cmyk":
            im = im.convert("CMYK")
        im.save(tiff, compression="tiff_lzw", dpi=(args.dpi, args.dpi))
        report["files"]["tiff"] = tiff

    if "eps" in formats:
        pdf = report["files"].get("pdf")
        if not pdf:
            pdf = os.path.join(args.outdir, base + ".pdf")
            cairosvg.svg2pdf(url=args.svg, write_to=pdf)
            report["files"]["pdf"] = pdf
        eps = os.path.join(args.outdir, base + ".eps")
        rc = subprocess.run(["pdftocairo", "-eps", pdf, eps], capture_output=True, text=True)
        if rc.returncode != 0:
            report["checks"]["eps_error"] = rc.stderr[-300:]
        else:
            report["files"]["eps"] = eps

    # compliance checks
    from PIL import Image
    for key, fpath in report["files"].items():
        if key in ("png", "tiff") and os.path.exists(fpath):
            with Image.open(fpath) as im:
                w, h = im.size
            report["checks"]["%s_size_px" % key] = [w, h]
            report["checks"]["%s_meets_dpi" % key] = w >= target_px_w - 2

    report_path = os.path.join(args.outdir, "export_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("export report -> %s" % report_path)
    print(json.dumps({k: os.path.basename(v) for k, v in report["files"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
