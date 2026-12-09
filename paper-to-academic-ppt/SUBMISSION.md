# 论文转学术 PPT · 提交说明

## 好任务

把一篇科研论文做成一次能上台讲的学术汇报，常见失败不是"生成不出幻灯片"，而是生成了一份"看起来像 PPT、却进不了真实科研流程"的产物：摘要和正文段落被按顺序贴进页面导致主线丢失；图表的编号与正文引用错位，讲到第三页引用的其实是不存在的图；示意图被当成实验数据，数值与单位在搬运中被改写；长句塞进窄文本框后溢出或被缩成看不清的字号；模板的标题、页脚、配色被覆盖；讲解备注要么缺失、要么把页面文字重复一遍；导出 PDF 或换机后字体被替换、版面崩坏。

这个问题的本质是：论文是连续叙述（一个问题、一套方法、若干组证据、一段讨论），PPT 是页级离散表达（一页一个主张，主张背后挂着论文里的某张图、某张表或某段结论）。两者之间的转换是一次结构重写，不是把段落切成行。现有通用 PPT 生成工具把"文本生成"做对了，却没有把"证据可追溯、版面可复核、成品可编辑"这三件事纳入流程。

本作品解决的核心问题：**让 Agent 把论文稳定地转成主线成立、证据可核验、可编辑、可放映的学术 PPT**，并让每页内容都能回溯到论文的具体图、表、公式或章节。

## 好作品

本作品是一个可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 结构模板），运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，在工作目录产出可编辑 PPTX、真实 PDF/PNG 渲染预览与 `result.json`。

关键流程（八步）：

1. **读约束**：从 `case.json` 取 `case_id`、论文路径、模板路径、听众/时长/页数约束与 `output_contract` 字段。
2. **解析论文**：`pdftotext -layout` 提取全文与页码，逐页渲染定位图表，建立"编号→逐字图注→页码→小节"的图表索引，并标记每张图表是实验数据/计算/示意/他人结果。
3. **提取主线**：产出"问题→缺口→方法→关键结果→结论→限制"的叙事骨架，区分主结论与支撑细节，而非按章节压缩。
4. **设计页结构**：一页一个主张；标题是主张句而非章节名；每页 ≤5 条要点、每条 ≤15 词；页数与时长匹配。
5. **建立证据映射**：每页填 `evidence`，含 `kind/ref/location/verbatim/unit/conditions/note`，编号用论文原文编号，保留单位与必要条件，防张冠李戴。
6. **写讲解备注**：每页四段 `transition/emphasis/supplement/risk`，与页面文字分离，不重复页面。
7. **生成可编辑 PPTX**：`scripts/build_pptx.py` 在模板母版/版式占位符上排版，不覆盖模板样式；备注写入 notes。
8. **渲染与质检 + 写 result.json**：`scripts/render_preview.py` 用 LibreOffice 转 PDF、`pdftoppm` 逐页出 PNG、`pdftotext` 回读核对缺字/空白/项目符号；`result.json` 回填 `output_contract` 全字段 + `case_id` + `status/sources/uncertainty/change_log`。

输入：论文 PDF、模板 PPTX（master/layout 式）、`case.json`（约束与 output_contract）。输出：可编辑 PPTX + PDF/PNG 渲染预览 + 证据映射 + 讲解备注 + `result.json`。

适用条件：科研论文/预印本/研究报告转学术汇报；需要证据可回溯、模板合规、可编辑可复核的场景。不负责：论文结论生成、科研绘图美化、学术写作润色。

目录结构：`SKILL.md`（主流程与规则）、`references/`（八份详细规则，含 result.json 输出契约与生成后交叉核验）、`scripts/`（三个可运行脚本）、`assets/`（outline/evidence/result 结构定义与示例）。

## 好效果

效果对比方式：平台用相同的 3 个固定案例分别运行"基础 Agent"与"加载本 Skill 的 Agent"，在相同论文、相同模板、相同软件版本与页数上限下比较。本 Skill 通过把流程固化为"规则 + 确定性脚本 + 结构校验"，在以下方面相对基础 Agent 的通用 PPT 生成有稳定增益（以下为方法层面的预期改善，实际分数以平台评测为准，本文不预设成绩）：

- **页级正确性**：证据映射强制每页回溯到论文编号，`validate_outline.py` 校验证据非空、编号形态，降低图表错位与张冠李戴。
- **主线清晰度**：叙事骨架模板区分主结论与支撑细节，标题用主张句，避免按段落顺序搬运。
- **版面合规**：`build_pptx.py` 在模板母版/版式上排版，不覆盖模板样式；渲染回读检查缺字/空白/项目符号。
- **可核验性**：每页证据含 `ref/location/verbatim/unit/conditions`，并交付源文件 + 渲染预览；`result.json` 按 `references/result-schema.md` 回填 output_contract 全字段 + `case_id` + `status/sources/uncertainty/change_log`；生成后按 `references/verification.md` 逐页回论文核对图表编号、图注、数值与单位，他人可复跑复核。
- **效率**：确定性脚本负责 PPTX 生成与渲染，Agent 只产出结构化 outline，减少反复手改版式。

异常处理覆盖：图表无法提取、公式为图片、PDF 加密、模板占位符不足、字体缺失、页数超限等，均在 `references/exception-handling.md` 给出处置，并以 `status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。
