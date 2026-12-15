---
name: scientific-chart
description: 从表格、统计结果或实验记录生成与编辑科研数据图表：按图型要求生成柱状图、折线图、散点图、箱线图、热图或多面板组合图，保证数据到图元的映射可解释；建立图元与源数据字段、行号的对应关系支持双向回溯；输出可编辑矢量文件并控制分辨率、色彩空间、字体嵌入与透明背景等导出参数。当任务要求把数据表/实验记录画成可追溯、可投稿的数据图并交付可编辑源文件与合规导出件时使用。不负责统计方法本身的选择与显著性计算是否成立。
---

# 科研数据图表生成与编辑

把源数据画成一张能进论文、报告或汇报材料的数据图，并保留图与源数据的对应关系以及可继续编辑的来源。判断做没做对，不看图好不好看，而看三件事——**图上的每个图元能否回到源数据字段、标注与图例是否与数据一致、交付物是否可编辑、可复核、可直接投稿**。

## 职责边界

- 负责：数据图表生成 → 样式调整 → 标注校验 → 源数据关联 → 可编辑源文件 → 导出适配 → 结果可复核。
- 不负责：统计方法本身的选择与显著性计算是否成立、实验方案与路线设计。

## 运行时输入输出（Harbor 契约，务必遵守）

- 输入：`/input/case.json`（`case_id`、数据表/实验记录路径、目标图型/画布/期刊参数、`output_contract`）；`/input/task.md`。
- 材料：数据表、实验记录、论文 PDF；预装工具见 `environment/resources.yaml`。**读实际文件，不依据文件名/领域标签臆造**。
- 工作目录 `/app/work`；结果写入 `/app/output`。
- 关键输出：`/app/output/result.json`（回填 `output_contract` 全字段 + `case_id` + `status/sources/uncertainty/change_log`）+ 可编辑 SVG + PNG/PDF/TIFF/EPS + 源数据映射 + 校验/导出报告。
- 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。尽早保存诚实部分交付。

## 总流程（七步）

0. 读约束 → 1. 解析源数据与图型 → 2. 建图表规格与源数据关联 → 3. 校验 → 4. 生成可编辑 SVG/PNG → 5. 导出与期刊检查 → 6. 数值交叉核验 + 复核与 result.json。

---

### 步骤 0：读约束

读 `/input/case.json` 与 `/input/task.md`：`case_id`、数据表/记录路径、图型（bar/line/scatter/box/heatmap/multi_panel）、画布尺寸、期刊参数（单栏/双栏、DPI、色彩空间、透明背景）、`output_contract`。冲突时以 `task.md` 提交约定为准，再以 Harbor 契约为准。

### 步骤 1：解析源数据与图型

读数据表/实验记录，确定图型、x 轴（类别/数值+单位）、各系列（数值列+误差列）、样本量与误差线含义。数值、单位、量级与源表一致，空值/缺失不臆造（见 `references/exception-handling.md`）。

### 步骤 2：建图表规格与源数据关联（重点方向一、二）

按 `assets/chart-schema.json` 产出 spec：每个系列写 `color/marker/linestyle`（图元）+ `y/yerr`（数值）+ `data_ref{field,rows,table,unit}`（源数据定位）。规则见 `references/chart-generation.md`、`references/source-data-association.md`。

### 步骤 3：校验（渲染前必做）

`scripts/validate_chart.py --spec S.json`：结构（图型合法、系列齐备）+ 源数据关联（每系列有 data_ref）+ 图元映射（颜色唯一、marker 齐备）+ 标注（轴单位、误差线含义、样本量）。硬错误必须修，软问题记 issues 并说明。

### 步骤 4：生成可编辑 SVG/PNG（重点方向三）

`scripts/render_chart.py --spec S.json --out figure.svg --png figure.png`：matplotlib 出图，`svg.fonttype='none'` 文字可编辑，CJK 字体自动选用；输出 `data_mapping.json`（series 级 color/marker/values/yerr/data_ref + glyphs 级逐柱/逐点→源表 行/字段/值 的映射）供图↔数据双向回溯。样式规则见 `references/style-annotation.md`。

### 步骤 5：导出与期刊检查

`scripts/export_figure.py --svg figure.svg --outdir out/ --width-mm 174 --dpi 600`：PDF（字体嵌入）+ TIFF（LZW，可 CMYK）+ EPS；自动记录尺寸/分辨率/字体嵌入/色彩空间到 `export_report.json`。规则见 `references/editable-export.md`。

### 步骤 6：数值交叉核验 + 复核与 result.json

先做数值交叉核验（重点方向四「源数据关联/数值一致」）：若源数据表是 CSV/TSV/JSON（或能把表导出成 CSV），跑

```
python3 scripts/verify_source.py --spec S.json --data 源表文件 --report verify_report.json
```

它把每个系列的 `y` 与源表 `data_ref.field` 在 `data_ref.rows` 行的实际值**逐项比对**，抓到抄错/截断/串行的数值即报 `MISMATCH`。有 mismatch 就改 spec 重跑 render；字段无法核验（源表缺列/行越界/文件不可解析）时如实记进 `uncertainty`，不臆造。源数据文件不可得时跳过本步并在 `change_log` 说明。

