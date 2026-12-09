# 图形摘要（Graphical Abstract）· 提交说明

## 好任务

图形摘要是论文、基金申请与成果汇报里最易被快速浏览、也最易被误读的一页：单页内把研究问题、方法路线、核心结果与结论压缩成自洽视觉语言。现有 Agent 的失败集中在「画出来进不了真实科研流程」：实体张冠李戴、通路因果颠倒、图例颜色与数据编码不对应；同一份材料两次运行版式完全不同；只留 PNG 截图，箭头/分组色/数值标签无从追溯；图中数字在来源材料里找不到记录；画布溢出、字号过小、导出字体被替换后只能整张重画。

本作品解决：**让 Agent 从材料稳定走通「材料→面板—要点映射→数据视觉编码→可编辑源文件与合规导出件」，每个实体/关系/数值可回溯、同输入可复现、源文件可改要点或数值后重导出**。

## 好作品

可被 Agent 调用的 Skill（`SKILL.md` + 规则 + 脚本 + 模板），遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出分层可编辑 SVG、PDF/PNG/TIFF/EPS、面板—要点映射、数据编码清单与 `result.json`。

聚焦三个方向：

1. **研究问题与机制的图形化抽取**（`references/panel-keypoint.md`）：`panels` 面板—要点映射，question/method/result/conclusion 各一面板，`keypoint` 上图、`on_figure`/`caption_only` 明确图上与图注分工，机制链写成 `relations`。
2. **数据编码与图例标注**（`references/data-encoding.md`）：核心结果映射到 `color/brightness/length/area` 视觉通道，`data_encoding[]` 声明 field/unit/min/max/palette；渲染器自动绘制色阶（colorbar）+ 大小参考，连续色默认 viridis、分类型用 Okabe-Ito，兼顾色觉差异与灰度打印。
3. **可编辑源文件与导出规范**（`references/editable-export.md`）：`render_abstract.py` 生成分层 SVG（`panels/edges/nodes/labels/legend/data-legend` + 可编辑 `<text>` + font-family 可替换）+ matplotlib PDF/PNG（不依赖 cairosvg/Inkscape）；`export_figure.py` 出 EPS/TIFF + 字体嵌入/DPI 检查。

`make_result.py` 从 case.json + spec + pipeline 报告组装 `result.json`，按名字自动回填 `output_contract` 字段。

## 好效果

平台用相同 3 个固定案例分别运行「基础 Agent」与「加载本 Skill 的 Agent」比较。本 Skill 通过「结构化规格 + 面板/编码校验 + 确定性脚本渲染 + 导出合规检查」，相对基础 Agent 的预期改善（方法层面，实际分数以平台评测为准）：面板—要点结构、数据编码与图例一致性、色盲/灰度安全、可编辑源文件与可回溯性均稳定增强。

## 目录结构

- `SKILL.md`：用途、流程、最小示例、自查清单。
- `references/`：panel-keypoint、data-encoding、editable-export、exception-handling。
- `scripts/`：validate_abstract、render_abstract、export_figure、make_result、run_pipeline。
- `assets/`：abstract-schema、result-template、example-abstract（示意，占位数据）。

## 依赖

Python 3 + `matplotlib` + `Pillow` + `pdftocairo`/`pdffonts`（poppler）。不依赖 cairosvg/Inkscape。

## 最小示例

```bash
python3 scripts/run_pipeline.py --spec assets/example-abstract.json --outdir /tmp/out
```
