#!/usr/bin/env python3
"""Assemble /app/output/result.json for academic-ppt-template from case + outline + pipeline.

Reduces the chance an Agent forgets to fill output_contract fields or the
case_id/status/sources/uncertainty/change_log block. Standard fields are auto-filled from
the pipeline report (template application / figure adaptation / consistency / render QA);
output_contract fields are matched by name, otherwise left empty and recorded in
'uncertainty' so the result stays honest.

Usage:
    python3 make_result.py --case /input/case.json --outline /app/work/outline.json \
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


def _contract_map(outline, outdir):
    files = {
        "pptx": _relpath(os.path.join(outdir, "slides.pptx"), outdir),
        "pdf": _relpath(os.path.join(outdir, "preview", "slides.pdf"), outdir),
        "png": _relpath(os.path.join(outdir, "preview", "slide-01.png"), outdir),
        "report": _relpath(os.path.join(outdir, "pipeline_report.json"), outdir),
    }
    slides = outline.get("slides", [])
    m = {
        "pptx": files["pptx"], "slides_pptx": files["pptx"], "editable_file": files["pptx"],
        "presentation": files["pptx"], "deck": files["pptx"], "editable_source": files["pptx"],
        "pdf": files["pdf"], "rendered_pdf": files["pdf"], "preview_pdf": files["pdf"],
        "png": files["png"], "preview": files["png"], "rendered_preview": files["png"],
        "pipeline_report": files["report"], "report": files["report"],
        "slide_count": len(slides), "slides": slides, "slide_list": slides,
        "narrative": outline.get("narrative", {}),
        "page_evidence": outline.get("page_evidence", []),
        "evidence_mapping": outline.get("page_evidence", []),
        "goal": outline.get("goal", {}), "audience": outline.get("audience", {}),
        "qa": outline.get("qa", []),
        "title": outline.get("title", ""),
        "template": outline.get("template", {}).get("layout_map", []),
        "layout_map": outline.get("template", {}).get("layout_map", []),
    }
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--outline", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--result", required=True)
    args = ap.parse_args()

    case = _read(args.case) or {}
    outline = _read(args.outline) or {}
    pipe = _read(os.path.join(args.outdir, "pipeline_report.json")) or {}
    build = _read(os.path.join(args.outdir, "build_report.json")) or {}

    case_id = case.get("case_id") or outline.get("case_id") or ""
    steps = pipe.get("steps", {})
    slides_pptx = os.path.join(args.outdir, "slides.pptx")
    slides_pdf = os.path.join(args.outdir, "preview", "slides.pdf")

    # status: pptx must exist; pdf is a render/export requirement
    pptx_ok = os.path.exists(slides_pptx)
    pdf_ok = os.path.exists(slides_pdf)
    consistency_ok = pipe.get("consistency_ok", True)
    if pptx_ok and pdf_ok and consistency_ok:
        status = "success"
    elif pptx_ok:
        status = "partial"
    else:
        status = "failed"

    preview_dir = os.path.join(args.outdir, "preview")
    previews = []
    if os.path.isdir(preview_dir):
        previews = sorted([_relpath(os.path.join(preview_dir, f), args.outdir)
                           for f in os.listdir(preview_dir) if f.endswith(".png")])

    sources = []
    for src in (case.get("paper_path"), case.get("template_path"), case.get("sources")):
        if isinstance(src, str) and src:
            sources.append(src)
    if isinstance(case.get("sources"), list):
        sources += [s for s in case["sources"] if isinstance(s, str)]
    if outline.get("source_doc"):
        sources.append(outline["source_doc"])

    uncertainty = []
    consistency = steps.get("check_consistency", {})
    for iss in consistency.get("issues", []):
        uncertainty.append(str(iss))
    render_qa = steps.get("render_preview", {})
    for iss in render_qa.get("issues", []) if isinstance(render_qa, dict) else []:
        uncertainty.append("render: " + str(iss))
    for f in build.get("figures", []):
        if f.get("error"):
            uncertainty.append("figure %s: %s" % (f.get("source"), f.get("error")))
    if not pptx_ok:
        uncertainty.append("slides.pptx missing")
    if not pdf_ok:
        uncertainty.append("rendered PDF missing (LibreOffice may be unavailable)")

    # status_note + speaker-notes completeness summary + page evidence (top-level or per-slide)
    slides = outline.get("slides", [])
    notes_missing = [s.get("id") for s in slides
                     if not all(k in (s.get("speaker_notes") or {})
                                for k in ("transition", "emphasis", "supplement", "risk"))]
    speaker_notes_summary = ("每页备注四段齐全" if not notes_missing
                             else "缺备注四段的页: %s" % notes_missing)
    page_evidence = outline.get("page_evidence", [])
    if not page_evidence and slides:
        page_evidence = [{"slide_id": s.get("id"), "title": s.get("title"),
                          "claim": s.get("claim"), "evidence": s.get("evidence", [])}
                         for s in slides]
    status_note = ("可编辑源文件、渲染预览与证据映射均完整" if status == "success"
                   else "部分产物缺失或一致性存在偏离，详见 uncertainty")

    change_log = [{"step": "build+export",
                   "note": "built editable PPTX from template + outline, rendered PDF/PNG, checked batch consistency"}]

    result = {
        "case_id": case_id,
        "status": status,
        "status_note": status_note,
        "sources": sources,
        "uncertainty": uncertainty,
        "change_log": change_log,
        "version": {
            "current": outline.get("version", {}).get("current", "v1"),
            "versions_file": _relpath(os.path.join(args.outdir, "versions.json"), args.outdir),
            "diffs": outline.get("version", {}).get("diffs", []),
            "rolled_back_from": outline.get("version", {}).get("rolled_back_from"),
        },
        "speaker_notes_summary": speaker_notes_summary,
        "presentation": {
            "editable_file": _relpath(slides_pptx, args.outdir),
            "rendered_pdf": _relpath(slides_pdf, args.outdir),
            "rendered_previews": previews,
            "slide_count": build.get("slide_count", len(outline.get("slides", []))),
            "max_slides": outline.get("max_slides"),
            "duration_min": outline.get("duration_min"),
            "template_used": case.get("template_path", build.get("template")),
        },
        "template_application": {
            "layout_map": build.get("layout_map", []),
            "theme_fonts": build.get("theme_fonts", {}),
            "theme_colors": build.get("theme_colors", {}),
            "placeholder_fallbacks": build.get("placeholder_fallbacks", []),
            "inspect": steps.get("inspect_template", {}),
        },
        "figure_adaptation": build.get("figures", []),
        "consistency_check": consistency,
        "render_qa": render_qa if isinstance(render_qa, dict) else {},
        "narrative": outline.get("narrative", {}),
        "page_evidence": page_evidence,
        "goal": outline.get("goal", {}),
        "audience": outline.get("audience", {}),
        "qa": outline.get("qa", []),
        "validation": steps.get("validate_outline", {}),
    }

    # fill output_contract fields by name
    contract = case.get("output_contract")
    mapping_map = _contract_map(outline, args.outdir)
    mapping_map["figure_adaptation"] = result["figure_adaptation"]
    mapping_map["template_application"] = result["template_application"]
    mapping_map["consistency_check"] = result["consistency_check"]
    mapping_map["render_qa"] = result["render_qa"]
    mapping_map["page_evidence"] = page_evidence
    mapping_map["evidence_mapping"] = page_evidence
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
