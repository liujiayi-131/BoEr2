# 科研示意图生成与编辑（scientific-schematic）

一个可被 Agent 调用的 Skill：从科研材料（文字描述、数据表、草图）生成与编辑科研示意图——抽取可回溯的实体—关系清单、生成分层可编辑 SVG、图例与数据一一对应映射并支持数据更新后重绘、导出 PDF/EPS/SVG/TIFF/PNG 并做期刊参数检查。玻尔产品周赛「科研示意图生成与编辑」赛题（challenge `challenge-98e5a474`）参赛作品。

## 解决什么问题

把实验流程、结构关系、机制链条画成一眼可读、审稿人挑不出错的图，且图可继续维护。常见失败：实体画错（抑制当激活、上下游颠倒、包含当并列）、图里出现材料中不存在的名字/数值、图例与数据对不上、只有位图改一个标签就要整图重画、导出不满足期刊分辨率/字体/色彩要求。

## 五个方向的覆盖

- **实体与关系抽取**：`entity-relation-extraction.md` 产实体—关系清单，每元素带来源定位。
- **结构层级**：`structure-hierarchy.md` 激活/抑制/结合/包含的图形语法与端符。
- **空间布局**：`layout-spec.md` 拓扑分层、避让、字号层级。
- **图例数据映射**：`legend-data-mapping.md` 类别一一对应、颜色形状唯一、数据更新重绘。
- **可编辑源与导出**：`editable-export.md` 分层 SVG + 可编辑文字 + PDF/PNG/TIFF/EPS + 期刊检查。

## 目录结构

```
SKILL.md                  主流程（7 步）+ 决策规则 + 自查清单
SUBMISSION.md             好任务/好作品/好效果
references/               entity-relation-extraction / structure-hierarchy / layout-spec / legend-data-mapping / editable-export / exception-handling
scripts/                  render_schematic / export_figure / validate_diagram / run_pipeline
assets/                   entity-relation-schema / result-template / example-entity-relations
```

## 使用方式

运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 SVG + 导出件 + `result.json`。

```bash
# 一键：校验 -> 生成可编辑 SVG -> 导出 PDF/PNG/TIFF/EPS -> 汇总报告
python3 scripts/run_pipeline.py --spec spec.json --outdir out/ --width-mm 174 --dpi 600

# 或分步
python3 scripts/validate_diagram.py --spec spec.json
python3 scripts/render_schematic.py --spec spec.json --out figure.svg
python3 scripts/export_figure.py --svg figure.svg --outdir out/ --width-mm 174 --dpi 600
```

依赖：Python 3 + `matplotlib`（SVG/PDF/PNG）+ `Pillow`（TIFF）+ `pdftocairo`/`pdffonts`（EPS/字体检查）。不依赖 cairosvg/Inkscape。
