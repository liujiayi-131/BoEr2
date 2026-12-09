#!/usr/bin/env python3
"""Emit a default page-sequence skeleton from report goal + audience + slide budget.

Usage:
    python3 plan_skeleton.py --goal novelty --audience reviewer --max-slides 8 --duration 12
    # -> JSON: {"goal":..., "audience":..., "pages": [{"role":"title","count":1,"note":"..."}]}

This is a deterministic starting point for page planning; the agent then fills each
page with claims/evidence/notes. Rules match references/report-goal.md,
references/audience-model.md and references/narrative-order.md.
"""
import argparse
import json

# base slide counts per role (before adjustments)
BASE = [
    ("title", 1), ("motivation", 1), ("gap", 1), ("method", 1),
    ("result", 3), ("comparison", 1), ("limitation", 1), ("conclusion", 1),
]

GOAL_ADJ = {
    "novelty": {"comparison": +1, "motivation": -1},
    "correctness": {"method": +1, "limitation": 0},
    "progress-risk": {"limitation": +1, "result": 0},
    "funding": {"motivation": +1, "result": -1},
    "teaching": {"motivation": +1, "method": -1},
}
AUD_ADJ = {
    "advisor": {"motivation": -1, "method": 0},
    "reviewer": {"comparison": 0, "limitation": 0},
    "peer": {"motivation": -1, "method": +1},
    "funder": {"motivation": +1, "result": -1},
    "collaborator": {"limitation": +1, "method": -1},
    "manager": {"motivation": +1, "result": -1, "conclusion": 0},
}
ROLE_NOTE = {
    "title": "标题页：一句话点题",
    "motivation": "为什么重要（按听众调整背景比例）",
    "gap": "缺什么、本文补什么",
    "method": "核心做法+关键条件+对照设计",
    "result": "一个主张+一张图/表",
    "comparison": "与基线/文献对比（创新点在此突出）",
    "limitation": "适用边界、样本量、未做",
    "conclusion": "结论+意义（可带走的一句）",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--goal", required=True, choices=sorted(GOAL_ADJ))
    ap.add_argument("--audience", required=True, choices=sorted(AUD_ADJ))
    ap.add_argument("--max-slides", type=int, default=10)
    ap.add_argument("--duration", type=float, default=None)
    args = ap.parse_args()

    counts = dict(BASE)
    for role, delta in GOAL_ADJ[args.goal].items():
        counts[role] = max(0, counts.get(role, 0) + delta)
    for role, delta in AUD_ADJ[args.audience].items():
        counts[role] = max(0, counts.get(role, 0) + delta)

    total = sum(counts.values())
    # trim to budget: first reduce result/comparison, then motivation/gap
    order = list(BASE)
    while total > args.max_slides:
        trimmed = False
        for role, _ in reversed(order):
            if role in ("title", "conclusion"):
                continue
            if counts.get(role, 0) > 0:
                counts[role] -= 1
                total -= 1
                trimmed = True
                break
        if not trimmed:
            break

    pages = [{"role": r, "count": counts.get(r, 0), "note": ROLE_NOTE[r]} for r, _ in order
             if counts.get(r, 0) > 0]
    out = {
        "goal": args.goal,
        "audience": args.audience,
        "max_slides": args.max_slides,
        "duration_min": args.duration,
        "total_slides": sum(p["count"] for p in pages),
        "pages": pages,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
