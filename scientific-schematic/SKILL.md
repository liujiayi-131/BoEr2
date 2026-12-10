---
name: scientific-schematic
description: 从科研材料（文字描述、数据表或草图）生成与编辑科研示意图：抽取实体—关系清单并保留来源定位，生成分层可编辑 SVG（可编辑文字、可替换字体），按图例与数据一一对应映射配色/形状并支持数据更新后重绘，导出 PDF/EPS/SVG/TIFF/PNG 并做期刊参数检查。当任务要求把文字/数据/草图转成关系图、机制图、流程图或示意图，并交付可编辑源文件与合规导出件时使用。不负责统计图表的数值计算与统计方法、海报封面版式设计、艺术插画美化或论文写作。
---

# 科研示意图生成与编辑

把已有科研材料画成读者一眼读懂、审稿人挑不出错的示意图，并保留可继续编辑的来源。判断做没做对，不看画得多漂亮，而看三件事——**图里每个实体/关系/数值能否追溯到来源材料、图例与数据是否逐项一致且改动后能同步重绘、交付物是否同时包含可编辑源文件与合规导出件**。

## 职责边界

- 负责：实体与关系抽取 → 结构层级表达 → 空间布局 → 图例数据映射 → 可编辑源文件 → 导出适配与期刊检查 → 结果可复核。
- 不负责：统计图表的数值计算与统计方法、海报/封面版式设计、艺术插画与美化、论文写作与综述。

## 运行时输入输出（Harbor 契约，务必遵守）

- 输入：`/input/case.json`（`case_id`、材料路径、目标图型/画布/期刊参数、`output_contract`）；`/input/task.md`。
- 材料：论文 PDF、数据表、可能的草图；预装工具见 `environment/resources.yaml`。**PDF 解析是真实 PDF，无预提取答案层**——读实际文件，不依据文件名/领域标签臆造。
- 工作目录 `/app/work`；结果写入 `/app/output`。
- 关键输出：`/app/output/result.json`（回填 `output_contract` 全字段 + `case_id` + `status/sources/uncertainty/change_log`）+ 可编辑 SVG + PDF/PNG/TIFF/EPS 导出件 + 实体关系清单 + 校验/导出报告。
- 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。尽早保存诚实部分交付。

## 总流程（七步）

0. 读约束 → 1. 抽取实体与关系 → 2. 建图例与数据映射 → 3. 校验 → 4. 生成分层可编辑 SVG → 5. 导出与期刊检查 → 6. 复核与 result.json。

---

### 步骤 0：读约束

读 `/input/case.json` 与 `/input/task.md`：`case_id`、材料路径、图型（relationship_schematic/mechanism/flow/hierarchy/chart）、画布尺寸（mm）、目标期刊参数（单栏/双栏、DPI、色彩空间）、`output_contract`。冲突时以 `task.md` 提交约定为准，再以 Harbor 契约为准。

### 步骤 1：抽取实体与关系（重点方向一）

读材料，按 `references/entity-relation-extraction.md` 产出**实体—关系清单**（`assets/entity-relation-schema.json`）：实体（label/type/attributes/category/color/shape）+ 关系（from/to/type/direction）+ 每个元素 `source.ref` 与逐字 `verbatim`。label 用原文用名，属性只写材料中出现的值，激活/抑制方向不画反，无依据的元素不画或标"作者推断"。

### 步骤 2：建图例与数据映射（重点方向二）

按 `references/legend-data-mapping.md`：图例 `category` 与数据表分类一一对应；每类别唯一颜色+形状；实体绑 category 自动继承颜色/形状；数值/单位与材料一致。

### 步骤 3：校验（渲染前必做）

`scripts/validate_diagram.py --spec S.json`：结构（id 唯一、关系指向存在实体、无自环）+ 可回溯（每元素有 source.ref）+ 关系语义（激活/抑制方向不与原文措辞矛盾、原文实体出现顺序与 from→to 一致）+ 图例-数据一致（颜色唯一、形状唯一、category 一一对应）。硬错误必须修，软问题记 issues 并说明（软问题不改变 `status`）。

### 步骤 4：生成分层可编辑 SVG（重点方向三）

`scripts/render_schematic.py --spec S.json --out figure.svg`：按拓扑分层自动布局（上游在左、下游在右），激活/抑制/结合/包含分别用箭头/T 形/圆点/菱形端符；输出 `<g id="edges/nodes/labels/legend">` 分层、`<text>` 可编辑文字、根节点 `font-family` 可替换。布局与层级规则见 `references/structure-hierarchy.md`、`references/layout-spec.md`。

### 步骤 5：导出与期刊检查

`scripts/export_figure.py --svg figure.svg --outdir out/ --width-mm 174 --dpi 600`：PDF（矢量，字体嵌入）+ PNG（目标宽度×DPI）+ TIFF（LZW，可选 CMYK）+ EPS；自动记录尺寸/分辨率/字体嵌入/色彩空间到 `export_report.json`。规则见 `references/editable-export.md`。

### 步骤 6：复核与 result.json

