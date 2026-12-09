# 科研数据图表生成与编辑（scientific-chart）

一个可被 Agent 调用的 Skill：从表格、统计结果或实验记录生成与编辑科研数据图表——柱状/折线/散点/箱线/热图/多面板，数据到图元映射可解释、图元与源数据字段行号双向可回溯、输出可编辑矢量文件并做期刊导出检查。玻尔产品周赛「科研数据图表生成与编辑」赛题（challenge `challenge-1bd90d8a`）参赛作品。

## 解决什么问题

把源数据画成能进论文、报告的数据图，且图与数据不脱节。常见失败：数值与源表对不上、图例与系列错配、单位量级写错、科学名称拼错、中文乱码、导出位图无法再改、分辨率色彩不达标。

## 五个方向的覆盖

- **数据图表生成**：`chart-generation.md` 六种图型 + 数据到图元（柱高/点位置/色阶）映射。
- **样式调整**：`style-annotation.md` 字号/配色/图例/留白规则化。
- **标注校验**：轴单位、误差线含义、样本量、显著性显式记录并校验。
- **源数据关联**：`source-data-association.md` data_ref（字段+行号+表+单位）+ data_mapping.json 双向回溯。
- **可编辑源与导出**：`editable-export.md` 可编辑 SVG + PDF/PNG/TIFF/EPS + 期刊检查。

## 目录结构

```
SKILL.md                  主流程（7 步）+ 决策规则 + 自查清单
SUBMISSION.md             好任务/好作品/好效果
references/               chart-generation / source-data-association / style-annotation / editable-export / exception-handling
scripts/                  render_chart / export_figure / validate_chart / run_pipeline
assets/                   chart-schema / result-template / example-chart
```

## 使用方式

运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 SVG + 导出件 + 源数据映射 + `result.json`。

```bash
# 一键：校验 -> 生成可编辑 SVG/PNG -> 导出 PDF/TIFF/EPS -> 汇总报告
python3 scripts/run_pipeline.py --spec spec.json --outdir out/ --width-mm 174 --dpi 600

# 或分步
python3 scripts/validate_chart.py --spec spec.json
python3 scripts/render_chart.py --spec spec.json --out figure.svg --png figure.png
python3 scripts/export_figure.py --svg figure.svg --outdir out/ --width-mm 174 --dpi 600
```

依赖：Python 3 + `matplotlib`（SVG/PDF/PNG）+ `Pillow`（TIFF）+ `pdftocairo`/`pdffonts`（EPS/字体检查）。不依赖 cairosvg。
