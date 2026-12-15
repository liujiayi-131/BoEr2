---
name: academic-presentation-organization
description: 按报告目标、听众与时长组织学术汇报：把"这次汇报要达成什么"转成可检查目标并确定页数/时长/结论强度，在问题—方法—结果—结论主骨架上安排取舍铺垫形成讲述路径，为每页确定唯一主张、支撑证据与证据强度标注，并准备问答预案。当任务要求从论文/材料规划汇报结构、适配不同听众、压缩段落为一句可讲结论、标注结论强度或准备追问应对时使用。不负责论文精读、学术写作成稿或科研绘图素材生产。
---

# 学术汇报内容组织

把已有科研材料按**报告目标、听众、时长**组织成可讲的页面序列，并保留主张到来源的证据映射。学术汇报不是把论文压缩一遍：同一份研究，组会讲方法与进度、答辩讲创新与边界、评审讲结论与证据强度。判断做没做对，看三件事——**页面上每个论断能否在源材料找到对应位置、叙事顺序是否服务于指定听众与时长、取舍过程能否被他人复核**。

## 职责边界

- 负责：报告目标 → 听众定位 → 叙事顺序 → 逐页重点信息与证据强度 → 问答准备 → 模板排版 → 导出渲染 → 结果可复核。
- 不负责：论文精读、学术写作成稿、科研绘图素材生产（相邻课题承担）。

## 运行时输入输出（Harbor 契约，务必遵守）

- 输入：`/input/case.json`（`case_id`、论文/材料路径、模板路径、听众/时长/页数、`output_contract`）；`/input/task.md`。
- 材料：论文 PDF、模板等；预装工具见 `environment/resources.yaml`。**PDF 解析是真实 PDF，无预提取答案层**——读实际文件，不依据文件名/领域标签臆造。
- 工作目录 `/app/work`；结果写入 `/app/output`。
- 关键输出：`/app/output/result.json`（回填 `output_contract` 全字段 + `case_id` + `status/sources/uncertainty/change_log`，标准结构见 `references/result-schema.md`）+ 可编辑 PPTX + 真实 PDF/PNG 预览。
- 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。尽早保存诚实部分交付。

## 总流程（八步）

0. 读约束 → 1. 定报告目标 → 2. 定位听众 → 3. 解析论文与证据 → 4. 规划叙事顺序与页结构 → 5. 写重点信息与讲解备注 → 6. 生成可编辑 PPTX → 7. 渲染质检与交叉核验 → 8. 问答预案与 result.json。

---

### 步骤 0：读约束

读 `/input/case.json` 与 `/input/task.md`：记录 `case_id`、论文路径、模板路径、听众、时长（duration_min）、页数上限（max_slides）、`output_contract`。冲突时以 `task.md` 提交约定为准，再以 Harbor 契约为准。

### 步骤 1：定报告目标（重点方向一）

把"这次汇报要达成什么"转成**可检查目标**（`references/report-goal.md`）：
- 目标类型 `goal.type`：novelty/correctness/progress-risk/funding/teaching。
- 可检查句 `goal.objective`：写成"听众听完后能认可/理解/决定什么"。
- 由目标导出 `target_slides`（≈时长×1页/分钟，受 max_slides 约束）、`conclusion_strength`（strong/moderate/hedged）。
- 结论强度**不得超过证据强度**（见步骤 5）。

### 步骤 2：定位听众（重点方向二）

按 `references/audience-model.md` 定 `audience.type`（advisor/reviewer/peer/funder/collaborator/manager）、先验知识、关注点与可能质疑，导出背景铺垫比例、术语解释范围、证据展示深度。听众与目标共同决定页序与详略。

### 步骤 3：解析论文与证据

`pdftotext -layout` 提取全文；建图/表索引（编号/逐字图注/页码/小节）；判图性质（实验数据/计算/示意/他人结果）与数据可得性（决定重绘还是引用原图，见 `references/figure-insertion.md`）。

### 步骤 4：规划叙事顺序与页结构（重点方向三）

