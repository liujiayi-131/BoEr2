---
name: academic-ppt-generation
description: 从论文正文、结果段落或提纲生成与编辑学术 PPT：完成内容取舍与页序规划、为每页标注叙事角色、从图表/数据表还原或引用图表、多轮修改保持版本可比对与可回退。当任务要求生成单页或整稿学术演示骨架、按指令压缩/扩写/换受众/换语言改内容、插入论文图表、或对演示稿做版本迭代时使用。不负责论文精读综述、科研绘图算法本身、学术写作润色或 PPT 软件开发。
---

# 学术 PPT 生成与编辑

把已有科研材料（论文、结果段落、提纲）做成可讲、可核验、可编辑的学术演示稿。核心是**取舍与重排**，不是复制段落：哪些结果单独占一页、方法压到几条、图 3 和图 4 谁先出现、一页放几个要点听众跟得上；图表要么从数据表还原、要么引用原图；多轮修改要能 diff、能回退。

## 职责边界

- 负责：页序规划与叙事角色 → 内容取舍 → 页面生成 → 图表插入（重绘/引用原图）→ 内容编辑 → 版本迭代与逐页 diff → 模板排版 → 导出渲染 → 结果可复核。
- 不负责：论文精读与综述、科研绘图的数据可视化算法本身、学术写作润色、PPT 软件本身开发。

## 运行时输入输出（Harbor 契约，务必遵守）

- 输入：`/input/case.json`（`case_id`、论文/材料路径、模板路径、起始 deck、听众/时长/页数约束、`output_contract` 字段定义）；`/input/task.md`（任务说明）。
- 材料：论文 PDF、模板、可能的数据表/图片；预装工具见 `environment/resources.yaml`。**PDF 解析拿到真实 PDF，无预提取答案层**——读实际文件，不得依据文件名/领域标签臆造。
- 工作目录 `/app/work`；最终结果写入 `/app/output`。
- 关键输出：`/app/output/result.json`（回填 `output_contract` 全部字段 + `case_id` + `status/sources/uncertainty/change_log`，标准结构见 `references/result-schema.md`）+ 可编辑 PPTX + 真实 PDF/PNG 预览 + 版本记录/diff。
- 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。尽早保存诚实部分交付，逐步改进。

## 总流程（八步）

0. 读约束 → 1. 解析论文与图表 → 2. 页序规划与叙事角色 → 3. 设计页结构与证据映射 → 4. 写讲解备注 → 5. 图表插入（重绘/引用原图）→ 6. 生成可编辑 PPTX → 7. 渲染质检与交叉核验 → 8. 版本记录与 result.json。

细节规则见 `references/` 对应文件；本文件给出每步硬规则。

---

### 步骤 0：读约束

读 `/input/case.json` 与 `/input/task.md`：记录 `case_id`、论文路径、模板路径与起始 deck、听众（audience）、时长（duration_min）、页数上限（max_slides）、`output_contract`。读 `environment/resources.yaml` 确认工具。冲突时以 `task.md` 提交约定为准，再以 Harbor 契约为准。

### 步骤 1：解析论文与图表

1. `pdftotext -layout` 提取全文（保留页码/分栏）；渲染工具逐页出图。
2. 建**图/表索引**：每个 Fig./Table/Eq. 的逐字图注、页码、小节。
3. 判**图性质**与**数据可得性**（决定重绘还是引用原图，见 `references/figure-insertion.md`）：有数据表/数值→可重绘；位图/照片/无数值→引用原图；示意图→仅作概念说明，不得当数据。

### 步骤 2：页序规划与叙事角色（重点方向一）

产出 `narrative` + `slides[]`，每页标注 `role`（title/motivation/gap/method/result/comparison/limitation/conclusion）。规则见 `references/page-planning.md`：
- 先列全量候选（每个结果/图/表一候选页）再按听众与页数砍，不从摘要顺序贴。
- 默认页序：title → motivation → gap → method → result(1..N) → comparison → limitation → conclusion；按听众调整。
- 一个结果一页；方法压到"核心做法+关键条件+对照"几条；主结论必须上页。
- 页数 ≤ `max_slides`；标题是主张句不是章节名。

