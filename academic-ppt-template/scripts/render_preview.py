#!/usr/bin/env python3
"""Render a PPTX to PDF/PNG previews and run text-based QA checks.

Usage:
    python3 render_preview.py --pptx slides.pptx --outdir preview/ [--dpi 120]

Requires: libreoffice (soffice), pdftoppm, pdftotext.
Exits nonzero if any required helper is missing or if rendering fails.
"""
import argparse
import json
import os
import subprocess
import sys


def need(cmd):
    from shutil import which
    if which(cmd) is None:
        print("ERROR: required helper '%s' not found on PATH" % cmd, file=sys.stderr)
        return False
    return True


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print("ERROR: %s\n%s" % (" ".join(cmd), p.stderr[-2000:]), file=sys.stderr)
    return p.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pptx", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--dpi", type=int, default=120)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.pptx):
        print("ERROR: pptx not found: %s" % args.pptx, file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(args.pptx))[0]

    ok = True
    for cmd in ("soffice", "pdftoppm", "pdftotext"):
        ok = need(cmd) and ok
    if not ok:
        sys.exit(2)

    # 1) PPTX -> PDF
    rc = run(["soffice", "--headless", "--convert-to", "pdf",
              "--outdir", args.outdir, args.pptx])
    if rc != 0:
        sys.exit(rc)
    pdf = os.path.join(args.outdir, base + ".pdf")
    if not os.path.exists(pdf):
        print("ERROR: PDF not produced", file=sys.stderr)
        sys.exit(1)

    # 2) PDF -> per-page PNG
    rc = run(["pdftoppm", "-png", "-r", str(args.dpi), pdf,
              os.path.join(args.outdir, "slide")])
    if rc != 0:
        print("WARN: PNG preview generation failed (PDF still available)", file=sys.stderr)

    # 3) text read-back
    txt = os.path.join(args.outdir, base + ".txt")
    run(["pdftotext", "-layout", pdf, txt])
    blank_pages = _blank_pages(txt)

    # 4) report
    pngs = sorted(f for f in os.listdir(args.outdir) if f.startswith("slide") and f.endswith(".png"))
    try:
        n_pdf_pages = _count_pdf_pages(pdf)
    except Exception:
        n_pdf_pages = len(pngs) or None
    summary = {
        "pdf": pdf,
        "png_count": len(pngs),
        "text_readback": txt,
        "pdf_pages": n_pdf_pages,
        "blank_pages": blank_pages,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False))
    else:
        print(summary)
    if blank_pages:
        print("WARN: blank page(s) with no text: %s" % blank_pages, file=sys.stderr)
    sys.stdout.flush()


def _count_pdf_pages(pdf_path):
    """Page count via pdfinfo (poppler) when available."""
    from shutil import which
    if which("pdfinfo"):
        p = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True)
        for line in p.stdout.splitlines():
            if line.lower().startswith("pages:"):
                return int(line.split(":", 1)[1].strip())
    return None


def _blank_pages(txt_path):
    """List page numbers whose extracted text is empty/whitespace-only."""
    if not os.path.exists(txt_path):
        return []
    with open(txt_path, encoding="utf-8", errors="replace") as f:
        content = f.read()
    # pdftotext ends each page with a form feed; drop the trailing separator
    # so it does not count as a phantom blank page.
    pages = content.rstrip("\f").split("\f")
    return [i + 1 for i, p in enumerate(pages) if not p.strip()]


if __name__ == "__main__":
    main()
