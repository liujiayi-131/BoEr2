---
name: paper-to-academic-ppt
description: 把科研论文（PDF/预印本/研究报告）组织成结构清楚、证据可追溯、可编辑的学术汇报 PPT。当任务要求把论文转成幻灯片、逐页主张回溯到论文的图/表/公式/数据、按给定模板排版、生成讲解备注并导出 PDF/PNG 渲染预览时使用。不负责生成论文结论、科研绘图美化或学术写作润色。
---

# 论文转学术 PPT

把一篇论文改写成「主线成立、页序可讲、证据可核验、可编辑可放映」的学术汇报。论文是连续叙述，PPT 是页级离散表达；两者之间不是"把段落切成行"，而是一次结构重写：**一页一个主张，主张背后挂住论文里的某张图、某张表、某个公式或某段结论**。

## 职责边界

- 负责：论文主线提取 → 页级主张设计 → 图表/证据定位与保留 → 讲解备注 → 按模板排版 → 可编辑源文件 + 真实渲染预览 + 结果可复核。
- 不负责：论文精读结论的生成、科研绘图本身的设计与美化、学术写作润色。相邻环节的产出可作输入，但本 Skill 只对"论文内容如何变成可讲、可核验、可编辑的 PPT"负责。

## 运行时输入输出（Harbor 契约，务必遵守）

- 输入：`/input/case.json`（案例元数据：`case_id`、论文/材料路径、模板路径、听众/时长/页数约束、`output_contract` 字段定义等）；`/input/task.md`（任务说明）。
- 材料：论文 PDF 与模板、预装工具见 `environment/resources.yaml`。**PDF 解析拿到的是真实 PDF，没有预提取答案层**——必须读实际文件，不得依据文件名/领域标签臆造内容。
- 工作目录：`/app/work`。最终结果与可编辑产物写入 `/app/output`。
- 关键输出：`/app/output/result.json`，必须包含 **`case.json` 里 `output_contract` 声明的全部字段** 与 `case_id`，并额外包含 `status`、`sources`、`uncertainty`、`change_log`（诚实填写，不得编造）。标准结构与合并规则见 `references/result-schema.md`。
- 可编辑 Office/幻灯片/示意图产出，必须同时产出**真实的 PDF/PNG 渲染预览**供检查。
- 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。**尽早保存诚实的部分交付物，逐步改进**；部分结果必须写明局限。

## 总流程（八步）

0. 读约束 → 1. 解析论文 → 2. 提取主线 → 3. 设计页结构 → 4. 建立证据映射 → 5. 写讲解备注 → 6. 生成可编辑 PPTX → 7. 渲染质检与交叉核验 → 8. 写 result.json。

下面每步给出必须遵守的规则；细节规则见 `references/` 对应文件。

---

### 步骤 0：读约束（必须先做，不能跳过）

1. 读 `/input/case.json` 和 `/input/task.md`。记录：`case_id`；论文路径；模板 PPTX 路径（master/layout 式可编辑模板）与可选起始 deck；听众（audience）、时长（duration_min）、页数上限（max_slides）；`output_contract`（result.json 必须回填的字段清单及其类型）。
2. 读 `environment/resources.yaml`，确认可用工具与路径；不在清单里的工具不要假设可用。
3. 若 `case.json` 与 `task.md` 冲突，以 `task.md` 的提交约定为准；两者与官方 Harbor 契约冲突时以 Harbor 契约为准。

### 步骤 1：解析论文

1. 用 PDF 文本工具（`pdftotext -layout` 优先，保留排版以定位页码/分栏）提取全文；同时用渲染工具逐页出图，供定位图/表与公式图片。
2. 建立**图/表索引**：遍历全文，提取每个 "Fig./Figure N"、"Table N"、"Eq./Equation (N)" 的**逐字图注/表注**、所在页码、所在小节。图注必须原文照抄，不得改写。
3. 标记每张图/表的**性质**：实验数据（experimental data）、示意/图解（schematic/illustration）、模型预测（model/calculation）、他人结果（from ref. X）。这一步决定它能否当证据用（见步骤 4）。
4. 公式若为矢量文本：记下编号与含义；公式为图片：**不要 OCR 数学**，只引用其在正文的编号与文字说明，并在 `uncertainty` 里注明"公式为图片，未 OCR"。

### 步骤 2：提取主线（叙事骨架，非目录骨架）

产出 `narrative` 结构：研究问题 → 缺口/动机 → 方法核心 → 关键结果（按证据强弱排序）→ 结论 → 限制。

规则（详见 `references/narrative-extraction.md`）：
- 主线必须与**论文自己的贡献**一致，不是按摘要-引言-方法-结果-讨论的顺序压缩。
- 区分**主结论**（必须上页）与**支撑性细节**（空间不够就裁掉或并入备注）。
- 方法与结果要一一对应：每个关键结果页必须能回答"用什么方法、什么条件、得到什么数"。
- 数字、单位、方法名、结论表述与原文**完全一致**；搬运时不得改写、四舍五入或省略单位。

### 步骤 3：设计页结构（一页一个主张）

