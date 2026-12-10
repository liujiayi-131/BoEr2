---
name: experimental-setup-diagram
description: 依据给定科研材料生成或编辑可复用的实验装置图、工艺流程图或技术路线图（分层可编辑 SVG + PDF/PNG/TIFF/EPS 导出）。当任务要求把工艺描述转成带编号的流程图（主序列、并行支路、循环回流、终止条件，编号与正文对照）、把研究内容划为阶段与里程碑画出目标/方法/依赖时使用。不用于生物机制图（基因蛋白通路），也不用于统计图表数值作图或论文排版。
---

# 实验装置与技术路线图绘制

把「装置怎么搭、步骤怎么走、物料从哪来到哪去、技术路线分几个阶段」画成可逐条复核、可编辑重导出的图稿。核心是画对顺序与依赖：每个实体、每条边都能回溯到输入材料；编号与正文逐条对照；他人能打开源文件改一个标注并重导出。

## 输入 / 输出

- 输入：`/input/case.json`（含 `output_contract`、`case_id`、材料路径）与 `/input/task.md`；材料可能为 PDF/文本，**必须实际读取**，不凭文件名猜内容。
- 工作目录：`/app/work`；产物放 `/app/output`。
- 输出：`/app/output/result.json`（回填 `output_contract` 全部字段 + `case_id` + `status`/`sources`/`uncertainty`/`change_log`），以及可编辑源文件与导出件。

## 流程（一命令链路）

1. **读材料定实体**：提取步骤、判定点、里程碑、起止、输入输出、装置部件；给每个 `step` 编 `step_number`（1/2/3，并行支路用 2a/2b），写 `source.ref/verbatim`。
2. **定顺序与流向**：按 `references/step-sequence.md` 把「然后/若…则/循环/直到/结束」映射为 `sequence/branch/loop/terminate`；技术路线再按 `references/technical-route.md` 写 `phases`（阶段泳道：label/goal/methods/milestones）与 `dependency`。
3. **写规格 JSON**：参照 `assets/route-schema.json` 与 `assets/example-route.json` 写入 `/app/work/spec.json`。
4. **校验 + 出图 + 导出**：
   ```bash
   python3 scripts/run_pipeline.py --spec /app/work/spec.json --outdir /app/output
   ```
   内部依次 `validate_route.py`（编号/流向/泳道硬错退出非零）→ `render_route.py`（分层 SVG + matplotlib PDF/PNG）→ `export_figure.py`（EPS/TIFF + 字体/DPI 检查）。
5. **组装 result.json**：
   ```bash
   python3 scripts/make_result.py --case /input/case.json --spec /app/work/spec.json \
       --outdir /app/output --result /app/output/result.json
   ```
   自动回填 `case_id`/`status`/`sources`/`uncertainty`/`change_log`、实体/关系/泳道/图例、导出检查，并按名字映射 `output_contract` 字段；之后人工补齐脚本未覆盖的语义字段。

## 关键规则（细节见 references/）

- **编号**：`step_number` 必填且唯一，渲染自动加「编号. 」前缀；`source.verbatim` 保证逐条对照。详见 `references/step-sequence.md`。
- **流向**：sequence 实线箭头、branch 标是/否、loop 红色虚线回流、dependency 棕色虚线、material_flow 绿色；图底自动生成流向图例。详见 `references/step-sequence.md`。
- **技术路线**：阶段=泳道（目标/方法标注）、里程碑=六边形、阶段间=dependency 虚线，体现推进顺序而非并列。详见 `references/technical-route.md`。
- **导出**：SVG 分层 `<g>` + 可编辑 `<text>`，根 `font-family` 可换；PDF/PNG 由 matplotlib 生成，不依赖 cairosvg/Inkscape。详见 `references/editable-export.md`。

## 依赖

Python 3 + `matplotlib`（SVG/PDF/PNG）+ `Pillow`（TIFF）+ `pdftocairo`/`pdffonts`（EPS/字体检查，poppler）。**不依赖 cairosvg/Inkscape**。

## 异常处理

顺序缺失→标 `uncertainty` 不臆造；编号重复/引用缺失→validate 硬错；分支缺条件、循环缺终止条件→告警并写 uncertainty；字体/导出失败→降级并记录。详见 `references/exception-handling.md`。

## 最小调用示例

```bash
python3 scripts/run_pipeline.py --spec assets/example-route.json --outdir /tmp/out
# -> figure.svg / figure.pdf / figure.png / figure.eps / figure.tiff + pipeline_report.json
```

`assets/example-route.json` 为**示意**（占位阶段/步骤/里程碑），不冒充正式案例答案。

## 自查清单

- [ ] 每个 `step` 有唯一 `step_number` 且与正文逐条对照（source 齐备）。
- [ ] 主序列/并行支路/循环回流/终止条件齐全；branch 有是/否，loop 有方向与终止说明。
- [ ] 技术路线有阶段泳道（目标/方法 + 阶段配色）与里程碑；材料明确给出输入/输出时用平行四边形实体 + material_flow 边表达，材料未给则标 uncertainty、不臆造。
- [ ] 循环回流若材料写明终止条件则填 `termination`（渲染为「循环 直到 X」）；材料未写则标 uncertainty、不编造条件。
- [ ] 图例与图面一致（颜色 + 流向类型，含 material flow）。
- [ ] `result.json` 回填 `output_contract` 全字段 + case_id + status/sources/uncertainty/change_log。
- [ ] SVG/PDF/PNG 已产出，字体嵌入、DPI 达标。
