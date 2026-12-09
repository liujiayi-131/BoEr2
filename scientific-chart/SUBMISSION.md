# 科研数据图表生成与编辑 · 提交说明

## 好任务

科研人员最终要交付的不是一段分析结论，而是一张能进论文、报告或汇报材料的数据图。这一步看似"画图"，实际要同时处理四件事：把源数据映射成正确图元（柱高、点位置、色阶、误差线长度）、按期刊调样式（字号、线宽、配色、面板、留白）、校验标注（轴标签、单位、图例、误差线、显著性、样本量）、并保留图与源数据的对应关系及可编辑源文件。

现有 Agent/工具的典型失败不是"画不出来"，而是"画得像但不准"：数值与源表对不上、图例与系列错配、坐标轴量级或单位写错、科学实体名称拼错、中文标注乱码、多面板对齐错位、导出是位图或文字被转曲无法再改、分辨率与色彩空间不达标。更麻烦的是这类失败往往不可见：图面很漂亮，却没人能说清每根柱子来自源数据哪一列哪一行。

本作品解决的核心问题：**让 Agent 从源数据稳定走通「数据→图元→标注校验→可编辑源文件」，每个图元可回溯到源字段与行号、图例与系列一一对应、交付件可编辑可复核可直接投稿**。

## 好作品

本作品是一个可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 结构模板），运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 SVG、PNG/PDF/TIFF/EPS、源数据映射与 `result.json`。

关键流程（七步），覆盖五个方向：

1. **读约束**：取 `case_id`、数据表路径、图型、画布尺寸、期刊参数、`output_contract`。
2. **解析源数据与图型**：读数据表确定 x 轴、系列、误差列、样本量与误差线含义。
3. **图表规格与源数据关联**（重点一、二）：`chart-schema.json` 每系列写 color/marker（图元）+ y/yerr（数值）+ data_ref{field,rows,table,unit}（源定位）。
4. **校验**：`validate_chart.py` 结构 + 源数据关联 + 图元映射 + 标注，硬错误不渲染。
5. **生成可编辑 SVG/PNG**（重点三）：`render_chart.py` matplotlib 出图，`svg.fonttype='none'` 文字可编辑、CJK 字体自动回退，输出 `data_mapping.json` 供图↔数据双向回溯。
6. **导出与期刊检查**：`export_figure.py` PDF/PNG/TIFF/EPS + 尺寸/分辨率/字体嵌入/色彩空间/透明背景检查。
7. **复核与 result.json**：逐系列核对图面数值==源表值，回填 `output_contract` + data_mapping/annotation/export_checks + status/sources/uncertainty/change_log。

输入：数据表、实验记录、论文 PDF、`case.json`。输出：可编辑 SVG + PNG/PDF/TIFF/EPS + 源数据映射 + 校验/导出报告 + `result.json`。适用：柱状、折线、散点、箱线、热图、多面板组合图。不负责：统计方法选择与显著性计算是否成立。

目录结构：`SKILL.md`、`references/`（chart-generation、source-data-association、style-annotation、editable-export、exception-handling）、`scripts/`（render_chart、export_figure、validate_chart、run_pipeline）、`assets/`（chart-schema、result-template、example-chart）。

## 好效果

平台用相同 3 个固定案例分别运行"基础 Agent"与"加载本 Skill 的 Agent"，在相同数据、画布与导出参数下比较。本 Skill 通过"结构化规格 + 确定性脚本 + 自动校验"，在以下方面相对基础 Agent 有稳定增益（方法层面的预期改善，实际分数以平台评测为准，本文不预设成绩）：

- **图元可回溯**：每系列 data_ref（字段+行号+表+单位）+ data_mapping.json，从图回溯到数据、从数据定位到图元。
- **图例数据一致**：颜色唯一 + 系列与图例一一对应，validate 强制检查。
- **标注完整**：轴单位、误差线含义（SD/SE/CI）、样本量、显著性显式记录并校验。
- **中文不乱码**：CJK 字体自动回退，SVG 文字可编辑可替换。
- **导出合规**：PDF 字体嵌入检查、PNG/TIFF 目标宽度×DPI 校验、EPS/TIFF 多格式、可转 CMYK、透明背景可控。
- **可复核可重跑**：validate/render/export 三段报告 + result.json 全链路记录，他人可复跑得到同一张图。

异常处理覆盖：数据缺列、空值、量级异常、标签过长、字体缺失、颜色重复、导出工具缺失、字体未嵌入、渲染崩溃等，均以 `status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。