产出 `slides` 数组，每页含 `title`（主张句）、`claim`（一句可讲结论）、`bullets`、`layout`。规则（详见 `references/narrative-extraction.md` 与 `assets/outline-schema.json`）：
- **标题是主张，不是章节名**。用"X 方法在 Y 条件下使 Z 提升 N%"这样的断言，不要用"实验结果""讨论"这种空标题。
- 每页 ≤5 条要点，每条 ≤15 词（中文 ≤20 字），单层层级为主；长句拆成短语，禁止把正文段落整段贴进文本框。
- 页数 ≤ `max_slides`；时长按 `duration_min` 分配（约 1 页/分钟，标题页/结论页可各减半）。
- 页面顺序可讲：问题→缺口→方法→结果（由弱到强/由总体到细节）→限制与意义。过渡要连续，不允许前后页跳线。

### 步骤 4：建立证据映射（防张冠李戴，核心）

为**每一页**填写 `evidence` 数组（结构见 `assets/outline-schema.json`）。规则（详见 `references/evidence-mapping.md`）：
- 每条证据必须含：`kind`（figure/table/equation/section/data/quote）、`ref`（论文里的编号，如 `Fig. 3`）、`location`（小节/页码）、`verbatim`（可选的原文短引）、`unit`、`conditions`（必要条件说明，如温度/压力/样本量/对照组）、`note`（这条证据为何支持本页主张）。
- **编号用论文原文编号**，不得重新编号、不得错位；正文里引用"Fig. 3"时，页面图片与图注必须是论文里的 Fig. 3。
- 保留单位与必要条件：数值搬到页面时带原单位；有适用条件（温压、剂量、n、置信区间）的结论必须在页面或备注写明条件。
- **禁止张冠李戴**：示意图/图解不得当实验数据展示；他人结果（from ref.）不得当本文结果；模型预测不得当实测。
- 每页至少一条可回溯证据；无证据的主张要么删除、要么在 `uncertainty` 明确标为"作者推断"。

### 步骤 5：写讲解备注（与页面文字分离）

每页写 `speaker_notes`，含四段（详见 `references/speaker-notes.md`）：
- `transition`：本页为什么接在上一页之后（一句过渡）。
- `emphasis`：讲到这里要强调什么（不是复读页面文字）。
- `supplement`：被问到时的补充证据/数据/前提（页面放不下的细节放这里）。
- `risk`：这一页最可能被质疑的点与应答口径。
**禁止**把页面文字复制进备注；备注是"怎么讲"，页面是"讲什么"。

### 步骤 6：生成可编辑 PPTX（用脚本，不要手写 OOXML）

调用 `scripts/build_pptx.py`：输入 = 步骤 3-5 产出的 outline JSON + 模板 PPTX；输出 = `/app/output/<case_id>_slides.pptx`。规则（详见 `references/template-layout.md`）：
- 使用模板的**母版/版式（master/layout）占位符**，不得整页覆盖模板的标题、页脚、配色。
- 每个版式的占位符映射见脚本；占位符不足时复用同一母版的版式新增页面，或把内容降级为文本框但保留母版背景与页脚。
- 图片/表格过大时缩放或拆分，长标题自动换行，禁止溢出页面。
- 保存为**新文件**，不覆盖模板原文。

### 步骤 7：渲染质检与交叉核验（换机不崩坏 + 防张冠李戴）

调用 `scripts/render_preview.py`：用 LibreOffice headless 把 PPTX 转 PDF，再 `pdftoppm` 逐页转 PNG；同时跑文本回读检查。规则（详见 `references/rendering-qa.md`）：
- 校验：PDF 页数 = PPTX 页数；每页文本可回读（无整页空白）；字体未缺字（中文/公式/特殊符号不缺字形）；图形未溢出、项目符号未丢失。
- 字体：优先用模板声明的字体；缺失时用 `font-discovery` 找替代并记录替换关系；避免使用无可用字形的字体。
- 产出 `/app/output/<case_id>_slides.pdf` 与逐页 PNG 预览，供评审直接查看。
- 渲染失败≠任务失败：保存源 PPTX 与错误信息，在 result.json 里如实说明。

渲染通过后，**必须**做一轮交叉核验（详见 `references/verification.md`）：逐页回论文核对图表编号是否存在、图注是否逐字一致、数值/单位是否走样、示意图是否被当数据、六类要素是否全覆盖、result.json 引用的产物是否真实存在。核验不过的硬错误必须改，不带病交付。

### 步骤 8：写 result.json（遵守 `references/result-schema.md`）

- 读回 `/input/case.json` 的 `output_contract`，**逐字段回填**，字段名/类型与契约一致；再加 `case_id`。
- 除契约字段外，**始终**带上标准字段：`status`（success/partial/failed，附 `status_note`）、`presentation`（editable_file / rendered_pdf / rendered_previews / slide_count / template_used）、`narrative`、`page_evidence`（每页证据）、`sources`、`uncertainty`、`change_log`。契约字段与本文件标准字段同名时以契约为准；契约未声明时用标准字段兜底。
- 引用产物用相对 `/app/output` 的路径；**写入前用 `ls` 确认每个产物真实存在**。
- `status` 必须与产物实际情况一致：说 success 却缺 PDF/PNG 属于虚构状态。
- 部分结果必须写明局限；材料缺失、无法判断、运行失败分别说明。**绝不编造软件状态或科学数据**。

