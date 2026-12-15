#!/usr/bin/env python3
"""Assemble /app/output/result.json for scientific-chart from case.json + spec + pipeline report.

Reduces the chance an Agent forgets to fill output_contract fields or the
case_id/status/sources/uncertainty/change_log block. Standard fields are auto-filled;
output_contract fields are matched by name, otherwise left empty and recorded in
'uncertainty' so the result stays honest.

Usage:
    python3 make_result.py --case /input/case.json --spec /app/work/spec.json \
        --outdir /app/output --result /app/output/result.json
"""
import argparse
import json
import os


def _read(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _relpath(p, outdir):
    if not p:
        return None
    p = os.path.abspath(p)
    o = os.path.abspath(outdir)
    return os.path.relpath(p, o) if p.startswith(o) else p


def _contract_map(spec, outdir):
    files = {
        "svg": _relpath(os.path.join(outdir, "figure.svg"), outdir),
        "pdf": _relpath(os.path.join(outdir, "figure.pdf"), outdir),
        "png": _relpath(os.path.join(outdir, "figure.png"), outdir),
        "eps": _relpath(os.path.join(outdir, "figure.eps"), outdir),
        "tiff": _relpath(os.path.join(outdir, "figure.tiff"), outdir),
        "mapping": _relpath(os.path.join(outdir, "data_mapping.json"), outdir),
    }
    series = spec.get("series", [])
    m = {
        "svg": files["svg"], "editable_svg": files["svg"], "editable_source": files["svg"],
        "source_file": files["svg"], "figure_svg": files["svg"], "figure": files["svg"],
        "chart": files["svg"], "plot": files["svg"],
        "pdf": files["pdf"], "figure_pdf": files["pdf"],
        "png": files["png"], "figure_png": files["png"], "preview": files["png"],
        "eps": files["eps"], "tiff": files["tiff"],
        "data_mapping": files["mapping"], "series_mapping": files["mapping"],
        "source_data_mapping": files["mapping"], "mapping": files["mapping"],
        "glyph_mapping": files["mapping"], "glyph_source_mapping": files["mapping"],
        "series": series, "series_list": series, "data": series,
        "x": spec.get("x", {}), "categories": spec.get("x", {}).get("values", []),
        "x_values": spec.get("x", {}).get("values", []),
        "y_axis": spec.get("y_axis", {}), "y_values": [s.get("y") for s in series],
        "legend": spec.get("legend", {}), "legend_mapping": spec.get("legend", {}),
        "annotation": spec.get("annotation", {}), "annotations": spec.get("annotation", {}),
        "significance": spec.get("significance", []),
        "significance_markers": spec.get("significance", []),
        "naming": spec.get("naming", {}),
        "caption": spec.get("caption", ""),
        "title": spec.get("title", ""),
        "chart_type": spec.get("chart_type", ""), "figure_type": spec.get("chart_type", ""),
    }
    return m


def _sources(spec):
    out = []
    xs = (spec.get("x") or {}).get("source")
    if xs and xs.get("ref"):
        out.append({"id": "x", "ref": xs["ref"], "verbatim": xs.get("verbatim", "")})
    for s in spec.get("series", []):
        dr = s.get("data_ref") or {}
        if dr.get("field") or dr.get("table"):
            out.append({"id": s.get("id"), "ref": "%s / %s" % (dr.get("table", ""), dr.get("field", "")),
                        "verbatim": json.dumps(dr, ensure_ascii=False)})
    ns = spec.get("naming") or {}
    if (ns.get("source") or {}).get("ref"):
        out.append({"id": "naming", "ref": ns["source"]["ref"], "verbatim": ns["source"].get("verbatim", "")})
    return out


def _uncertainty(spec, validate):
    out = []
    for s in spec.get("series", []):
        dr = s.get("data_ref") or {}
        if not (dr.get("field") or dr.get("rows") or dr.get("table")):
            out.append("series '%s' lacks data_ref (glyph not traceable to source)" % s.get("id"))
        if dr.get("rows") and len(dr["rows"]) != len(s.get("y") or []):
            out.append("series '%s' data_ref.rows length != y length" % s.get("id"))
    if not (spec.get("x") or {}).get("unit"):
        out.append("x-axis unit missing")
    if (spec.get("y_axis") or {}).get("unit") is None and spec.get("chart_type") != "heatmap":
        out.append("y-axis unit missing")
    for w in (validate or {}).get("issues", []):
        out.append(w)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--verify", default=None,
                    help="verify_report.json produced by verify_source.py (optional)")
    args = ap.parse_args()

    case = _read(args.case) or {}
    spec = _read(args.spec) or {}
    pipe = _read(os.path.join(args.outdir, "pipeline_report.json")) or {}
    export = _read(os.path.join(args.outdir, "export_report.json")) or {}
    mapping = _read(os.path.join(args.outdir, "data_mapping.json")) or {}
    verify = _read(args.verify) or {}

    case_id = case.get("case_id") or spec.get("case_id") or ""
    validate = pipe.get("steps", {}).get("validate", {})
    validate_ok = pipe.get("validate_ok", True)
    files_exist = all(os.path.exists(os.path.join(args.outdir, f))
                      for f in ("figure.svg", "figure.pdf", "figure.png"))
    if validate_ok and files_exist:
        status = "success"
    elif files_exist:
        status = "partial"
    else:
        status = "failed"

    sources = _sources(spec)
    uncertainty = _uncertainty(spec, validate)
    change_log = [{"step": "render+export",
                   "note": "rendered editable SVG + PNG/PDF/TIFF/EPS and assembled source-data mapping from spec"}]

    # value-fidelity verification against the actual source data file
    verify_mismatches = verify.get("mismatches", 0)
    if verify.get("total_checks", 0) > 0:
        change_log.append({"step": "source-value verification",
                           "note": "verify_source.py cross-checked %d values against %s; %d mismatches"
                                   % (verify["total_checks"], verify.get("data", "?"), verify_mismatches)})
        if verify_mismatches:
            uncertainty.append("%d value mismatch(es) found by verify_source (see source_value_verification)"
                               % verify_mismatches)
        elif verify.get("unverifiable"):
            uncertainty.append("%d value(s) unverifiable: %s"
                               % (len(verify["unverifiable"]),
                                  "; ".join(u.get("reason", "") for u in verify["unverifiable"][:3])))

    canvas = spec.get("canvas", {})
    result = {
        "case_id": case_id,
        "status": status,
        "sources": sources,
        "uncertainty": uncertainty,
        "change_log": change_log,
        "figure": {
            "chart_type": spec.get("chart_type", ""),
            "title": spec.get("title", ""),
            "caption": spec.get("caption", ""),
            "editable_source": _relpath(os.path.join(args.outdir, "figure.svg"), args.outdir),
            "exports": {
                "pdf": _relpath(os.path.join(args.outdir, "figure.pdf"), args.outdir),
                "png": _relpath(os.path.join(args.outdir, "figure.png"), args.outdir),
                "eps": _relpath(os.path.join(args.outdir, "figure.eps"), args.outdir),
                "tiff": _relpath(os.path.join(args.outdir, "figure.tiff"), args.outdir),
            },
            "canvas_mm": {"width": canvas.get("width_mm", 174), "height": canvas.get("height_mm", 90)},
        },
        "data_mapping": mapping.get("series", []),
        "glyph_mapping": mapping.get("glyphs", []),
        "x": spec.get("x", {}),
        "y_axis": spec.get("y_axis", {}),
        "annotation": spec.get("annotation", {}),
        "significance_markers": spec.get("significance", []),
        "naming": spec.get("naming", {}),
        "legend": spec.get("legend", {}),
        "validation": validate,
        "export_report": export,
    }

    if verify.get("total_checks", 0) > 0 or verify.get("unverifiable"):
        result["source_value_verification"] = verify

    # fill output_contract fields by name
    contract = case.get("output_contract")
    mapping_map = _contract_map(spec, args.outdir)
    if isinstance(contract, dict) and contract:
        result["output_contract"] = {}
        for k in contract:
            v = mapping_map.get(k.lower(), "")
            result["output_contract"][k] = v
            if v == "":
                uncertainty.append("output_contract field '%s' not auto-mapped (fill if required)" % k)
    elif isinstance(contract, list) and contract:
        result["output_contract"] = {}
        for item in contract:
            k = item.get("name") or item.get("field") or item.get("key") or str(item)
            v = mapping_map.get(str(k).lower(), "")
            result["output_contract"][k] = v
            if v == "":
                uncertainty.append("output_contract field '%s' not auto-mapped (fill if required)" % k)

    result["uncertainty"] = uncertainty

    os.makedirs(os.path.dirname(os.path.abspath(args.result)) or ".", exist_ok=True)
    with open(args.result, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote %s (status=%s)" % (args.result, status))


if __name__ == "__main__":
    main()
