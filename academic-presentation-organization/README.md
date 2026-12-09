# 学术汇报内容组织（academic-presentation-organization）

一个可被 Agent 调用的 Skill：按报告目标、听众与时长组织学术汇报——把"这次汇报要达成什么"转成可检查目标、在问题—方法—结果—结论骨架上安排叙事顺序、为每页确定唯一主张与证据强度、准备问答预案。玻尔产品周赛「按听众与时长组织学术汇报的 Skill」赛题（challenge `challenge-20870c35`）参赛作品。

## 解决什么问题

同一份研究，组会讲方法与进度、答辩讲创新与边界、评审讲结论与证据强度。难点是"哪些内容上页、按什么顺序讲、每页留一句什么话、被追问怎么办"，而不是把论文压缩一遍。

## 五个方向的覆盖

- **报告目标**：`report-goal.md` 把目标转成可检查句，导出页数/时长/结论强度。
- **听众**：`audience-model.md` 听众类型 → 背景比例/术语范围/证据深度。
- **叙事顺序**：`narrative-order.md` 起承转合，转折点单独立页。
- **重点信息**：`key-info.md` 每页唯一主张 + 证据强度标注（strong/moderate/weak/speculative）。
- **问答准备**：`qa-prep.md` 机制/数据/对照/局限四类追问预判 + 口径。

## 目录结构

```
SKILL.md                  主流程（8 步）+ 决策规则 + 自查清单
SUBMISSION.md             好任务/好作品/好效果
references/               report-goal / audience-model / narrative-order / key-info / qa-prep 等 12 份规则
scripts/                  plan_skeleton / build_pptx / render_preview / validate_outline
assets/                   outline-schema（含 goal/audience/evidence_strength/qa）/ result-template / example-outline
```

## 使用方式

运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 PPTX + PDF/PNG 预览 + `result.json`（含 goal/audience/qa/page_evidence）。

```bash
python3 scripts/plan_skeleton.py --goal novelty --audience reviewer --max-slides 8 --duration 12
python3 scripts/build_pptx.py --outline outline.json --template t.pptx --out slides.pptx
python3 scripts/render_preview.py --pptx slides.pptx --outdir preview
python3 scripts/validate_outline.py --outline outline.json
```

依赖：Python 3 + `python-pptx`；渲染用 LibreOffice + `pdftotext`/`pdftoppm`。