### 步骤 3：设计页结构与证据映射

每页：`title`（主张句）、`claim`、`bullets`（≤5 条、每条 ≤15 词）、`evidence`（每条含 kind/ref/location/verbatim/unit/conditions/note）。规则见 `references/evidence-mapping.md`：
- 编号用论文原文编号；单位与必要条件保留；禁止示意图当数据、他人结果当本文结果、模型当实测。
- 每页至少一条可回溯证据；无证据的主张删除或标"作者推断"。
- 写完后跑 `scripts/validate_outline.py --outline /app/work/outline.json`：结构硬错必修；「主张数值不在证据里」「figure/table/data 证据缺 verbatim」等软告警逐条核对，确系编造/取整的改正。

### 步骤 4：写讲解备注

每页 `speaker_notes` 四段：`transition`/`emphasis`/`supplement`/`risk`（见 `references/speaker-notes.md`）。禁止把页面文字复制进备注。

### 步骤 5：图表插入（重点方向二）

按 `references/figure-insertion.md` 决策并执行：
- **可重绘**（有数据表/数值）：用 `scripts/redraw_chart.py` 从数据重绘，`change_log` 记"据 Table N/§x 数据重绘 Fig. N"。
- **引用原图**（位图/照片/无数值）：用 PDF 渲染页截图，配逐字图注；照片类不得重绘成示意图。
- 图注逐字保留、编号用原文、单位与坐标轴一致；绝不放占位图或凭空曲线。

### 步骤 6：生成可编辑 PPTX

`scripts/build_pptx.py`：outline JSON + 模板 → 可编辑 PPTX（含备注）。用模板母版/版式，不覆盖模板样式；保存为新文件。规则见 `references/template-layout.md`。

### 步骤 7：渲染质检与交叉核验

`scripts/render_preview.py`：LibreOffice 转 PDF + `pdftoppm` 逐页 PNG + 文本回读（页数/空白页/缺字/溢出）。然后按 `references/verification.md` 逐页回论文核对图表编号存在性、图注逐字一致、数值/单位未走样、六要素覆盖。

### 步骤 8：版本记录与 result.json（重点方向三）

按 `references/versioning.md`：
- 每次成稿保存带版本号 `_vN.pptx`，最新版用固定名 `<case_id>_slides.pptx`；`change_log` 每条记 version/what/why/pages/rolled_back_from。
- 多轮修改用 `scripts/diff_slides.py --old ... --new ... --out ... --expect-pages <页号>` 出逐页 diff 并**校验改动只落在预期页**（落在预期之外退出非零）；回退=恢复上一版并记录 `rolled_back_from`。
- 用 `scripts/make_result.py --case /input/case.json --outline /app/work/outline.json --outdir /app/output --result /app/output/result.json` 自动从 outline 派生 `presentation/narrative/page_evidence/speaker_notes_summary/version` 并回填 `output_contract` 全字段 + `case_id` + `status/sources/uncertainty/change_log`；再人工补齐脚本未覆盖的语义字段（如 change_log 的 what/why/pages、narrative 精修）。写入前 `ls` 确认产物真实存在；`status` 与产物一致。

---

## 决策规则速查

| 情形 | 决策 |
|-|-|
| 图有数据表/数值 | 重绘（redraw_chart.py），标注数据来源 |
| 图是位图/照片/无数值 | 引用原图 + 逐字图注，不得重绘成示意图 |
| 图是示意图/流程图 | 仅作概念说明，不得当数据 |
| 主张无证据 | 删除或标"作者推断" |
| 页数超限 | 砍 motivation/comparison 细节页，保留 result/conclusion |
| 修改某页 | 只改目标页，改完 diff_slides 确认范围 |
| 改坏要回退 | 恢复上一版 + change_log 记 rolled_back_from |
| 术语/符号/数值 | 与论文一致；换语言不译错符号单位 |

## 异常处理（详见 `references/exception-handling.md`）

