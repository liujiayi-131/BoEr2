---
name: academic-ppt-template
description: 把论文内容套进指定学术 PPT 模板并做格式适配：识别模板母版/版式/占位符并写入正确版式、保留主题字体与主题色、按容器等比缩放或裁切图表并统一图号引用、对整册统一字号/页脚/页码/留白并批量校验与导出。当任务要求把论文+模板组合成可编辑且渲染一致的演示稿、处理占位符缺失/文本框溢出/字体缺失/图表变形、或校验整册版式一致性时使用。不负责论文精读、科研绘图素材生产或 PPT 软件开发。
---

# 学术 PPT 模板与格式适配

把源论文与图表**真实套进指定模板**：母版/版式/占位符继承关系可查、页内内容与源材料对得上、整册版式与导出结果可复跑核对。判断做没做对，看三件事——指定模板是否被真实套用、页内内容与源论文图表是否一致、整册版式与导出能否逐页复核。

## 职责边界

- 负责：模板套用 → 版式约束 → 字体颜色 → 图表适配 → 批量一致性 → 导出渲染 → 结果可复核。
- 不负责：论文精读、科研绘图素材生产、PPT 软件开发。

## 运行时输入输出（Harbor 契约，务必遵守）

- 输入：`/input/case.json`（`case_id`、论文/材料路径、模板路径、起始 deck、听众/时长/页数、`output_contract`）；`/input/task.md`。
- 材料：论文 PDF、模板 PPTX、可能的数据表/图片；预装工具见 `environment/resources.yaml`。**PDF 解析是真实 PDF，无预提取答案层**——读实际文件，不依据文件名/领域标签臆造。
- 工作目录 `/app/work`；结果写入 `/app/output`。
- 关键输出：`/app/output/result.json`（回填 `output_contract` 全字段 + `case_id` + `status/sources/uncertainty/change_log`，标准结构见 `references/result-schema.md`）+ 可编辑 PPTX + 真实 PDF/PNG 预览 + 模板/一致性校验记录。
- 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。尽早保存诚实部分交付。

## 总流程（八步）

0. 读约束 → 1. 读模板结构 → 2. 解析论文与图表 → 3. 内容→版式映射与页结构 → 4. 图表适配 → 5. 字体颜色与版式约束 → 6. 生成可编辑 PPTX → 7. 批量一致性与导出质检 → 8. result.json。

---

### 步骤 0：读约束

读 `/input/case.json` 与 `/input/task.md`：`case_id`、论文路径、模板路径、起始 deck、听众/时长/页数、`output_contract`。冲突时以 `task.md` 提交约定为准，再以 Harbor 契约为准。

### 步骤 1：读模板结构（重点方向一：模板套用）

`scripts/inspect_template.py --template T.pptx` 拿到：幻灯片尺寸、每个版式的占位符（idx/type/位置/尺寸）、主题字体（major/minor 的 Latin+East Asian）、主题色。规则见 `references/template-application.md`：内容写入正确版式的占位符，主题字体/色不覆盖；占位符缺失按"复用版式→新增同规格文本框→保留母版背景"顺序替代并记 `change_log`。

### 步骤 2：解析论文与图表

`pdftotext -layout` 提取全文；建图/表索引（编号/逐字图注/页码/小节）；判图性质与数据可得性（重绘/引用原图，见 `references/figure-adaptation.md`）。

### 步骤 3：内容→版式映射与页结构

按内容角色选版式（title/content/two_content/picture/table/section），匹配不到退回正文占位符最多的版式。每页一个主张 + 证据（`references/evidence-mapping.md`）+ 备注四段（`references/speaker-notes.md`）。页数 ≤ max_slides。

### 步骤 4：图表适配（重点方向二）

`scripts/fit_image.py` 等比缩放/裁切：数据图用 `contain`（不裁坐标轴图例），照片/示意可用 `cover`（中心裁切）；禁止拉伸变形；统一图号与正文引用；矢量图保矢量/高分辨率 PNG，位图引用原图。规则见 `references/figure-adaptation.md`。

### 步骤 5：字体颜色与版式约束

按 `references/font-color.md`：主题字体/色继承，中英搭配，字体缺失找替代并记录；强调色只用于关键点，对比度可读。按 `references/layout-constraints.md`：字号阶梯（标题≥20pt、正文12–16pt、图注9–11pt），溢出先删字再缩图再拆页，不把字压到不可读。

### 步骤 6：生成可编辑 PPTX（一次跑完整确定性链路）

首选 `scripts/run_pipeline.py --outline O.json --template T.pptx --outdir /app/output`，一次完成：inspect_template（模板报告）→ build_pptx（可编辑 PPTX + 版式映射/图表适配报告）→ check_consistency（全册一致性）→ render_preview（PDF/PNG + 渲染质检）→ 汇总 `pipeline_report.json`。

也可分步：`build_pptx.py --outline O.json --template T.pptx --out slides.pptx --report build_report.json`。build_pptx 现在**真实套用模板**：写入 title/body/picture 占位符继承主题字体色、按容器 contain/cover 等比缩放或裁切图表、图注紧跟图下方、输出每页 layout_map + 图表 fit 决策 + 主题字体色。规则见 `references/template-application.md`、`references/figure-adaptation.md`。

### 步骤 7：批量一致性与导出质检（重点方向三）

`run_pipeline.py` 已内置：`check_consistency.py` 校验标题位置/字号/页脚全册一致；`render_preview.py` 导出 PDF/PNG + 页数/空白页/缺字质检。偏离或异常逐条进 `pipeline_report.json`，并同步记 `change_log`/`uncertainty`。规则见 `references/batch-consistency.md` 与 `references/rendering-qa.md`。