在"问题—方法—结果—结论"主骨架上安排取舍与铺垫（`references/narrative-order.md`）：
- 起（问题/动机）→ 承（缺口+方法）→ 转（结果+对比，转折点单独立页）→ 合（结论+限制）。
- 不按论文目录搬运；铺垫服务于转折；主线只放支撑结论的最小证据，细节进备注或备用页。
- 每页标 `role`；页数 ≤ max_slides；用 `scripts/plan_skeleton.py` 生成默认页序骨架再细化。

### 步骤 5：写重点信息与讲解备注（重点方向四）

每页唯一主张 + 证据强度（`references/key-info.md`）：
- `title`（主张句）、`claim`（一句可讲结论）、`evidence_strength`（strong/moderate/weak/speculative）、`bullets`（≤5 条）、`evidence[]`（ref/location/verbatim/unit/conditions）。
- 一段文字压成一句结论：保留"什么条件、什么方法、什么数/结论"，删背景/过程/修饰。
- 结论表述强度 ≤ 证据强度：`weak` 不写"证明"，`speculative` 不写"表明"。
- 备注四段 `transition/emphasis/supplement/risk`（`references/speaker-notes.md`），不重复页面文字。
- 写完后跑 `scripts/validate_outline.py --outline /app/work/outline.json`：结构硬错必修；「结论措辞超证据强度」「主张数值不在证据里」等软告警逐条核对改正。

### 步骤 6：生成可编辑 PPTX

`scripts/build_pptx.py`：outline + 模板 → 可编辑 PPTX（含备注），用模板母版/版式，不覆盖模板样式。

若 `case.json` 提供**起始 deck**（已有若干页、需在其上增删改而非从零建）：
```
python3 scripts/build_pptx.py --outline /app/work/outline.json --deck /input/starting.pptx [--drop-from N] --out /app/output/slides.pptx
```
`--deck` 打开既有 deck 并**保留其母版/版式与第 N 页之前的内容**，`--drop-from N`（0-based）先删掉第 N 页起的内容，再把 outline 的页追加到末尾——覆盖「补全缺页 / 替换后半段」两类编辑场景。没有起始 deck 时用 `--template` 从零建。

### 步骤 7：渲染质检与交叉核验

`scripts/render_preview.py` 渲染 PDF/PNG + 文本回读质检；再按 `references/verification.md` 逐页回论文核对编号/图注/数值/单位、结论强度与证据强度匹配、六要素覆盖。

### 步骤 8：问答预案与 result.json（重点方向五）

按 `references/qa-prep.md` 预判机制/数据/对照/局限四类追问，每条写 `question/ref_slide/backup_slide/answer_line`，口径与页面结论、证据强度一致（`validate_outline` 会检查四类是否都覆盖）。再用 `scripts/make_result.py --case /input/case.json --outline /app/work/outline.json --outdir /app/output --result /app/output/result.json` 自动派生 goal/audience/qa/narrative/page_evidence/version 并回填 `output_contract` 全字段 + `case_id` + status/sources/uncertainty/change_log；人工补齐脚本未覆盖的语义字段。写入前 `ls` 确认产物真实存在。

---

## 决策规则速查

| 情形 | 决策 |
|-|-|
| 目标=认可新颖性 | 创新/对比页前置，背景压缩，边界页与强结论并置 |
| 目标=进度与风险 | 结果按时间序，风险/未知与结论并置，结论用中强度 |
| 听众=评审 | 背景从简，完整证据+边界，保留关键术语定义 |
| 听众=管理者 | 背景加页，结论为主，通俗化术语 |
| 段落太长 | 压成"条件+方法+数/结论"一句，删背景过程 |
| 结论超过证据 | 降强度写法（"证明"→"提示/显示"） |
| 页数超限 | 砍 motivation/comparison 细节，保留 result/conclusion |
| 主张无证据 | 删除或标"作者推断"，不得上页 |

## 异常处理（详见 `references/exception-handling.md`）