---

## 决策规则速查

| 情形 | 决策 |
|-|-|
| 主张找不到论文证据 | 删除该页，或降为备注里的"作者推断"并标注 |
| 图是示意图/图解 | 只能作为方法/概念说明，不得作为数据结论的证据 |
| 数值/单位原文不一致 | 以原文为准；无法确定时在 `uncertainty` 记录，不猜 |
| 页数超过 `max_slides` | 合并支撑细节、删次要页，保留主结论页 |
| 模板占位符不足 | 复用同母版版式新增页，或降级为文本框但保留母版背景 |
| 字体缺失 | `font-discovery` 找替代并记录替换；避免整页乱码 |
| 公式为图片 | 引用编号与文字说明，不 OCR 数学 |
| 图表无法提取 | 用渲染页截图 + 原文图注，标记提取方式 |

## 异常处理（详见 `references/exception-handling.md`）

- PDF 加密/损坏：报告并改用可获取的材料；能提取多少用多少，`status=partial`。
- 模板不是 pptx 或打不开：报告实际格式；若为可编辑源格式则记录，否则 `status=failed` 并写明。
- 渲染工具缺失：跳过渲染但保留源文件，`uncertainty` 注明"未渲染预览"。
- 任何一步失败：**保存已完成的产物与中间 JSON**，写清失败点，绝不返回空 result.json。

## 脚本与资源

| 文件 | 用途 |
|-|-|
| `scripts/build_pptx.py` | outline JSON + 模板 → 可编辑 PPTX（含备注，支持多种版式） |
| `scripts/render_preview.py` | PPTX → PDF/PNG + 文本回读/空白页/页数质检 |
| `scripts/validate_outline.py` | 校验 outline/evidence 完整性、单位与编号规则 |
| `assets/outline-schema.json` | 页级大纲与证据映射的 JSON 结构定义 |
| `assets/result-template.json` | result.json 标准结构模板 |
| `assets/example-outline.json` | 示例（示意，非正式案例答案） |
| `references/result-schema.md` | result.json 输出契约与合并规则 |
| `references/verification.md` | 生成后交叉核验清单 |
| `references/*.md` | 各步骤的详细规则 |

脚本依赖：Python 3 + `python-pptx`（若缺失，`build_pptx.py` 会报出缺失依赖并退出非零）；渲染依赖 `libreoffice`（soffice）与 `pdftotext`/`pdftoppm`。运行前 `pip install python-pptx` 或确认运行环境已装（`environment/resources.yaml` 的 scientific-python / office-renderer）。

## 最小调用示例（示意，非正式案例答案）

```bash
# 1) 读约束
cat /input/case.json   # 取 case_id、论文路径、模板路径、max_slides、output_contract

# 2) 解析论文
pdftotext -layout /input/paper.pdf /app/work/paper.txt

# 3-5) 按本 Skill 规则产出 outline（详见 assets/example-outline.json）
#   outline.json 含 narrative / slides[].title,claim,bullets,evidence,speaker_notes

# 6) 生成可编辑 PPTX
python3 scripts/build_pptx.py --outline /app/work/outline.json \
  --template /input/template.pptx --out /app/output/demo_slides.pptx

# 7) 渲染质检
python3 scripts/render_preview.py --pptx /app/output/demo_slides.pptx \
  --outdir /app/output/preview

# 8) 校验并写 result.json（回填 output_contract 全部字段 + case_id）
python3 scripts/validate_outline.py --outline /app/work/outline.json
```

示意输出（标注为示例）：`/app/output/demo_slides.pptx`（可编辑源）+ `/app/output/demo_slides.pdf`（渲染）+ `/app/output/preview/slide-01.png …`（逐页预览）+ `/app/output/result.json`。

## 自查清单（提交前逐项过）

- [ ] 主线是论文贡献的重写，不是章节顺序压缩；主结论页齐全，页序可讲。
- [ ] 每页标题是主张句；每页 ≤5 要点；页数 ≤ 上限。
- [ ] 每页 evidence 有 `ref`+`location`，编号/单位/条件与原文一致，无张冠李戴。
- [ ] 已逐页回论文核对：图表编号存在、图注逐字一致、数值/单位未走样。
- [ ] 示意图未当数据；他人结果未当本文结果；模型未当实测。
- [ ] 备注含 transition/emphasis/supplement/risk，且不重复页面文字。
- [ ] PPTX 用模板母版/版式，未覆盖模板样式；源文件可逐页编辑。
- [ ] PDF/PNG 预览真实存在，页数一致、无整页空白、无缺字。
- [ ] result.json 回填 output_contract 全字段 + case_id + status/sources/uncertainty/change_log；引用的产物均真实存在；无凭证/Token。
- [ ] 六类要素（主线/页结构/图表引用/讲解逻辑/模板约束/导出渲染）全部覆盖，缺失的已在 uncertainty 说明。
