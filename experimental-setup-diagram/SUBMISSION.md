# 实验装置与技术路线图 · 提交说明

## 好任务

科研人员在写实验方案、组会汇报、基金申请与论文方法部分时，要把「装置怎么搭、步骤怎么走、物料从哪来到哪去、技术路线分几个阶段」画成别人能看懂的图。这类图不是装饰：部件名称与材料对不上、管路被凭空补齐、流向箭头反向、步骤编号与正文错位、图例配色不一致，都会让读者对整套方案产生误读。

现有 Agent 的常见失败：把名词平铺成节点随意连线，不区分主序列与并行支路；循环回流画成单向箭头、终止条件缺失；阶段目标/方法/里程碑被并列罗列而非体现推进顺序；只出位图没有可编辑源文件，字体未嵌入导致中文变方框；编号与正文无法逐条对照。

本作品解决：**让 Agent 从材料稳定走通「材料→编号步骤与流向→阶段/里程碑技术路线→可编辑源文件与合规导出件」，顺序与依赖可回溯、编号逐条对照、源文件可改标注重导出**。

## 好作品

可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 模板），遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出分层可编辑 SVG、PDF/PNG/TIFF/EPS、实体—关系清单与 `result.json`。

聚焦三个方向：

1. **步骤顺序表达**（`references/step-sequence.md`）：`step_number` 编号与正文逐条对照（并行支路 2a/2b）；关系 `sequence/branch/join/loop/terminate` 表达主序列、并行支路、循环回流与终止条件；`validate_route.py` 检测重复编号、分支缺条件、循环缺方向。
2. **技术路线表达**（`references/technical-route.md`）：`phases` 阶段泳道（`goal` 目标 / `methods` 方法 / `milestones` 里程碑），里程碑六边形 + `dependency` 虚线表达「先完成 X 才能开始 Y」，体现推进顺序而非并列罗列。
3. **可编辑性与导出规范**（`references/editable-export.md`）：`render_route.py` 生成分层 SVG（`lanes/edges/nodes/labels/legend/edge-legend` 图层 + 可编辑 `<text>` + font-family 可替换）+ matplotlib PDF/PNG（不依赖 cairosvg/Inkscape）；`export_figure.py` 出 EPS/TIFF + 字体嵌入/DPI 检查。

`render_route.py` 另自动落实：步骤编号前缀、流向类型图例（sequence/branch/loop/dependency/terminate 实虚线与颜色）、阶段泳道目标/方法标注。`make_result.py` 从 case.json + spec + pipeline 报告组装 `result.json`，按名字自动回填 `output_contract` 字段。

## 好效果

平台用相同 3 个固定案例分别运行「基础 Agent」与「加载本 Skill 的 Agent」比较。本 Skill 通过「结构化规格 + 编号/流向校验 + 确定性脚本渲染 + 导出合规检查」，相对基础 Agent 的预期改善（方法层面，实际分数以平台评测为准）：步骤编号与顺序、分支/循环/终止语义、阶段/里程碑技术路线、可编辑源文件与可回溯性均稳定增强。

## 目录结构

- `SKILL.md`：用途、流程、最小示例、自查清单。
- `references/`：step-sequence、technical-route、editable-export、exception-handling。
- `scripts/`：validate_route、render_route、export_figure、make_result、run_pipeline。
- `assets/`：route-schema、result-template、example-route（示意，占位数据）。

## 依赖

Python 3 + `matplotlib` + `Pillow` + `pdftocairo`/`pdffonts`（poppler）。不依赖 cairosvg/Inkscape。

## 最小示例

```bash
python3 scripts/run_pipeline.py --spec assets/example-route.json --outdir /tmp/out
```