论文缺图、图表分辨率不足、公式/符号丢失、模板与内容冲突、字体缺失、导出失败、超时等，按 reference 处置，`status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。

## 脚本与资源

| 文件 | 用途 |
|-|-|
| `scripts/plan_skeleton.py` | 由 goal+audience+页数预算生成默认页序骨架 |
| `scripts/build_pptx.py` | outline + 模板/起始 deck → 可编辑 PPTX（含备注；`--deck`+`--drop-from` 支持既有 deck 增删改） |
| `scripts/render_preview.py` | PPTX → PDF/PNG + 页数/空白页/文本回读质检 |
| `scripts/validate_outline.py` | 校验 goal/audience/role/evidence_strength/qa + 结论强度措辞/数值溯源 |
| `scripts/make_result.py` | 从 case+outline+产物派生 result.json（回填 output_contract） |
| `assets/outline-schema.json` | 页级大纲结构（含 goal/audience/evidence_strength/qa） |
| `assets/result-template.json` | result.json 标准结构（含 goal/audience/qa） |
| `assets/example-outline.json` | 示例（示意，非正式案例答案） |
| `references/*.md` | 各步骤详细规则 |

依赖：Python 3 + `python-pptx`；渲染用 LibreOffice + `pdftotext`/`pdftoppm`。缺失时报错退出非零，按说明 `pip install`。

## 最小调用示例（示意，非正式案例答案）

```bash
# 0) 读约束
cat /input/case.json     # case_id / 论文 / 模板 / 听众 / 时长 / max_slides / output_contract

# 1-2) 定目标与听众（写入 outline.goal / outline.audience）

# 4) 生成页序骨架（goal+audience+页数 → 默认页序）
python3 scripts/plan_skeleton.py --goal novelty --audience reviewer --max-slides 8 --duration 12

# 5) 产出 outline（含 role / evidence_strength / evidence / speaker_notes / qa，见 example-outline.json）

# 6) 生成可编辑 PPTX（无起始 deck 用 --template；有起始 deck 用 --deck + 可选 --drop-from）
python3 scripts/build_pptx.py --outline /app/work/outline.json \
  --template /input/template.pptx --out /app/output/slides.pptx
# python3 scripts/build_pptx.py --outline /app/work/outline.json --deck /input/starting.pptx --drop-from 3 --out /app/output/slides.pptx

# 7) 渲染质检
python3 scripts/render_preview.py --pptx /app/output/slides.pptx --outdir /app/output/preview

# 8) 校验 + 组装 result.json（自动派生 goal/audience/qa/page_evidence/version + 回填 output_contract）
python3 scripts/validate_outline.py --outline /app/work/outline.json
python3 scripts/make_result.py --case /input/case.json --outline /app/work/outline.json \
  --outdir /app/output --result /app/output/result.json
```

示意输出（标注为示例）：`slides.pptx`（可编辑源）+ `slides.pdf` + 逐页 PNG + `result.json`（含 goal/audience/qa/page_evidence）。

## 自查清单（提交前逐项过）

- [ ] goal 是可检查目标句，页数/时长/结论强度由目标导出且相互一致。
- [ ] audience 有 type/先验知识/关注点，背景比例与证据深度与听众匹配。
- [ ] 叙事顺序有起承转合，转折点单独立页，不按论文目录搬运。
- [ ] 每页唯一主张；结论强度标注（strong/moderate/weak/speculative）且表述不超强度。
- [ ] 每页 evidence 有 ref+location+verbatim，编号/单位/条件与原文一致；主张里的数值都能在证据里溯源，无张冠李戴/按印象取整。
- [ ] 备注四段齐全且不重复页面文字。
- [ ] 问答预案覆盖机制/数据/对照/局限，口径与结论、证据强度一致。
- [ ] PPTX 用模板母版/版式，源文件可逐页编辑；PDF/PNG 真实存在、页数一致、无空白/缺字。
- [ ] result.json 回填 output_contract 全字段 + case_id + goal/audience/qa + status/sources/uncertainty/change_log；产物真实存在；无凭证/Token。
