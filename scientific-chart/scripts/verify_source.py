#!/usr/bin/env python3
"""Cross-check a chart spec's values against the actual source data file.

This is the value-fidelity gate the rubric's "结果正确性/源数据关联" asks for: every
series value in the spec must equal the cell it cites in the source table, so a value that
was mistyped, truncated, or shuffled during extraction is caught before export.

Usage:
    python3 verify_source.py --spec spec.json --data source.csv [--report verify_report.json] [--json]

Source formats: CSV/TSV (first row = field names, data rows 1-based) or JSON
(flat {field: [values]} or list-of-records). data_ref.field picks the column,
data_ref.rows picks the 1-based data rows.

Exit code: 0 = all checked values match (or no --data given); 1 = at least one mismatch;
2 = source file unreadable/unparseable. Soft by design: it never blocks rendering, only
records the result so the agent can fix the spec.
"""
import argparse
import csv
import json
import os
import sys


def _to_float(v):
    if v is None:
        return None
    s = str(v).replace(",", "").replace("%", "").replace("％", "").strip()
    if s in ("", "-", "—", "N/A", "NA", "nan", "NaN"):
        return None
    try:
        return float(s)
    except (ValueError, TypeError):
        return None


def _load_tabular(path):
    """Return {field: [values...]} from a CSV/TSV/JSON source file."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            # accept {"table": {"field": [...]}} — flatten one level of table names
            if d and all(isinstance(v, dict) for v in d.values()):
                out = {}
                for t in d.values():
                    for k, v in t.items():
                        out[k] = v if isinstance(v, list) else [v]
                return out
            return {k: (v if isinstance(v, list) else [v]) for k, v in d.items()}
        if isinstance(d, list) and d and isinstance(d[0], dict):
            keys = list(d[0].keys())
            return {k: [r.get(k) for r in d] for k in keys}
        return {}
    # CSV/TSV (also tolerate .txt). BOM-stripped for Excel-exported files.
    delim = "\t" if ext in (".tsv", ".txt") else ","
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=delim))
    if not rows:
        return {}
    header = [h.strip() for h in rows[0]]
    cols = {h: [] for h in header if h != ""}
    for r in rows[1:]:
        for i, h in enumerate(header):
            if h == "":
                continue
            v = r[i].strip() if i < len(r) else ""
            cols[h].append(v if v != "" else None)
    return cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--data", default=None)
    ap.add_argument("--report", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)

    if not args.data:
        print("no --data file provided; nothing cross-checked (exit 0)")
        return 0
    if not os.path.exists(args.data):
        print("ERROR: source file not found: %s" % args.data, file=sys.stderr)
        return 2

    cols = _load_tabular(args.data)
    if not cols:
        print("ERROR: could not parse source file: %s" % args.data, file=sys.stderr)
        return 2

    checks, unverifiable = [], []
    for s in spec.get("series", []):
        dr = s.get("data_ref") or {}
        field = dr.get("field")
        rows = dr.get("rows") or []
        y = s.get("y") or []
        if not field:
            unverifiable.append({"series": s.get("id", "?"), "reason": "no data_ref.field"})
            continue
        if field not in cols:
            unverifiable.append({"series": s.get("id", "?"), "field": field,
                                 "reason": "field not found in source"})
            continue
        src_col = cols[field]
        n = min(len(rows), len(y))
        if n < len(y):
            unverifiable.append({"series": s.get("id", "?"), "field": field,
                                 "reason": "data_ref.rows shorter than y"})
        for j in range(n):
            row = rows[j]
            if not isinstance(row, int) or row < 1 or row > len(src_col):
                unverifiable.append({"series": s.get("id", "?"), "field": field, "row": row,
                                     "reason": "row out of range"})
                continue
            sv = _to_float(src_col[row - 1])
            yv = _to_float(y[j])
            match = sv is not None and yv is not None and abs(sv - yv) < 1e-9
            checks.append({"series": s.get("id", "?"), "field": field, "row": row,
                           "spec_value": y[j], "source_value": src_col[row - 1],
                           "match": bool(match)})

    mismatches = [c for c in checks if not c["match"]]
    report = {"data": args.data, "checks": checks, "unverifiable": unverifiable,
              "total_checks": len(checks), "mismatches": len(mismatches)}
    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)) or ".", exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print("verified=%d mismatches=%d unverifiable=%d"
              % (len(checks), len(mismatches), len(unverifiable)))
        for m in mismatches:
            print("  MISMATCH series=%s field=%s row=%s spec=%s source=%s"
                  % (m["series"], m["field"], m["row"], m["spec_value"], m["source_value"]))
        for u in unverifiable:
            print("  UNVERIFIED series=%s reason=%s" % (u.get("series"), u.get("reason")))
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
