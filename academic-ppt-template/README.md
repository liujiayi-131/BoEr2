# 学术 PPT 模板与格式适配（academic-ppt-template）

一个可被 Agent 调用的 Skill：把论文内容真实套进指定学术 PPT 模板并做格式适配——母版/版式/占位符识别与套用、图表按容器等比缩放或裁切、整册版式一致并逐页校验导出。玻尔产品周赛「学术 PPT 模板与格式适配」赛题（challenge `ppt-710fbc72`）参赛作品。

## 解决什么问题

把演示稿迁到新模板不是换配色：母版、字号、图表比例、页内空间变化都会影响阅读，也可能挤出边界。常见失败：整段粘进默认模板、母版没继承、字压到不可读、图表拉伸、只改封面和前三页、导出字体替换图片丢失。

## 五个方向的覆盖

- **模板套用**：`inspect_template.py` 读版式/占位符/主题字体色，内容写占位符不另造文本框。
- **版式约束**：`layout-constraints.md` 字号阶梯、溢出处置、多图并排、跨页一致。
- **字体颜色**：`font-color.md` 中英搭配、主题色/强调色、对比度、字体缺失回退。
- **图表适配**：`fit_image.py` contain/cover 等比缩放或裁切，数据图不截坐标轴图例。
- **批量一致性**：`check_consistency.py` 全册标题位置/字号/页脚校验。

## 目录结构

```
SKILL.md                  主流程（8 步）+ 决策规则 + 自查清单
SUBMISSION.md             好任务/好作品/好效果
references/               template-application / figure-adaptation / batch-consistency / layout-constraints / font-color 等 11 份规则
scripts/                  run_pipeline / inspect_template / fit_image / check_consistency / build_pptx / render_preview / validate_outline
assets/                   outline-schema / result-template（含 template_application/consistency_check）/ example-outline
```

## 使用方式

运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 PPTX + PDF/PNG 预览 + `result.json`（含模板套用/一致性校验记录）。

```bash
# 一键完整链路：读模板 -> 生成(真套占位符+图表等比) -> 一致性校验 -> 渲染质检
python3 scripts/run_pipeline.py --outline outline.json --template template.pptx --outdir out/

# 或分步
python3 scripts/inspect_template.py --template template.pptx --json    # 读母版/版式/占位符/主题字体色
python3 scripts/fit_image.py --image fig3.png --width 7.5 --height 4.5 --mode contain
python3 scripts/build_pptx.py --outline outline.json --template template.pptx --out slides.pptx --report build_report.json
python3 scripts/check_consistency.py --pptx slides.pptx                # 分组一致性校验
python3 scripts/render_preview.py --pptx slides.pptx --outdir preview --json
```

依赖：Python 3 + `python-pptx` + `Pillow`；渲染用 LibreOffice + `pdftotext`/`pdftoppm`。
