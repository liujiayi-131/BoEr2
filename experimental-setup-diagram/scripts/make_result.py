#!/usr/bin/env python3
"""Assemble /app/output/result.json from case.json + spec.json + pipeline_report.json.

This reduces the chance that an Agent forgets to fill output_contract fields or the
case_id/status/sources/uncertainty/change_log block. Standard fields are auto-filled;
output_contract fields are matched by name when possible, otherwise left as empty strings
and recorded in 'uncertainty' so the result stays honest.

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


def _contract_map(case, spec, outdir):
    """Name-based mapping for common output_contract fields -> value."""
    files = {
        "svg": _relpath(os.path.join(outdir, "figure.svg"), outdir),
        "pdf": _relpath(os.path.join(outdir, "figure.pdf"), outdir),
        "png": _relpath(os.path.join(outdir, "figure.png"), outdir),
        "eps": _relpath(os.path.join(outdir, "figure.eps"), outdir),
        "tiff": _relpath(os.path.join(outdir, "figure.tiff"), outdir),
    }
    m = {
        "svg": files["svg"], "editable_svg": files["svg"], "editable_source": files["svg"],
        "source_file": files["svg"], "figure_svg": files["svg"], "diagram_svg": files["svg"],
        "diagram": files["svg"], "figure": files["svg"],
        "pdf": files["pdf"], "figure_pdf": files["pdf"],
        "png": files["png"], "figure_png": files["png"], "preview": files["png"],
        "eps": files["eps"], "tiff": files["tiff"],
        "entities": spec.get("entities", []), "entity_list": spec.get("entities", []),
        "steps": spec.get("entities", []), "step_list": spec.get("entities", []),
        "relations": spec.get("relations", []), "relation_list": spec.get("relations", []),
        "interactions": spec.get("relations", []), "edges": spec.get("relations", []),
        "legend": spec.get("legend", {}), "legend_mapping": spec.get("legend", {}),
        "naming": spec.get("naming", {}),
        "phases": spec.get("phases", []), "phase_list": spec.get("phases", []),
        "compartments": spec.get("compartments", []),
        "title": spec.get("title", ""),
    }
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--result", required=True)
    args = ap.parse_args()

    case = _read(args.case) or {}
    spec = _read(args.spec) or {}
    pipe = _read(os.path.join(args.outdir, "pipeline_report.json")) or {}
    export = _read(os.path.join(args.outdir, "export_report.json")) or {}

    case_id = case.get("case_id") or spec.get("case_id") or ""
    validate = pipe.get("steps", {}).get("validate", {})
    svg_ok = os.path.exists(os.path.join(args.outdir, "figure.svg"))
    core_ok = all(os.path.exists(os.path.join(args.outdir, f))
                  for f in ("figure.svg", "figure.pdf", "figure.png"))
    hard = bool((validate or {}).get("hard_errors"))
    # soft issues (exit 1) are advisory and must NOT downgrade the status; only missing
    # files or hard errors do. run_pipeline already aborts on hard errors.
    if core_ok and not hard:
        status = "success"
    elif svg_ok:
        status = "partial"
    else:
        status = "failed"

    # sources: union of source.ref from entities + relations
    sources = []
    for e in spec.get("entities", []):
        if (e.get("source") or {}).get("ref"):
            sources.append({"id": e.get("id"), "ref": e["source"]["ref"],
                            "verbatim": e["source"].get("verbatim", "")})
    for r in spec.get("relations", []):
        if (r.get("source") or {}).get("ref"):
            sources.append({"id": r.get("id"), "ref": r["source"]["ref"],
                            "verbatim": r["source"].get("verbatim", "")})

    # uncertainty: speculative/unknown relations + entities without entity_id
    uncertainty = []
    for r in spec.get("relations", []):
        if (r.get("evidence") or "").lower() in ("speculative", "weak"):
            uncertainty.append("relation %s marked %s (to confirm)" % (r.get("id"), r.get("evidence")))
        if (r.get("direction") or "").lower() == "unknown":
            uncertainty.append("relation %s direction unknown" % r.get("id"))
    for e in spec.get("entities", []):
        if not e.get("entity_id") and not (e.get("source") or {}).get("ref"):
            uncertainty.append("entity %s lacks entity_id/source" % e.get("id"))
    if not uncertainty:
        uncertainty = []

    # change_log: default entry describing what was produced
    change_log = [{"step": "render", "note": "produced editable SVG + PDF/PNG/EPS/TIFF from spec"}]

    result = {
        "case_id": case_id,
        "status": status,
        "sources": sources,
        "uncertainty": uncertainty,
        "change_log": change_log,
        "figure": {
            "figure_type": spec.get("figure_type", "apparatus_and_technical_route"),
            "title": spec.get("title", ""),
            "editable_source": _relpath(os.path.join(args.outdir, "figure.svg"), args.outdir),
            "exports": {
                "pdf": _relpath(os.path.join(args.outdir, "figure.pdf"), args.outdir),
                "png": _relpath(os.path.join(args.outdir, "figure.png"), args.outdir),
                "eps": _relpath(os.path.join(args.outdir, "figure.eps"), args.outdir),
                "tiff": _relpath(os.path.join(args.outdir, "figure.tiff"), args.outdir),
            },
        },
        "naming": spec.get("naming", {}),
        "entities": spec.get("entities", []),
        "relations": spec.get("relations", []),
        "phases": spec.get("phases", []),
        "compartments": spec.get("compartments", []),
        "legend": spec.get("legend", {}),
        "validation": validate,
        "export_report": export,
    }

    # fill output_contract fields
    contract = case.get("output_contract")
    mapping = _contract_map(case, spec, args.outdir)
    if isinstance(contract, dict) and contract:
        result["output_contract"] = {}
        for k in contract:
            result["output_contract"][k] = mapping.get(k.lower(), "")
            if mapping.get(k.lower(), "") == "":
                uncertainty.append("output_contract field '%s' not auto-mapped (fill if required)" % k)
    elif isinstance(contract, list) and contract:
        result["output_contract"] = {}
        for item in contract:
            k = item.get("name") or item.get("field") or item.get("key") or str(item)
            result["output_contract"][k] = mapping.get(str(k).lower(), "")
            if mapping.get(str(k).lower(), "") == "":
                uncertainty.append("output_contract field '%s' not auto-mapped (fill if required)" % k)

    result["uncertainty"] = uncertainty

    os.makedirs(os.path.dirname(os.path.abspath(args.result)) or ".", exist_ok=True)
    with open(args.result, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote %s (status=%s)" % (args.result, status))


if __name__ == "__main__":
    main()