### 步骤 8：result.json（完整、可复核）

用 `scripts/make_result.py --case /input/case.json --outline /app/work/outline.json --outdir /app/output --result /app/output/result.json` 自动从 `pipeline_report.json`/`build_report.json` 摘录并回填 `output_contract` 全字段 + `case_id` + 标准字段：presentation、narrative、page_evidence、`template_application`（layout_map/theme_fonts/placeholder_fallbacks）、`figure_adaptation`（每条 contain/cover/target_in）、`consistency_check`（title_position_mode/issues）、sources、uncertainty、change_log。写入前 `ls` 确认产物真实存在；`status` 与产物一致；三个方向的记录必须齐全，不得只给成品不给记录。

---

## 决策规则速查

| 情形 | 决策 |
|-|-|
| 版式缺失 | 退回正文占位符最多的版式，记 change_log |
| 占位符不足 | 复用版式 → 新增同规格文本框 → 保留母版背景 |
| 数据图 | contain 等比缩放，不裁坐标轴/图例 |
| 照片/示意 | 可用 cover 中心裁切 |
| 图片拉伸变形 | 只给宽或只给高，按比例算另一边 |
| 文字溢出 | 先删字、再缩图、再拆页，不压字号到 <12pt |
| 字体缺失 | font-discovery 找替代，记录替换，重渲染查缺字 |
| 主题字体/色 | 继承占位符，不逐页指定、不另造颜色 |

## 异常处理（详见 `references/exception-handling.md`）

模板缺版式、占位符缺失、文本框溢出、字体缺失、图表源文件失效、导出失败等，按 reference 处置，`status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。

## 脚本与资源

| 文件 | 用途 |
|-|-|
| `scripts/run_pipeline.py` | 一键：inspect→build→consistency→render→汇总 report |
| `scripts/inspect_template.py` | 读模板母版/版式/占位符/主题字体/主题色 |
| `scripts/fit_image.py` | 按容器等比缩放（contain）或裁切（cover），可独立预估/裁切 |
| `scripts/check_consistency.py` | 整册标题位置/字号/页脚一致性 + 图片拉伸变形检测 |
| `scripts/make_result.py` | 从 case+outline+pipeline 报告组装 result.json（回填 output_contract） |
| `scripts/build_pptx.py` | outline + 模板 → 可编辑 PPTX（真套占位符、图表等比、出 layout_map/fit 报告） |
| `scripts/render_preview.py` | PPTX → PDF/PNG + 页数/空白页/文本回读质检 |
| `scripts/validate_outline.py` | 校验页结构与证据映射完整性 |
| `assets/outline-schema.json` | 页级大纲与证据映射结构定义 |
| `assets/result-template.json` | result.json 标准结构 |
| `assets/example-outline.json` | 示例（示意，非正式案例答案） |
| `references/*.md` | 各步骤详细规则 |

依赖：Python 3 + `python-pptx` + `Pillow`；渲染用 LibreOffice + `pdftotext`/`pdftoppm`。缺失时报错退出非零，按说明 `pip install`。

## 最小调用示例（示意，非正式案例答案）

```bash
# 0) 读约束
cat /input/case.json     # case_id / 论文 / 模板 / 页数 / output_contract

# 1) 读模板结构
python3 scripts/inspect_template.py --template /input/template.pptx --json

# 2-5) 产出 outline（含 role/evidence/speaker_notes，图表带 fig.fit={mode,width_in,height_in}）

# 6-7) 一键完整链路：真套模板 + 图表等比 + 批量一致性 + 导出质检
python3 scripts/run_pipeline.py --outline /app/work/outline.json \
  --template /input/template.pptx --outdir /app/output

# 8) 组装 result.json（自动摘录 template_application/figure_adaptation/consistency_check，
#    回填 output_contract + case_id + status/sources/uncertainty/change_log）
python3 scripts/make_result.py --case /input/case.json --outline /app/work/outline.json \
  --outdir /app/output --result /app/output/result.json
```

示意输出（标注为示例）：`slides.pptx`（可编辑源）+ `slides.pdf` + 逐页 PNG + `pipeline_report.json` + `result.json`（含模板套用/图表适配/一致性校验记录）。

## 自查清单（提交前逐项过）

- [ ] 已跑 inspect_template，版式清单与主题字体/色已知；内容写入正确版式占位符。
- [ ] layout_map 逐页记录了所选版式名；占位符缺失的替代方案记入 placeholder_fallbacks。
- [ ] 主题字体/色被继承，未逐页指定或另造颜色；字体缺失有替代并记录。
- [ ] 图表 contain/cover 等比缩放未变形；数据图未裁坐标轴/图例；图号与正文引用一致；fit 决策已记录；check_consistency 图片拉伸变形检测无告警。
- [ ] 字号阶梯一致（标题/正文/图注）；无文字溢出、无字号压到不可读。
- [ ] 整册标题位置/页脚/页码一致；check_consistency 结果已入报告（偏离已记录修正）。
- [ ] pipeline_report.json 存在且含 template/figure/consistency/render 四段；PDF/PNG 真实存在、页数一致、无空白/缺字/丢图，与 pptx 逐页一致。
- [ ] 每页 evidence 有 ref+location，编号/单位/条件与原文一致。
- [ ] result.json 从 pipeline_report 摘录 template_application/figure_adaptation/consistency_check，回填 output_contract 全字段 + case_id + status/sources/uncertainty/change_log；产物真实存在；无凭证/Token。
