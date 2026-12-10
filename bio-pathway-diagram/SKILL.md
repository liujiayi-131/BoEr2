---
name: bio-pathway-diagram
description: 依据给定科研材料生成或编辑可复用的生物机制图/通路图（SVG 分层可编辑源 + PDF/PNG/TIFF/EPS 导出）。当任务要求把机制文字转为实体-关系图、区分基因/蛋白与同义名、把促进/抑制/磷酸化/泛素化/结合/募集/转运映射为不同箭头并标注证据强度、按胞外-膜-胞质-核区室布局时使用。不用于统计图表的数值作图，也不用于论文排版美化。
---

# 生物机制与通路图绘制

把机制材料变成一份**可逐条质疑、可回溯、可编辑重导出**的通路图。核心是画对，不是画满：每个实体、每条边都要能回到输入材料或权威命名；图例/配色与图面自洽；他人能打开源文件改一个标签并重新导出。

## 输入 / 输出

- 输入：`/input/case.json`（含 `output_contract` 字段清单、`case_id`、材料路径）与 `/input/task.md`；材料可能为 PDF/文本，**必须实际读取**，不凭文件名猜内容。
- 工作目录：`/app/work`；最终产物放 `/app/output`。
- 输出：`/app/output/result.json`（回填 `output_contract` 全部字段 + `case_id` + `status`/`sources`/`uncertainty`/`change_log`），以及可编辑源文件与导出件。

## 流程（一命令链路）

1. **读材料定实体**：从材料提取基因、蛋白、复合物、家族、细胞类型、亚细胞区室；按 `references/naming-norms.md` 写 `entity_type`/`species`/`aliases`/`entity_id`/`compartment`/`source`，消歧同名异义、合并异名同义。
2. **定关系与语义**：按 `references/interaction-semantics.md` 把动词映射为 `type`（activation/inhibition/phosphorylation/ubiquitination/binding/recruitment/translocation/...）与 `evidence`（strong/moderate/weak/speculative）。
3. **定区室与布局**：按 `references/pathway-topology.md` 写 `compartments`（extracellular→membrane→cytoplasm→nucleus 自上而下）并给实体指定 `compartment`；无区室信息则省略，由脚本拓扑分层。
4. **写规格 JSON**：参照 `assets/pathway-schema.json` 与 `assets/example-pathway.json` 写入 `/app/work/spec.json`。
5. **校验 + 出图 + 导出**：
   ```bash
   python3 scripts/run_pipeline.py --spec /app/work/spec.json --outdir /app/output
   ```
   内部依次执行 `validate_pathway.py`（命名/语义/拓扑硬错退出非零；关系类型与原文动词矛盾、修饰动词张冠李戴时报软问题）→ `render_pathway.py`（分层 SVG + matplotlib PDF/PNG）→ `export_figure.py`（EPS/TIFF + 字体/DPI 检查）。
6. **组装 result.json**：
   ```bash
   python3 scripts/make_result.py --case /input/case.json --spec /app/work/spec.json \
       --outdir /app/output --result /app/output/result.json
   ```
   该脚本自动回填 `case_id`、`status`、`sources`、`uncertainty`、`change_log`、实体/关系/图例清单、导出检查，并**按名字自动映射 `output_contract` 各字段**（svg/pdf/png/entities/relations/legend 等）；未匹配的字段填入空值并记入 `uncertainty`。之后人工补齐脚本未覆盖的语义字段，确保 `output_contract` 全部字段非空。

## 关键规则（细节见 references/）

- **命名**：基因/蛋白靠 `entity_type` 区分，渲染自动加**斜体（gene）／加粗（complex）／斜体加粗（family）**，旧名只入 `aliases`，复合物与家族用 `members`。详见 `references/naming-norms.md`。
- **语义**：线型编码证据强度（实线 strong / 虚线 moderate / 点线 weak·speculative），箭头/端点编码关系类型（→ 激活，⊣ 抑制，●—● 结合，→P/Ub/Me/Ac 修饰，◇ 组成）；图底部自动生成**边类型图例 + 证据线型图例**。详见 `references/interaction-semantics.md`。
- **拓扑**：受体在膜、配体在胞外、转录因子在核；反馈环从下游指回上游。详见 `references/pathway-topology.md`。
- **导出**：SVG 分层 `<g>` + 可编辑 `<text>`，根 `font-family` 可换字体；PDF/PNG 由 matplotlib 生成，不依赖 cairosvg/Inkscape。详见 `references/editable-export.md`。

## 依赖

Python 3 + `matplotlib`（生成 SVG/PDF/PNG）+ `Pillow`（TIFF）+ `pdftocairo`/`pdffonts`（EPS/字体检查，poppler）。**不依赖 cairosvg/Inkscape**。缺工具时单项格式降级并在 `export_report` 记录。

## 异常处理

方向/证据缺失→标 `unknown`/`speculative` 并写入 `uncertainty`，不擅定；同名异义/异名同义、引用缺失→validate 硬错退出非零；导出失败→保留已有格式并记录。详见 `references/exception-handling.md`。

## 最小调用示例

```bash
python3 scripts/run_pipeline.py --spec assets/example-pathway.json --outdir /tmp/out
# -> figure.svg / figure.pdf / figure.png / figure.eps / figure.tiff + pipeline_report.json
```

`assets/example-pathway.json` 为**示意**（占位实体与关系），不冒充正式案例答案。

## 自查清单

- [ ] 每个实体有 `entity_type`/`species` 与 `entity_id` 或 `source`；同名异义、异名同义已消歧。
- [ ] 每条边 `type` 语义正确、`evidence` 明确、`source` 可回溯；修饰类用 P/Ub/Me/Ac 标注；激活/抑制极性、修饰动词与 verbatim 不矛盾。
- [ ] 区室层级正确（受体在膜、转录因子在核）；分支/反馈环走向正确。
- [ ] 图例 `category`/`color` 与图面实体一一对应。
- [ ] `result.json` 回填 `output_contract` 全字段 + `case_id` + status/sources/uncertainty/change_log。
- [ ] SVG/PDF/PNG 均已产出，字体嵌入、DPI 达标。
