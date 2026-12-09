#!/usr/bin/env python3
"""Produce EPS and TIFF from a renderer's PDF + PNG, and run export compliance checks.

Usage:
    python3 export_figure.py --pdf figure.pdf --png figure.png --outdir out/ \
        [--width-mm 174] [--dpi 600] [--color-space rgb]

This module intentionally does NOT depend on cairosvg. PDF/PNG are produced by the
renderer (render_schematic.py / render_chart.py via matplotlib); here we add:
  * eps  (vector) from the PDF via poppler's pdftocairo;
  * tiff (raster) from the PNG via Pillow (LZW; optional CMYK);
  * checks recorded to export_report.json (font embedding, pixel dims vs width x DPI).
Exits nonzero if a required input is missing.
"""
import argparse
import json
import os
import subprocess
import sys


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
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--png", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--width-mm", type=float, default=174.0)
    ap.add_argument("--dpi", type=int, default=600)
    ap.add_argument("--color-space", choices=["rgb", "cmyk"], default="rgb")
    args = ap.parse_args()

    for p, name in ((args.pdf, "pdf"), (args.png, "png")):
        if not os.path.exists(p):
            print("ERROR: %s not found: %s" % (name, p), file=sys.stderr)
            sys.exit(1)

    os.makedirs(args.outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(args.pdf))[0]
    report = {"width_mm": args.width_mm, "dpi": args.dpi, "color_space": args.color_space,
              "files": {"pdf": args.pdf, "png": args.png}, "checks": {}}

    target_px_w = args.width_mm / 25.4 * args.dpi

    # EPS from PDF (poppler)
    eps = os.path.join(args.outdir, base + ".eps")
    rc = subprocess.run(["pdftocairo", "-eps", args.pdf, eps], capture_output=True, text=True)
    if rc.returncode != 0:
        report["checks"]["eps_error"] = rc.stderr[-300:]
    else:
        report["files"]["eps"] = eps

    # TIFF from PNG (Pillow)
    from PIL import Image
    tiff = os.path.join(args.outdir, base + ".tiff")
    im = Image.open(args.png).convert("RGB")
    if args.color_space == "cmyk":
        im = im.convert("CMYK")
    im.save(tiff, compression="tiff_lzw", dpi=(args.dpi, args.dpi))
    report["files"]["tiff"] = tiff

    # checks
    fonts = _pdf_fonts(args.pdf)
    if fonts is not None:
        unembedded = [f["name"] for f in fonts if f["emb"].lower() == "no"]
        report["checks"]["pdf_font_embedded"] = not unembedded
        report["checks"]["pdf_fonts"] = fonts
    for key, fpath in (("png", args.png), ("tiff", tiff)):
        with Image.open(fpath) as im:
            w, h = im.size
        report["checks"]["%s_size_px" % key] = [w, h]
        report["checks"]["%s_meets_dpi" % key] = w >= target_px_w - 2

    rpath = os.path.join(args.outdir, "export_report.json")
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("export report -> %s" % rpath)
    print(json.dumps({k: os.path.basename(v) for k, v in report["files"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