论文缺图、图片为位图无法取数、模板槽位不足、字体缺失、页数超限、导出失败、渲染工具缺失等，均按 reference 处置，`status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。

## 脚本与资源

| 文件 | 用途 |
|-|-|
| `scripts/build_pptx.py` | outline + 模板 → 可编辑 PPTX（含备注，支持多版式/副标题/双栏/溢出告警） |
| `scripts/render_preview.py` | PPTX → PDF/PNG + 页数/空白页/文本回读质检 |
| `scripts/redraw_chart.py` | 从数据表/数值重绘图表（matplotlib → PNG） |
| `scripts/diff_slides.py` | 两版 PPTX 逐页文本 diff |
| `scripts/validate_outline.py` | 校验 outline/role/evidence 完整性 |
| `scripts/make_result.py` | 从 case+outline+产物派生 result.json（回填 output_contract） |
| `assets/outline-schema.json` | 页级大纲（含 role）与证据映射结构定义 |
| `assets/result-template.json` | result.json 标准结构（含 version） |
| `assets/example-outline.json` | 示例（示意，非正式案例答案） |
| `references/*.md` | 各步骤详细规则 |

依赖：Python 3 + `python-pptx` + `matplotlib`；渲染用 LibreOffice（soffice）+ `pdftotext`/`pdftoppm`。缺失时报错退出非零，按说明 `pip install`。

## 最小调用示例（示意，非正式案例答案）

```bash
# 0) 读约束
cat /input/case.json          # case_id / 论文 / 模板 / max_slides / output_contract

# 1) 解析
pdftotext -layout /input/paper.pdf /app/work/paper.txt

# 2-4) 产出 outline（含 role / evidence / speaker_notes，见 assets/example-outline.json）

# 5) 图表：可重绘的图从数据表出图
python3 scripts/redraw_chart.py --spec /app/work/fig3.json --out /app/output/chart-fig3.png

# 6) 生成可编辑 PPTX（v1）
python3 scripts/build_pptx.py --outline /app/work/outline.json \
  --template /input/template.pptx --out /app/output/slides_v1.pptx

# 7) 渲染质检
python3 scripts/render_preview.py --pptx /app/output/slides_v1.pptx --outdir /app/output/preview_v1

# 8) 迭代：改内容后生成 v2，逐页 diff
python3 scripts/build_pptx.py --outline /app/work/outline_v2.json \
  --template /input/template.pptx --out /app/output/slides_v2.pptx
python3 scripts/diff_slides.py --old /app/output/slides_v1.pptx \
  --new /app/output/slides_v2.pptx --out /app/output/diff/v2-vs-v1.md

# 8) 组装 result.json（自动派生 presentation/narrative/page_evidence/version + 回填 output_contract）
python3 scripts/make_result.py --case /input/case.json --outline /app/work/outline.json \
  --outdir /app/output --result /app/output/result.json
```

示意输出（标注为示例）：`slides.pptx`（最新可编辑源）+ `slides.pdf` + 逐页 PNG + `diff/` + `versions.json` + `result.json`。

## 自查清单（提交前逐项过）

- [ ] 每页有 `role` 且与内容匹配；页序可讲、页数 ≤ 上限。
- [ ] 标题是主张句；每页 ≤5 要点；主结论页齐全。
- [ ] 每页 evidence 有 ref+location+verbatim，编号/单位/条件与原文一致；主张里的数值都能在证据里溯源，无张冠李戴/按印象取整。
- [ ] 图表：可重绘的来自数据表并标注来源；不可重绘的引用原图+逐字图注；无占位图/凭空曲线/示意图当数据。
- [ ] 备注四段齐全且不重复页面文字。
- [ ] PPTX 用模板母版/版式，源文件可逐页编辑。
- [ ] PDF/PNG 真实存在，页数一致、无空白页、无缺字、无溢出。
- [ ] 版本：change_log 逐条记录 what/why/pages；diff 已出且改动只落在预期页（`--expect-pages`）；可回退。
- [ ] result.json 回填 output_contract 全字段 + case_id + status/sources/uncertainty/change_log/version；产物均真实存在；无凭证/Token。
