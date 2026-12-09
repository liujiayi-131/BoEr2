# 学术汇报内容组织 · 提交说明

## 好任务

学术汇报不是把论文压缩一遍。同一份研究，组会要讲清方法与进度，答辩要讲清创新点与边界，评审要讲清结论与证据强度；听众、时长、页数、模板、图表和问答压力共同约束着"哪些内容上页、按什么顺序讲、每页留一句什么话"。

现有 Agent 在这个环节的典型表现是：把摘要和 Results 逐段搬成页面，页数与时长脱节，图表与页内结论不对应，公式和引用编号错位，讲解备注缺失或与页面重复，导出后字体/配色/母版不合规，被追问时没有任何准备。

本作品解决的核心问题：**让 Agent 把"这次汇报要达成什么"转成可检查的目标，据此安排叙事顺序与逐页重点信息（含证据强度），并为可能的追问准备好口径**。

## 好作品

本作品是一个可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 结构模板），运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 PPTX、真实 PDF/PNG 预览与 `result.json`。

关键流程（八步），覆盖五个方向：

1. **读约束**：取 `case_id`、论文/模板路径、听众/时长/页数、`output_contract`。
2. **定报告目标**（重点一）：`report-goal.md` 把目标转成可检查句，确定页数/时长/结论强度。
3. **定位听众**（重点二）：`audience-model.md` 定听众类型/先验知识/关注点，导出背景比例、术语范围、证据深度。
4. **解析论文与证据**：建图/表索引，判图性质与数据可得性。
5. **规划叙事顺序**（重点三）：`narrative-order.md` 在"问题—方法—结果—结论"骨架上安排起承转合，转折点单独立页；`plan_skeleton.py` 由 goal+audience+页数预算生成默认页序骨架。
6. **写重点信息**（重点四）：`key-info.md` 每页唯一主张 + 证据强度标注（strong/moderate/weak/speculative），段落压成一句结论，结论强度不超证据强度。
7. **讲解备注**：每页 `transition/emphasis/supplement/risk` 四段，与页面文字分离。
8. **问答预案 + result.json**（重点五）：`qa-prep.md` 预判机制/数据/对照/局限四类追问，每条写 `question/ref_slide/backup_slide/answer_line`；result.json 回填 `output_contract` 全字段 + `case_id` + goal/audience/qa/status/sources/uncertainty/change_log。

输入：论文 PDF、结果段落或提纲、模板 PPTX、`case.json`（含听众/时长/页数约束）。输出：可编辑 PPTX + PDF/PNG 预览 + 页级证据映射 + 问答预案 + `result.json`。适用：组会/答辩/评审/基金等不同听众的汇报内容组织。不负责：论文精读、学术写作成稿、科研绘图素材生产。

目录结构：`SKILL.md`、`references/`（report-goal、audience-model、narrative-order、key-info、qa-prep 等 12 份规则）、`scripts/`（plan_skeleton、build_pptx、render_preview、validate_outline）、`assets/`（outline/result 结构定义与示例）。

## 好效果

平台用相同 3 个固定案例分别运行"基础 Agent"与"加载本 Skill 的 Agent"，在相同论文、相同听众与时长设定下比较。本 Skill 通过"规则 + 确定性脚本 + 结构校验"，在以下方面相对基础 Agent 有稳定增益（方法层面的预期改善，实际分数以平台评测为准，本文不预设成绩）：

- **目标闭环**：goal 可检查句驱动页数/时长/结论强度，逐页问"是否服务目标"，避免段落搬移。
- **听众适配**：听众类型表决定背景比例/术语/证据深度，同一研究不同讲法。
- **叙事有转折**：起承转合 + 转折点单独立页，不按论文目录搬运。
- **结论强度可控**：每页证据强度标注，`validate_outline.py` 校验，防止过度声称。
- **问答有准备**：机制/数据/对照/局限四类追问预判 + 可引用页/备用页/口径，被追问不空场。
- **可核验**：每页 `evidence` 可回溯 + 源文件/渲染件，取舍过程可复核。

异常处理覆盖：论文缺图、图表分辨率不足、公式/符号丢失、模板与内容冲突、字体缺失、导出失败、超时等，均以 `status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。
