# 学术 PPT 生成与编辑 · 提交说明

## 好任务

科研人员几乎每隔一段时间就要把同一份研究材料"翻译"成幻灯片：组会、开题、中期、答辩、项目评审、基金申请。这一步的难点不是把论文段落复制进页面，而是取舍与重排——哪些结果值得单独占一页、方法压到几条、图 3 和图 4 谁先出现、一页放几个要点听众才跟得上。

现有 Agent/工具的失败相当集中：把摘要或段落整段塞进文本框、页面被压满；关键数字从正文抄错或按印象取整、图注与图上标注对不上；图表位置放占位图或凭空生成的曲线；改一页时顺手改坏母版和后面所有页；多轮迭代后回不到上一版、说不清哪版是交付版；导出后字体被替换、文字溢出、图片被裁。

本作品解决的核心问题：**让 Agent 从论文/结果段落/提纲出发，稳定生成一版页序可讲、图表可核验、可编辑、可逐版比对与回退的学术演示稿**。

## 好作品

本作品是一个可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 结构模板），运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 PPTX、真实 PDF/PNG 预览、版本 diff 与 `result.json`。

关键流程（八步），重点覆盖五个方向中的页面生成、内容编辑、图表插入、版本迭代：

1. **读约束**：取 `case_id`、论文/模板路径、听众/时长/页数、`output_contract`。
2. **解析论文与图表**：`pdftotext -layout` + 逐页渲染，建立图/表索引，判图性质与数据可得性。
3. **页序规划与叙事角色**（重点一）：`page-planning.md` 给每页标注 `role`（title/motivation/gap/method/result/comparison/limitation/conclusion），先列候选再按听众与页数取舍，默认页序 title→…→conclusion，可换受众调整。
4. **页结构与证据映射**：一页一主张；每页 `evidence` 含 `ref/location/verbatim/unit/conditions/note`，编号用原文、单位条件保留、防张冠李戴。
5. **讲解备注**：每页 `transition/emphasis/supplement/risk` 四段，与页面文字分离。
6. **图表插入**（重点二）：`figure-insertion.md` 决策树——有数据表/数值用 `redraw_chart.py` 重绘并标注来源；位图/照片/无数值引用原图+逐字图注；绝不放占位图或凭空曲线。
7. **生成可编辑 PPTX**：`build_pptx.py` 在模板母版/版式上排版，不覆盖模板样式，支持副标题/双栏/溢出告警。
8. **渲染质检 + 版本记录 + result.json**（重点三）：`render_preview.py` 渲染回读质检；`versioning.md` 每版存 `_vN.pptx`、`diff_slides.py` 出逐页 diff、`change_log` 记 what/why/pages、支持回退；result.json 回填 `output_contract` 全字段 + `case_id` + status/sources/uncertainty/change_log/version。

输入：论文 PDF、结果段落或提纲、模板 PPTX、`case.json`。输出：可编辑 PPTX + PDF/PNG 预览 + 逐页 diff + 版本记录 + `result.json`。适用：生成单页或整稿骨架、按指令编辑内容、插入论文图表、多轮迭代。不负责：论文精读综述、科研绘图算法本身、学术写作润色、PPT 软件开发。

目录结构：`SKILL.md`、`references/`（十份规则：page-planning、figure-insertion、versioning、content-editing 等）、`scripts/`（五个脚本：build_pptx、render_preview、redraw_chart、diff_slides、validate_outline）、`assets/`（outline/result 结构定义与示例）。

## 好效果

平台用相同 3 个固定案例分别运行"基础 Agent"与"加载本 Skill 的 Agent"，在相同论文、相同模板、相同运行条件下比较。本 Skill 通过"规则 + 确定性脚本 + 结构校验 + 版本管理"，在以下方面相对基础 Agent 有稳定增益（方法层面的预期改善，实际分数以平台评测为准，本文不预设成绩）：

- **页序与叙事角色**：`role` 受控词表 + 受众页序表，避免按段落顺序搬运，保证每页承担明确叙事角色。
- **图表正确性**：重绘/引用原图决策树 + `redraw_chart.py` 数据绑定，避免占位图与凭空曲线；图注逐字保留、编号用原文。
- **可核验性**：每页 `evidence` 可回溯 + 逐页 diff + 版本记录 + 源文件/渲染件，他人可复跑复核。
- **编辑可靠性**：`diff_slides.py` 确认局部编辑只改目标页；版本可回退，改坏有退路。
- **效率**：确定性脚本负责排版/渲染/重绘/diff，Agent 只产出结构化 outline，减少手工返工。

异常处理覆盖：论文缺图、位图无法取数、模板槽位不足、字体缺失、页数超限、导出失败等，均以 `status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。
