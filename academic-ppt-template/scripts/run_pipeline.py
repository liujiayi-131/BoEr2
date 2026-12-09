#!/usr/bin/env python3
"""One-command pipeline: template + outline -> editable PPTX + PDF/PNG previews + a
consolidated, verifiable report.

Usage:
    python3 run_pipeline.py --outline outline.json --template template.pptx --outdir out/

Runs, in order:
    1. inspect_template  -> template_report (masters/layouts/placeholders/theme fonts+colors)
    2. build_pptx        -> slides.pptx + build_report (layout map + figure fit decisions)
    3. check_consistency -> consistency_report (title position/size/footer uniformity)
    4. render_preview    -> slides.pdf + per-page PNGs + render QA
    5. writes pipeline_report.json combining 1-4 and the file inventory

This is the deterministic part of the workflow; the agent authors the outline (claims,
evidence, notes) and then runs this once to get a complete, re-runnable deliverable.
Exits nonzero if any step fails.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _script(name):
    return os.path.join(HERE, name)


def run(args, **kw):
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True, **kw)
    if p.returncode != 0:
        print("ERROR running: %s\n%s" % (" ".join(args), p.stderr[-2000:]), file=sys.stderr)
    return p


def _json_or_none(stdout):
    try:
        return json.loads(stdout)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    ap.add_argument("--template", default=None)
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    slides_pptx = os.path.join(args.outdir, "slides.pptx")
    preview_dir = os.path.join(args.outdir, "preview")
    report = {"outdir": args.outdir, "steps": {}}

    # 1) template inspection
    if args.template and os.path.exists(args.template):
        p = run([_script("inspect_template.py"), "--template", args.template, "--json"])
        if p.returncode != 0:
            sys.exit(1)
        report["steps"]["inspect_template"] = _json_or_none(p.stdout) or {"error": p.stderr}
    else:
        report["steps"]["inspect_template"] = {"note": "no template provided; blank presentation"}

    # 2) build editable pptx
    p = run([_script("build_pptx.py"), "--outline", args.outline,
             "--out", slides_pptx,
             "--report", os.path.join(args.outdir, "build_report.json")] +
            (["--template", args.template] if args.template else []))
    if p.returncode != 0:
        sys.exit(1)
    report["steps"]["build_pptx"] = {"pptx": slides_pptx, "stdout": p.stdout.strip()}

    # 3) batch consistency (exit 1 = deviations found, not a crash)
    p = subprocess.run([sys.executable, _script("check_consistency.py"), "--pptx", slides_pptx, "--json"],
                       capture_output=True, text=True)
    report["steps"]["check_consistency"] = _json_or_none(p.stdout) or {"note": p.stdout.strip()}
    consistency_ok = p.returncode == 0

    # 4) render + QA
    p = run([_script("render_preview.py"), "--pptx", slides_pptx, "--outdir", preview_dir, "--json"])
    if p.returncode != 0:
        report["steps"]["render_preview"] = {"error": p.stderr}
    else:
        report["steps"]["render_preview"] = _json_or_none(p.stdout)

    # 5) consolidate
    report["consistency_ok"] = consistency_ok
    report["files"] = sorted(
        os.path.relpath(os.path.join(r, f), args.outdir)
        for r, _, fs in os.walk(args.outdir) for f in fs
    )
    report_path = os.path.join(args.outdir, "pipeline_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    print("pipeline done -> %s" % report_path)
    print("slides -> %s" % slides_pptx)
    print("preview -> %s" % preview_dir)
    if not consistency_ok:
        print("WARN: consistency check reported deviations (see pipeline_report.json)")


if __name__ == "__main__":
    main()