回读 SVG 文本逐条对照实体—关系清单与材料（箭头方向、端符、图例、数值单位）；用 `scripts/make_result.py --case /input/case.json --spec /app/work/spec.json --outdir /app/output --result /app/output/result.json` 自动回填 `output_contract` 全字段 + `case_id` + 标准字段（figure/entity_relations/legend_data_mapping/export_checks/sources/uncertainty/change_log，见 `assets/result-template.json`），再人工补齐脚本未覆盖的语义字段。写入前 `ls` 确认产物真实存在；`status` 与产物一致。

---

## 决策规则速查

| 情形 | 决策 |
|-|-|
| "activates/induces/promotes" | activation，实线箭头 → |
| "inhibits/represses/suppresses" | inhibition，T 形端 ⊣ |
| "binds/interacts" | binding，圆点端 ● |
| "contains/part of" | contains，空心菱形端 ◇，不画成并列 |
| 关系方向不明 | generic + uncertainty，不猜激活/抑制 |
| 实体无来源依据 | 删除或标"作者推断" |
| 图例与数据类别不符 | 改 data.categories 或 legend 后重绘 |
| 数据更新 | 改 JSON 重新 render/export，同步重绘 |
| 字体缺失 | 改 SVG 根 font-family，重导出查缺字 |

## 异常处理（详见 `references/exception-handling.md`）

来源缺失、描述矛盾、图例与数据不符、字体缺失、导出工具缺失、字体未嵌入、渲染崩溃等，按 reference 处置，`status=partial/failed` + `uncertainty` + `change_log` 诚实记录，不编造状态或数据。

## 脚本与资源

| 文件 | 用途 |
|-|-|
| `scripts/render_schematic.py` | 实体—关系清单 → 分层可编辑 SVG（拓扑布局+关系端符+图例） |
| `scripts/export_figure.py` | SVG → PDF/PNG/TIFF/EPS + 期刊参数检查 |
| `scripts/validate_diagram.py` | 结构+可回溯+关系方向/极性一致性+图例颜色形状一致性+包含环校验 |
| `scripts/make_result.py` | 从 case+spec+报告组装 result.json（回填 output_contract） |
| `scripts/run_pipeline.py` | 一键 validate→render→export→汇总 report |
| `assets/entity-relation-schema.json` | 实体—关系清单结构定义 |
| `assets/result-template.json` | result.json 标准结构 |
| `assets/example-entity-relations.json` | 示例（示意，非正式案例答案） |
| `references/*.md` | 各步骤详细规则 |

依赖：Python 3 + `matplotlib`（生成可编辑 SVG + PDF + PNG）+ `Pillow`（TIFF）+ `pdftocairo`（EPS）+ `pdffonts`（字体嵌入检查）。**不依赖 cairosvg/Inkscape**，运行时只需这些标准库与 poppler。缺失时报错退出非零。

## 最小调用示例（示意，非正式案例答案）

```bash
# 0) 读约束
cat /input/case.json     # case_id / 材料 / 图型 / 画布mm / output_contract

# 1-2) 产出实体—关系清单 spec.json（含 source.ref 与图例，见 assets/example-entity-relations.json）

# 3) 校验
python3 scripts/validate_diagram.py --spec /app/work/spec.json

# 4-5) 一键：校验 → 生成可编辑 SVG → 导出 PDF/PNG/TIFF/EPS → 汇总报告
python3 scripts/run_pipeline.py --spec /app/work/spec.json --outdir /app/output --width-mm 174 --dpi 600

# 6) 组装 result.json（自动回填 output_contract + case_id + entity_relations/legend_data_mapping/export_checks + status/sources/uncertainty/change_log）
python3 scripts/make_result.py --case /input/case.json --spec /app/work/spec.json \
  --outdir /app/output --result /app/output/result.json
```

示意输出（标注为示例）：`figure.svg`（分层可编辑源）+ `figure.pdf/png/tiff/eps` + `pipeline_report.json` + `result.json`。

## 自查清单（提交前逐项过）

- [ ] 每个实体/关系有 source.ref + verbatim，label/数值/单位与材料一致，方向不反。
- [ ] 图例 category 与数据分类一一对应，颜色唯一、形状唯一，实体 category/shape 与图例一致。
- [ ] validate_diagram 无硬错误；关系类型/方向合法、无自环、包含关系无环；激活/抑制极性不与原文矛盾、from→to 顺序与原文一致；issues 已处理或说明。
- [ ] SVG 分层（edges/nodes/labels/legend）、文字可编辑、font-family 可替换；箭头/端符与关系类型一致。
- [ ] 无节点重叠、文字溢出、引导线穿节点；缩到目标尺寸仍可读。
- [ ] PDF 字体已嵌入；PNG/TIFF 像素宽 ≥ mm/25.4×DPI；色彩空间符合要求。
- [ ] result.json 回填 output_contract 全字段 + case_id + entity_relations/legend_data_mapping/export_checks + status/sources/uncertainty/change_log；产物真实存在；无凭证/Token。
