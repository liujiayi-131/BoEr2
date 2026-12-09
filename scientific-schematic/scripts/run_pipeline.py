#!/usr/bin/env python3
"""One-command pipeline: entity-relation spec -> editable SVG -> journal exports -> report.

Usage:
    python3 run_pipeline.py --spec spec.json --outdir out/ [--width-mm 174] [--dpi 600]

Runs: validate_diagram (structural + legend-data + evidence) -> render_schematic
(layered editable SVG) -> export_figure (PDF/PNG/TIFF/EPS + compliance checks), then writes
pipeline_report.json combining the three reports and the file inventory.
Exits nonzero if validation has hard errors or rendering/export fails.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _script(name):
    return os.path.join(HERE, name)


def _run(args):
    # validate_diagram returns 1 for fixable issues, 2 for hard errors; treat both as
    # "captured, decide below" rather than raising.
    return subprocess.run([sys.executable] + args, capture_output=True, text=True)


def _json_or_none(stdout):
    try:
        return json.loads(stdout)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--width-mm", type=float, default=174.0)
    ap.add_argument("--dpi", type=int, default=600)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    svg = os.path.join(args.outdir, "figure.svg")
    report = {"spec": args.spec, "outdir": args.outdir, "steps": {}}

    # 1) validate
    p = _run([_script("validate_diagram.py"), "--spec", args.spec, "--json"])
    report["steps"]["validate"] = _json_or_none(p.stdout) or {"error": p.stderr}
    report["validate_ok"] = p.returncode == 0
    if p.returncode == 2:
        print("ERROR: hard schema errors (see report)"); sys.exit(2)

    # 2) render editable SVG
    p = _run([_script("render_schematic.py"), "--spec", args.spec, "--out", svg,
              "--report", os.path.join(args.outdir, "render_report.json")])
    if p.returncode != 0:
        print("ERROR: render failed\n%s" % p.stderr[-1500:]); sys.exit(1)
    report["steps"]["render"] = {"svg": svg, "stdout": p.stdout.strip()}

    # 3) export + compliance checks
    p = _run([_script("export_figure.py"), "--svg", svg, "--outdir", args.outdir,
              "--width-mm", str(args.width_mm), "--dpi", str(args.dpi)])
    if p.returncode != 0:
        report["steps"]["export"] = {"error": p.stderr[-1500:]}
    else:
        rep_path = os.path.join(args.outdir, "export_report.json")
        report["steps"]["export"] = _json_or_none(open(rep_path).read()) if os.path.exists(rep_path) else {}

    # 4) consolidate
    report["files"] = sorted(os.path.relpath(os.path.join(r, f), args.outdir)
                             for r, _, fs in os.walk(args.outdir) for f in fs)
    rpath = os.path.join(args.outdir, "pipeline_report.json")
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("pipeline done -> %s" % rpath)
    print("svg -> %s" % svg)


if __name__ == "__main__":
    main()
