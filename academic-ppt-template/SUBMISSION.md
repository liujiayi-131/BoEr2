# 学术 PPT 模板与格式适配 · 提交说明

## 好任务

把一套学术演示稿迁到新模板，不是换配色就结束：母版、字号、图表比例和页内空间变化会影响阅读，也可能使内容挤出边界。科研人员在"模板与格式适配"场景里要稳定完成模板套用、版式约束、字体颜色、图表适配和批量一致性。

现有 Agent/工具的典型失败：论文原文整段粘进默认模板，母版与版式没有真正继承；文本框溢出后靠把字号压到不可读硬塞；图表图片被拉伸变形，图号与正文引用错位；只把封面和前三页修好，其余页面仍是旧模板；导出 PDF 后字体被替换、图片丢失。结果看起来"像一份 PPT"，却难以进入真实科研流程。

本作品解决的核心问题：**让 Agent 把论文内容真实套进指定模板（继承关系可查）、图表按容器等比适配、整册版式一致并逐页校验导出**。

## 好作品

本作品是一个可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 结构模板），运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 PPTX、真实 PDF/PNG 预览与 `result.json`。

关键流程（八步），覆盖五个方向：

1. **读约束**：取 `case_id`、论文/模板路径、页数、`output_contract`。
2. **模板套用**（重点一）：`inspect_template.py` 读母版/版式/占位符/主题字体/主题色；内容写入正确版式占位符，主题字体色不覆盖；占位符缺失按"复用版式→新增同规格文本框→保留母版背景"替代并记 `change_log`。
3. **解析论文与图表**：建图/表索引，判图性质与数据可得性。
4. **内容→版式映射**：按角色选版式，每页一个主张+证据+备注。
5. **图表适配**（重点二）：`fit_image.py` 等比缩放/裁切——数据图 contain（不裁坐标轴图例）、照片 cover（中心裁切）、禁止拉伸；统一图号与正文引用，矢量/位图混排处理。
6. **字体颜色与版式约束**：`font-color.md` 主题字体色继承、中英搭配、缺失替代；`layout-constraints.md` 字号阶梯（标题≥20/正文12–16/图注9–11pt）、溢出先删字再缩图再拆页。
7. **批量一致性与导出**（重点三）：`check_consistency.py` 校验标题位置/字号/页脚全册一致；`render_preview.py` 导出 PDF/PNG + 页数/空白/缺字质检；导出件与 pptx 逐页一致。
8. **result.json**：回填 `output_contract` 全字段 + `case_id` + template_application/figure_adaptation/consistency_check/status/sources/uncertainty/change_log。

输入：论文 PDF、模板 PPTX、数据表/图片、`case.json`。输出：可编辑 PPTX + PDF/PNG 预览 + 页级证据映射 + 模板套用/一致性校验记录 + `result.json`。适用：论文+模板组合成渲染一致、可继续编辑的演示稿。不负责：论文精读、科研绘图素材生产、PPT 软件开发。

目录结构：`SKILL.md`、`references/`（template-application、figure-adaptation、batch-consistency、layout-constraints、font-color 等 11 份规则）、`scripts/`（run_pipeline 一键链路、inspect_template、fit_image、check_consistency、build_pptx、render_preview、validate_outline）、`assets/`（outline/result 结构定义与示例）。

`run_pipeline.py` 把四个确定性步骤（读模板→生成→一致性校验→渲染质检）串成一次调用，输出 `pipeline_report.json` 汇总模板套用/图表适配/一致性/渲染四段记录；`build_pptx.py` 真实写入 title/body/picture 占位符（继承主题字体色）、按容器 contain/cover 等比缩放或裁切图表、图注紧跟图下方，并输出每页 `layout_map` 与图表 fit 决策。

## 好效果

平台用相同 3 个固定案例分别运行"基础 Agent"与"加载本 Skill 的 Agent"，在相同论文、相同模板、相同导出环境下比较。本 Skill 通过"规则 + 确定性脚本 + 结构校验"，在以下方面相对基础 Agent 有稳定增益（方法层面的预期改善，实际分数以平台评测为准，本文不预设成绩）：

- **模板真套用**：`inspect_template.py` 先读版式/占位符/主题字体色，内容写占位符不另造文本框，继承关系可查。
- **图表不变形**：`fit_image.py` 按容器 contain/cover 等比缩放或中心裁切，数据图不截坐标轴图例。
- **整册一致性**：`check_consistency.py` 全册扫描标题位置/字号/页脚，偏离自动上报。
- **导出可核验**：源 pptx + PDF/PNG 逐页一致，字体替换/图片丢失/空白页都被记录。
- **可复跑**：模板套用/图表适配/一致性校验/导出结果全部写进 `result.json`，他人可按记录逐页核对。

异常处理覆盖：模板缺版式、占位符缺失、文本框溢出、字体缺失、图表源文件失效、导出失败等，均以 `status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。
