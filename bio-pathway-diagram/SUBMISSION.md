# 生物机制与通路图绘制 · 提交说明

## 好任务

生物机制图不是装饰插图，而是一份可被逐条质疑的机制陈述：哪些实体（基因/蛋白/复合物/家族/细胞/区室）、什么相互作用（激活/抑制/修饰/结合/转运）、通路如何流动、颜色线宽大小编码了什么。读者据此判断机制是否成立，画错一个箭头就等于给出一个错误论断。

现有 Agent 的失败高度集中：把机制文字里的名词平铺成节点随意连线，不区分激活与抑制；不区分基因与蛋白（*TP53* 与 p53 混用）、不处理同义名/旧名/复合物/家族，同名异义与异名同义导致错画；磷酸化/泛素化/结合/募集/转运被统一画成一根箭头，证据强弱无从区分；受体画进胞质、上下游颠倒、区室错位；只出位图没有可编辑源文件；图例与配色线宽对不上；图面数值找不到来源。

本作品解决：**让 Agent 从机制材料稳定走通「材料→实体与关系清单→语义正确的通路图→可编辑源文件与合规导出件」，每个元素可回溯、语义与证据可区分、源文件可改标签重导出**。

## 好作品

可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 模板），遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出分层可编辑 SVG、PDF/PNG/TIFF/EPS 导出件、实体—关系清单与 `result.json`。

聚焦三个方向：

1. **生物实体与命名规范**（`references/naming-norms.md`）：`entity_type` 区分基因/蛋白/复合物/家族/化合物/细胞/区室；`species` 物种前缀、`aliases` 同义名与旧名、`members` 复合物与家族成员、`entity_id` + `source.ref/verbatim` 来源标注；`validate_pathway.py` 检测**同名异义**（同 label 不同实体）与**异名同义**（同 alias 多实体）硬错。
2. **相互作用与调控语义**（`references/interaction-semantics.md`）：促进/抑制/磷酸化/泛素化/甲基化/乙酰化/结合/募集/转运/剪切/转化/组成映射为可区分箭头与端点（→ 激活、⊣ 抑制、●—● 结合、→P/Ub/Me/Ac 修饰、◇ 组成）；`evidence`（strong/moderate/weak/speculative）控制实线/虚线/点线，把「已证实」与「推测」分开。
3. **可编辑源文件与导出**（`references/editable-export.md`）：`render_pathway.py` 生成分层 SVG（`<g>` 分层、`<text>` 可编辑、font-family 可替换）+ matplotlib PDF/PNG（不依赖 cairosvg/Inkscape）；`export_figure.py` 出 EPS/TIFF + 字体嵌入/DPI 检查。

渲染器另自动落实两处图面编码，保证「写进规范的也画在图上」：**基因斜体、复合物加粗、家族斜体加粗**；图底部自动生成**边类型图例**（→ 激活、⊣ 抑制、●—● 结合、→P/Ub/Me/Ac 修饰、◇ 组成）与**证据线型图例**（实线/虚线/点线）。`make_result.py` 从 case.json + spec + pipeline 报告组装 `result.json`，按名字自动回填 `output_contract` 字段，减少漏填。

另含通路拓扑（`references/pathway-topology.md`，胞外-膜-胞质-核四带 + 拓扑分层 + 反馈环）与异常处理（`references/exception-handling.md`）。

## 好效果

平台用相同 3 个固定案例分别运行「基础 Agent」与「加载本 Skill 的 Agent」比较。本 Skill 通过「结构化规格 + 语义/命名校验 + 确定性脚本渲染 + 导出合规检查」，相对基础 Agent 的预期改善（方法层面，实际分数以平台评测为准）：实体命名与消歧、关系语义与证据区分、区室布局、可编辑源文件与可回溯性均稳定增强。

## 目录结构

- `SKILL.md`：用途、调用方式、流程、最小示例、自查清单。
- `references/`：naming-norms、interaction-semantics、pathway-topology、editable-export、exception-handling。
- `scripts/`：validate_pathway、render_pathway、export_figure、make_result、run_pipeline。
- `assets/`：pathway-schema、result-template、example-pathway（示意，占位数据）。

## 依赖

Python 3 + `matplotlib` + `Pillow` + `pdftocairo`/`pdffonts`（poppler）。不依赖 cairosvg/Inkscape。

## 最小示例

```bash
python3 scripts/run_pipeline.py --spec assets/example-pathway.json --outdir /tmp/out
```