再逐系列复核：图面数值 == data_mapping.values == 源表 field 在 rows 行的值；轴单位/图例/误差线/显著性标注一致。用 `scripts/make_result.py --case … --spec … --outdir … --result … --verify verify_report.json` 自动回填 `output_contract` 全字段 + `case_id` + 标准字段（figure/data_mapping/glyph_mapping/annotation/export_checks/source_value_verification/sources/uncertainty/change_log，见 `assets/result-template.json`），再人工补齐脚本未覆盖的语义字段。写入前 `ls` 确认产物真实存在；`status` 与产物一致。

---

## 决策规则速查

| 情形 | 决策 |
|-|-|
| 柱状/折线 | x.values + series[].y，柱高/点位置=数值 |
| 散点 | series[].x + series[].y |
| 箱线 | series[].y = 观测值列表 |
| 热图 | matrix + row/col_labels + colorbar |
| 多面板 | panels[] 子图网格 |
| 系列无 data_ref | 告警不可回溯，补 field/rows/table |
| 系列颜色重复 | 改配色，图例与系列必须一一对应 |
| y 长度 ≠ x 长度 | hard error，先对齐行列 |
| 数据更新 | 改 spec 重跑，同步重绘 |
| 中文方框 | 自动选 CJK 字体，仍缺则记录并换字体 |

## 异常处理（详见 `references/exception-handling.md`）

数据缺列、空值、量级异常、标签过长、字体缺失、颜色重复、导出工具缺失、字体未嵌入、渲染崩溃等，按 reference 处置，`status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。

## 脚本与资源

| 文件 | 用途 |
|-|-|
| `scripts/render_chart.py` | 图表规格 → 可编辑 SVG + PNG + 源数据映射 |
| `scripts/export_figure.py` | SVG → PDF/PNG/TIFF/EPS + 期刊参数检查 |
| `scripts/validate_chart.py` | 结构+源数据关联+图元映射+标注校验 |
| `scripts/verify_source.py` | spec 数值 ↔ 源数据表逐项交叉核验（CSV/TSV/JSON） |
| `scripts/make_result.py` | 从 case+spec+报告组装 result.json（回填 output_contract） |
| `scripts/run_pipeline.py` | 一键 validate→render→export→汇总 report |
| `assets/chart-schema.json` | 图表规格结构定义 |
| `assets/result-template.json` | result.json 标准结构 |
| `assets/example-chart.json` | 示例（示意，非正式案例答案） |
| `assets/example-source.csv` | 示例源数据表（与 example-chart.json 数值一致，演示核验） |
| `references/*.md` | 各步骤详细规则 |

依赖：Python 3 + `matplotlib`（生成可编辑 SVG + PDF + PNG）+ `Pillow`（TIFF）+ `pdftocairo`（EPS）+ `pdffonts`（字体检查）。**不依赖 cairosvg/Inkscape**。缺失时报错退出非零。

## 最小调用示例（示意，非正式案例答案）

```bash
# 0) 读约束
cat /input/case.json     # case_id / 数据表 / 图型 / 画布mm / output_contract

# 1-2) 产出图表规格 spec.json（含 series color/marker/y/yerr/data_ref，见 assets/example-chart.json）

# 3) 校验
python3 scripts/validate_chart.py --spec /app/work/spec.json

# 4-5) 一键：校验 → 生成可编辑 SVG/PNG → 导出 PDF/TIFF/EPS → 汇总报告
python3 scripts/run_pipeline.py --spec /app/work/spec.json --outdir /app/output --width-mm 174 --dpi 600

# 6) 数值交叉核验：spec 的 y 逐项比对源数据表 field/rows（源表为 CSV/TSV/JSON 时）
python3 scripts/verify_source.py --spec /app/work/spec.json --data /app/work/source.csv --report /app/output/verify_report.json

# 7) 组装 result.json（自动回填 output_contract 全字段 + case_id + data_mapping/glyph_mapping/source_value_verification + status/sources/uncertainty/change_log）
python3 scripts/make_result.py --case /input/case.json --spec /app/work/spec.json --outdir /app/output --result /app/output/result.json --verify /app/output/verify_report.json
# 之后人工补齐脚本未覆盖的语义字段（如 output_contract 里未按名字映射的字段）
```

示意输出（标注为示例）：`figure.svg`（可编辑源）+ `figure.png/pdf/tiff/eps` + `data_mapping.json` + `pipeline_report.json` + `result.json`。

## 自查清单（提交前逐项过）

- [ ] 每个系列有 color/marker + data_ref；`data_mapping.glyphs` 逐图元（柱/点/热图单元）落到源表行/字段/值，可双向回溯。
- [ ] 图面数值 == data_mapping.values == 源表对应行值；柱状图数值标签（value_labels）与柱高一致；单位/量级一致。
- [ ] 源表为 CSV/TSV/JSON 时已跑 verify_source.py，mismatches=0；无法核验的字段已在 uncertainty 说明。
- [ ] 颜色唯一、图例与系列一一对应；误差线含义（SD/SE/CI）与样本量写明。
- [ ] 轴标签/单位/刻度齐全；显著性标记（significance[]）括号+符号已渲染，含义在 note 写明。
- [ ] 图注 caption 与 n/误差线/检验一致；科学实体命名（naming.organism/gene_convention/entities）与源材料一致。
- [ ] validate_chart 无硬错误；issues 已处理或说明。
- [ ] SVG 文字可编辑、CJK 无方框；PDF 字体已嵌入；PNG/TIFF 像素宽 ≥ mm/25.4×DPI；色彩空间/透明背景符合要求。
- [ ] result.json 回填 output_contract 全字段 + case_id + data_mapping/annotation/export_checks + status/sources/uncertainty/change_log；产物真实存在；无凭证/Token。
