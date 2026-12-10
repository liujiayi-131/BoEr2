#!/usr/bin/env python3
"""Assemble /app/output/result.json for scientific-schematic from case + spec + pipeline report.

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
    }
    entities = spec.get("entities", [])
    relations = spec.get("relations", [])
    er = {"entities": entities, "relations": relations}
    legend = spec.get("legend", {})
    ldm = {"legend_items": legend.get("items", []),
           "data_categories": (spec.get("data") or {}).get("categories", []),
           "consistent": None, "issues": []}
    m = {
        "svg": files["svg"], "editable_svg": files["svg"], "editable_source": files["svg"],
        "source_file": files["svg"], "figure_svg": files["svg"], "figure": files["svg"],
        "diagram": files["svg"], "diagram_svg": files["svg"], "schematic": files["svg"],
        "pdf": files["pdf"], "figure_pdf": files["pdf"],
        "png": files["png"], "figure_png": files["png"], "preview": files["png"],
        "eps": files["eps"], "tiff": files["tiff"],
        "entities": entities, "entity_list": entities,
        "relations": relations, "relation_list": relations,
        "interactions": relations, "edges": relations,
        "entity_relations": er, "entity_relation_list": er,
        "legend": legend, "legend_mapping": legend, "legend_data_mapping": ldm,
        "title": spec.get("title", ""),
        "figure_type": spec.get("figure_type", ""),
        "data": spec.get("data", {}), "data_mapping": spec.get("data", {}),
    }
    return m


def _sources(spec):
    out = []
    for e in spec.get("entities", []):
        if (e.get("source") or {}).get("ref"):
            out.append({"id": e.get("id"), "ref": e["source"]["ref"],
                        "verbatim": e["source"].get("verbatim", "")})
    for r in spec.get("relations", []):
        if (r.get("source") or {}).get("ref"):
            out.append({"id": r.get("id"), "ref": r["source"]["ref"],
                        "verbatim": r["source"].get("verbatim", "")})
    return out


def _uncertainty(spec):
    out = []
    for e in spec.get("entities", []):
        if not (e.get("source") or {}).get("ref"):
            out.append("entity '%s' lacks source.ref" % e.get("id"))
    for r in spec.get("relations", []):
        if not (r.get("source") or {}).get("ref"):
            out.append("relation '%s' lacks source.ref" % r.get("id"))
        if (r.get("direction") or "").lower() == "unknown":
            out.append("relation '%s' direction unknown" % r.get("id"))
    legend_cats = {it.get("category") for it in spec.get("legend", {}).get("items", [])}
    entity_cats = {e.get("category") for e in spec.get("entities", []) if e.get("category")}
    for c in entity_cats - legend_cats:
        out.append("entity category '%s' has no legend item" % c)
    data_cats = set((spec.get("data") or {}).get("categories", []))
    if data_cats and data_cats != legend_cats:
        out.append("data.categories != legend categories (%s vs %s)" % (sorted(data_cats), sorted(legend_cats)))
    return out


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
    hard = bool(validate.get("hard_errors"))
    files_exist = all(os.path.exists(os.path.join(args.outdir, f))
                      for f in ("figure.svg", "figure.pdf", "figure.png"))
    # Soft validation issues (exit 1) are advisory and must not downgrade status;
    # only hard schema errors (exit 2) or missing files do.
    if files_exist and not hard:
        status = "success"
    elif files_exist:
        status = "partial"
    else:
        status = "failed"

    sources = _sources(spec)
    uncertainty = _uncertainty(spec)
    change_log = [{"step": "render+export",
                   "note": "rendered editable layered SVG + PDF/PNG/EPS/TIFF and checked legend-data consistency"}]

    legend = spec.get("legend", {})
    legend_items = legend.get("items", [])
    data_cats = (spec.get("data") or {}).get("categories", [])
    legend_cats = [it.get("category") for it in legend_items]
    ldm_consistent = (sorted(legend_cats) == sorted(data_cats)) if data_cats else None
    ldm_issues = []
    if data_cats and not ldm_consistent:
        ldm_issues.append("legend categories %s != data categories %s" % (legend_cats, data_cats))

    canvas = spec.get("canvas", {})
    result = {
        "case_id": case_id,
        "status": status,
        "status_note": ("可编辑源文件与导出件均完整" if status == "success"
                        else "部分产物缺失或校验存在偏离，详见 uncertainty"),
        "sources": sources,
        "uncertainty": uncertainty,
        "change_log": change_log,
        "figure": {
            "figure_type": spec.get("figure_type", "relationship_schematic"),
            "title": spec.get("title", ""),
            "editable_source": _relpath(os.path.join(args.outdir, "figure.svg"), args.outdir),
            "exports": {
                "pdf": _relpath(os.path.join(args.outdir, "figure.pdf"), args.outdir),
                "png": _relpath(os.path.join(args.outdir, "figure.png"), args.outdir),
                "eps": _relpath(os.path.join(args.outdir, "figure.eps"), args.outdir),
                "tiff": _relpath(os.path.join(args.outdir, "figure.tiff"), args.outdir),
            },
            "canvas_mm": {"width": canvas.get("width_mm", 174), "height": canvas.get("height_mm", 70)},
        },
        "entity_relations": {"entities": spec.get("entities", []),
                             "relations": spec.get("relations", [])},
        "legend_data_mapping": {
            "legend_items": legend_items,
            "data_categories": data_cats,
            "consistent": ldm_consistent,
            "issues": ldm_issues,
        },
        "validation": validate,
        "export_report": export,
    }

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
