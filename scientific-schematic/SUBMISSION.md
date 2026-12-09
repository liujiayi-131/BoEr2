# 科研示意图生成与编辑 · 提交说明

## 好任务

科研人员需要能直接进论文、答辩稿和基金本子的示意图：把实验流程、结构关系、机制链条画成读者一眼读懂、审稿人挑不出错误的图。现有 Agent 的失败高度集中：把"机制图"当"配图"生成，实体画错（抑制画成激活、上下游颠倒、包含画成并列），图里出现材料中不存在的基因名、浓度、时间点；图例与数据表对不上，颜色映射与分类数目不一致；输出只有位图，文字不可选、图层不可拆，改一个标签就要整张重画；导出件在分辨率、字体嵌入、线宽、色彩空间上不满足期刊要求。

本作品解决的核心问题：**让 Agent 从材料稳定走通「材料→实体关系清单→可编辑图稿→合规导出件」，每个元素可回溯、图例与数据逐项一致、源文件可继续维护**。

## 好作品

本作品是一个可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 结构模板），运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 SVG、PDF/PNG/TIFF/EPS 导出件、实体—关系清单与 `result.json`。

关键流程（七步），覆盖五个方向：

1. **读约束**：取 `case_id`、材料路径、图型、画布尺寸、期刊参数、`output_contract`。
2. **实体与关系抽取**（重点一）：`entity-relation-extraction.md` 产实体—关系清单，label 用原文、属性不臆造、激活/抑制方向不反、每元素带 `source.ref+verbatim`。
3. **图例与数据映射**（重点二）：`legend-data-mapping.md` 图例 category 与数据分类一一对应、颜色形状唯一、实体绑 category 继承配色、数据更新后重绘。
4. **校验**：`validate_diagram.py` 结构 + 可回溯 + 图例数据一致性，硬错误不渲染。
5. **结构层级与布局**：`structure-hierarchy.md`（激活/抑制/结合/包含的图形语法）+ `layout-spec.md`（拓扑分层、避让、字号层级）。
6. **可编辑源文件与导出**（重点三）：`render_schematic.py` 生成分层可编辑 SVG（`<g>` 分层、`<text>` 可编辑、font-family 可替换）；`export_figure.py` 出 PDF/PNG/TIFF/EPS + 期刊参数检查（尺寸/分辨率/字体嵌入/色彩空间）。
7. **复核与 result.json**：回读 SVG 对照清单，回填 `output_contract` + `entity_relations/legend_data_mapping/export_checks` + status/sources/uncertainty/change_log。

输入：论文 PDF、数据表、草图、`case.json`。输出：分层可编辑 SVG + PDF/PNG/TIFF/EPS + 实体关系清单 + 校验/导出报告 + `result.json`。适用：关系图、机制图、流程图、层级图。不负责：统计图表的数值计算、海报封面版式、艺术插画、论文写作。

目录结构：`SKILL.md`、`references/`（entity-relation-extraction、structure-hierarchy、layout-spec、legend-data-mapping、editable-export、exception-handling）、`scripts/`（render_schematic、export_figure、validate_diagram、run_pipeline）、`assets/`（entity-relation-schema、result-template、example）。

## 好效果

平台用相同 3 个固定案例分别运行"基础 Agent"与"加载本 Skill 的 Agent"，在相同材料、画布与导出参数下比较。本 Skill 通过"结构化清单 + 确定性脚本 + 自动校验"，在以下方面相对基础 Agent 有稳定增益（方法层面的预期改善，实际分数以平台评测为准，本文不预设成绩）：

- **正确性可回溯**：每实体/关系带 source.ref，validate 强制检查，杜绝凭空实体与方向错误。
- **图例数据一致**：颜色/形状由 category 统一驱动，数据分类与图例一一对应，改动数据重绘同步。
- **可编辑源**：分层 SVG + 可编辑文字 + 可替换字体 + 数据源 JSON，改标签/颜色重跑即更新，不整图重画。
- **导出合规**：PDF 字体嵌入检查、PNG/TIFF 目标宽度×DPI 校验、EPS/TIFF 多格式覆盖、可转 CMYK。
- **可复核**：validate/render/export 三段报告 + result.json 全链路记录，他人可复跑逐项核对。

异常处理覆盖：来源缺失、描述矛盾、图例数据不符、字体缺失、导出工具缺失、字体未嵌入、渲染崩溃等，均以 `status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。
