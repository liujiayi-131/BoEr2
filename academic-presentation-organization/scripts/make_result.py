#!/usr/bin/env python3
"""Assemble /app/output/result.json from case.json + outline.json + output files.

Derives goal/audience/qa/narrative/page_evidence/speaker_notes_summary/version from the
outline (the single source of truth) and the files present in outdir, then fills
output_contract fields by name. This reduces the chance an Agent forgets fields.

Usage:
    python3 make_result.py --case /input/case.json --outline /app/work/outline.json \
        --outdir /app/output [--pptx /app/output/slides.pptx] --result /app/output/result.json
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


def _rel(p, outdir):
    if not p or not os.path.exists(p):
        return None
    p = os.path.abspath(p)
    o = os.path.abspath(outdir)
    return os.path.relpath(p, o) if p.startswith(o) else p


def _glob(outdir, suffix):
    out = []
    for root, _, files in os.walk(outdir):
        for f in files:
            if f.endswith(suffix):
                out.append(os.path.join(root, f))
    return sorted(out)


def _detect_pptx(outdir, case_id, explicit):
    if explicit and os.path.exists(explicit):
        return explicit
    cands = []
    for root, _, files in os.walk(outdir):
        for f in files:
            if f.endswith(".pptx"):
                cands.append(os.path.join(root, f))
    if not cands:
        return None
    for c in cands:
        b = os.path.basename(c)
        if case_id and b == case_id + "_slides.pptx":
            return c
        if b == "slides.pptx":
            return c
    pref = [c for c in cands if os.path.basename(c).startswith("slides_v")]
    return sorted(pref)[-1] if pref else sorted(cands)[-1]


def _detect_pdf(outdir, case_id, pptx):
    pdfs = _glob(outdir, ".pdf")
    if not pdfs:
        return None
    for p in pdfs:
        b = os.path.basename(p)
        if case_id and b == case_id + "_slides.pdf":
            return p
        if b == "slides.pdf":
            return p
    if pptx:
        want = os.path.splitext(os.path.basename(pptx))[0] + ".pdf"
        for p in pdfs:
            if os.path.basename(p) == want:
                return p
    return sorted(pdfs)[-1]


def _detect_version(outdir):
    vj = os.path.join(outdir, "versions.json")
    if os.path.exists(vj):
        data = _read(vj) or {}
        return data.get("current"), data
    nums = []
    for f in os.listdir(outdir):
        if f.startswith("slides_v") and f.endswith(".pptx"):
            core = f[len("slides_v"):-len(".pptx")]
            if core.isdigit():
                nums.append(int(core))
    return (("v%d" % max(nums)) if nums else "v1"), None


def _notes_summary(slides):
    need = ("transition", "emphasis", "supplement", "risk")
    missing = []
    for s in slides:
        notes = s.get("speaker_notes") or {}
        absent = [k for k in need if not (notes.get(k) or "").strip()]
        if absent:
            missing.append({"slide_id": s.get("id"), "missing": absent})
    if not missing:
        return "每页备注四段齐全", []
    return ("%d/%d 页备注四段不齐" % (len(missing), len(slides))), missing


def _uncertainty(outline):
    u = []
    for s in outline.get("slides", []):
        sid = s.get("id")
        if s.get("role") == "result" and not (s.get("figures") or s.get("tables")):
            u.append("slide %s: result 页无 figure/table，主张证据较弱" % sid)
        if s.get("evidence_strength") in ("weak", "speculative"):
            u.append("slide %s: 证据强度=%s，结论需保留限定" % (sid, s.get("evidence_strength")))
        for e in s.get("evidence", []):
            if e.get("kind") in ("figure", "table", "data") and not (e.get("unit") or e.get("conditions")):
                u.append("slide %s: %s 证据缺 unit/conditions" % (sid, e.get("kind")))
    return u


def _page_evidence(slides):
    return [{"slide_id": s.get("id"), "title": s.get("title", ""),
             "claim": s.get("claim", ""),
             "evidence_strength": s.get("evidence_strength"),
             "evidence": s.get("evidence", [])} for s in slides]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--outline", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--pptx", default=None)
    ap.add_argument("--result", required=True)
    args = ap.parse_args()

    case = _read(args.case) or {}
    outline = _read(args.outline) or {}
    case_id = case.get("case_id") or outline.get("case_id") or ""

    pptx = _detect_pptx(args.outdir, case_id, args.pptx)
    pdf = _detect_pdf(args.outdir, case_id, pptx)
    pngs = [p for p in _glob(args.outdir, ".png") if os.path.basename(p).startswith("slide")]
    diffs = [p for p in _glob(args.outdir, ".md")
             if "/diff" in p.replace(os.sep, "/") or os.path.basename(p).endswith("-vs-")]

    if pptx and pdf:
        status = "success"
    elif pptx:
        status = "partial"
    else:
        status = "failed"

    slides = outline.get("slides", [])
    goal = outline.get("goal", {})
    audience = outline.get("audience", {})
    qa = outline.get("qa", [])
    narrative = outline.get("narrative", {})
    version_current, version_data = _detect_version(args.outdir)
    notes_summary, notes_missing = _notes_summary(slides)
    uncertainty = _uncertainty(outline)
    if status == "partial":
        uncertainty.insert(0, "缺渲染 PDF/PNG 预览")
    if notes_missing:
        uncertainty.append("备注四段不齐的页: %s" % notes_missing)

    sources = []
    for key in ("paper", "paper_path", "source_path", "material"):
        if case.get(key):
            sources.append(case[key])
    if case.get("template") or case.get("template_path"):
        sources.append(case.get("template") or case.get("template_path"))
    if not sources:
        sources = [outline.get("title", "")]

    if version_data and version_data.get("change_log"):
        change_log = version_data["change_log"]
    else:
        change_log = [{"version": version_current, "what": "由 outline 生成并渲染",
                       "why": "初始成稿", "pages": [], "rolled_back_from": None}]

    result = {
        "case_id": case_id,
        "status": status,
        "status_note": ("可编辑源文件、渲染预览与证据映射均完整" if status == "success"
                        else "部分产物缺失，详见 uncertainty"),
        "presentation": {
            "editable_file": _rel(pptx, args.outdir),
            "rendered_pdf": _rel(pdf, args.outdir),
            "rendered_previews": [_rel(p, args.outdir) for p in pngs],
            "slide_count": len(slides),
            "max_slides": outline.get("max_slides") or case.get("max_slides"),
            "duration_min": outline.get("duration_min") or case.get("duration_min"),
            "template_used": case.get("template") or case.get("template_path") or "",
        },
        "goal": goal,
        "audience": audience,
        "qa": qa,
        "narrative": narrative,
        "page_evidence": _page_evidence(slides),
        "speaker_notes_summary": notes_summary,
        "version": {
            "current": version_current,
            "versions_file": _rel(os.path.join(args.outdir, "versions.json"), args.outdir),
            "diffs": [_rel(p, args.outdir) for p in diffs],
            "rolled_back_from": (version_data or {}).get("rolled_back_from"),
        },
        "sources": sources,
        "uncertainty": uncertainty,
        "change_log": change_log,
    }

    contract = case.get("output_contract")
    mapping = {
        "editable_file": _rel(pptx, args.outdir), "pptx": _rel(pptx, args.outdir),
        "slides": _rel(pptx, args.outdir), "presentation": _rel(pptx, args.outdir),
        "editable_source": _rel(pptx, args.outdir),
        "rendered_pdf": _rel(pdf, args.outdir), "pdf": _rel(pdf, args.outdir),
        "preview": pngs[0] if pngs else "", "previews": pngs, "rendered_previews": pngs,
        "goal": goal, "audience": audience, "qa": qa,
        "narrative": narrative, "page_evidence": _page_evidence(slides),
        "evidence": _page_evidence(slides),
        "speaker_notes_summary": notes_summary, "speaker_notes": notes_summary,
        "version": result["version"], "slide_count": len(slides),
        "sources": sources, "outline": outline,
    }
    if isinstance(contract, dict) and contract:
        result["output_contract"] = {}
        for k in contract:
            v = mapping.get(k.lower(), "")
            result["output_contract"][k] = v
            if v == "" or v is None:
                uncertainty.append("output_contract field '%s' not auto-mapped (fill if required)" % k)
    elif isinstance(contract, list) and contract:
        result["output_contract"] = {}
        for item in contract:
            k = item.get("name") or item.get("field") or item.get("key") or str(item)
            v = mapping.get(str(k).lower(), "")
            result["output_contract"][k] = v
            if v == "" or v is None:
                uncertainty.append("output_contract field '%s' not auto-mapped (fill if required)" % k)

    result["uncertainty"] = uncertainty

    os.makedirs(os.path.dirname(os.path.abspath(args.result)) or ".", exist_ok=True)
    with open(args.result, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote %s (status=%s)" % (args.result, status))


if __name__ == "__main__":
    main()
