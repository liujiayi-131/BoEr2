# BoEr2 — 科研可视化与学术汇报 Skill 集合

面向科研工作流的一组可复用 Skill：把论文、数据、实验记录组织成**可编辑、可追溯、可复核**的图稿与演示文件。每个 Skill 遵循统一交付规范——读 `/input/case.json` 与 `/input/task.md` → 产出可编辑源文件 + 目标导出件 + `result.json`（回填 `output_contract` 全字段 + `case_id` + status/sources/uncertainty/change_log）。

## Skill 清单

| # | Skill | 说明 | 目录 |
|-|-|-|-|
| 1 | scientific-schematic | 科研示意图：实体—关系抽取 + 分层可编辑 SVG + 导出 | [scientific-schematic](scientific-schematic/) |
| 2 | scientific-chart | 科研数据图表：柱/折/散点/箱线/热图 + 源数据映射 | [scientific-chart](scientific-chart/) |
| 3 | bio-pathway-diagram | 生物机制图/通路图：实体关系 + 空间位置 + 数据编码 | [bio-pathway-diagram](bio-pathway-diagram/) |
| 4 | experimental-setup-diagram | 实验装置/流程图/技术路线：编号步骤 + 阶段泳道 | [experimental-setup-diagram](experimental-setup-diagram/) |
| 5 | graphical-abstract | 科研图形摘要：面板—要点 + 数据视觉编码 + 比例尺 | [graphical-abstract](graphical-abstract/) |
| 6 | paper-to-academic-ppt | 论文转学术 PPT：页级主张 + 证据映射 + 讲稿备注 | [paper-to-academic-ppt](paper-to-academic-ppt/) |
| 7 | academic-ppt-generation | 学术 PPT 生成：内容取舍 + 页序规划 + 图表还原 | [academic-ppt-generation](academic-ppt-generation/) |
| 8 | academic-presentation-organization | 学术汇报组织：目标/听众/页数/时长 + 证据映射 | [academic-presentation-organization](academic-presentation-organization/) |
| 9 | academic-ppt-template | PPT 模板与格式适配：母版继承 + 图表适配 + 批量一致性 | [academic-ppt-template](academic-ppt-template/) |

## 通用约定

- **输入**：`/input/case.json`（`case_id`、材料路径、`output_contract`）+ `/input/task.md`。
- **输出**：可编辑源文件（分层 SVG / PPTX）+ PDF/PNG 预览 + 导出件（PDF/TIFF/EPS）+ `result.json`。
- **可核验**：每个元素带 `source` 定位，脚本可复跑，`change_log`/`uncertainty` 诚实记录。
- **无 cairosvg/Inkscape 依赖**：SVG 由脚本直出，PDF/PNG 由 matplotlib 生成，EPS/TIFF 由 poppler/Pillow 生成。

各 Skill 的使用方式、依赖与示例见各自目录下的 `SKILL.md` 与 `README.md`。
