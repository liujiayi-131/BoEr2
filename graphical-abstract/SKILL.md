---
name: graphical-abstract
description: 依据给定科研材料生成或编辑单页可复用的图形摘要（Graphical Abstract），交付分层可编辑 SVG + PDF/PNG/TIFF/EPS。当任务要求把研究问题、方法路线、核心结果与结论压缩为「面板—要点」多面板图、把数值映射到颜色/长度/面积/亮度视觉通道并配色阶图例时使用。不用于生物机制通路图（基因蛋白关系），也不用于统计图表数值作图或论文正文排版。
---

# 图形摘要（Graphical Abstract）绘制

把「研究问题—方法—核心结果—结论」压缩成单页自洽的视觉语言：面板化呈现要点、数据用视觉通道编码、图注只放不进图面的信息，并且可编辑、可复跑、可逐项回溯到材料。

## 输入 / 输出

- 输入：`/input/case.json`（含 `output_contract`、`case_id`、材料路径）与 `/input/task.md`；材料可能为 PDF/文本，**必须实际读取**，不凭文件名猜内容。
- 工作目录：`/app/work`；产物放 `/app/output`。
- 输出：`/app/output/result.json`（回填 `output_contract` 全部字段 + `case_id` + `status`/`sources`/`uncertainty`/`change_log`），以及可编辑源文件与导出件。

## 流程（一命令链路）

1. **读材料分角色**：按 `references/panel-keypoint.md` 识别问题/方法/结果/结论，每个角色建一个面板，写 `keypoint` 与 `on_figure`/`caption_only`（图上 vs 图注分工）。
2. **定数据编码**：按 `references/data-encoding.md` 把 1–2 个核心数值映射到 `color/brightness/length/area` 通道，写 `data_encoding[]`（field/unit/min/max/palette/colorblind_safe）。
3. **写规格 JSON**：参照 `assets/abstract-schema.json` 与 `assets/example-abstract.json` 写入 `/app/work/spec.json`；实体带 `panel` 归属，结果实体带 `encoding:{field,value}`，机制链写成 `relations`。
4. **校验 + 出图 + 导出**：
   ```bash
   python3 scripts/run_pipeline.py --spec /app/work/spec.json --outdir /app/output
   ```
   内部依次 `validate_abstract.py`（面板/编码/引用硬错退出非零；软问题覆盖编码数值越界、关系方向与来源、图例分类对应、灰度可辨性）→ `render_abstract.py`（分层 SVG + matplotlib PDF/PNG）→ `export_figure.py`（EPS/TIFF + 字体/DPI 检查）。
5. **组装 result.json**：
   ```bash
   python3 scripts/make_result.py --case /input/case.json --spec /app/work/spec.json \
       --outdir /app/output --result /app/output/result.json
   ```
   自动回填 `case_id`/`status`/`sources`/`uncertainty`/`change_log`、面板/实体/关系/数据编码/图注、导出检查，并按名字映射 `output_contract` 字段；之后人工补齐脚本未覆盖的语义字段。

## 关键规则（细节见 references/）

- **面板—要点**：question/method/result/conclusion 各一面板，`keypoint` 上图、`caption_only` 进图注；结论缺失标 uncertainty 不编造。详见 `references/panel-keypoint.md`。
- **数据编码**：颜色/亮度→填充色（默认 viridis，灰度安全），长度/面积→图形尺寸；图底自动绘制色阶（field+unit+min/max）与大小参考；分类型用 Okabe-Ito 色盲安全色。详见 `references/data-encoding.md`。
- **导出**：SVG 分层 `<g>` + 可编辑 `<text>`，根 `font-family` 可换；PDF/PNG 由 matplotlib 生成，不依赖 cairosvg/Inkscape。详见 `references/editable-export.md`。

## 依赖

Python 3 + `matplotlib`（SVG/PDF/PNG + 色阶）+ `Pillow`（TIFF）+ `pdftocairo`/`pdffonts`（EPS/字体检查，poppler）。**不依赖 cairosvg/Inkscape**。

## 异常处理

缺数值→不编码写 uncertainty；encoding.field 未声明/min≥max→validate 硬错；文字溢出→调缩放或画布；字体/导出失败→降级并记录。详见 `references/exception-handling.md`。

## 最小调用示例

```bash
python3 scripts/run_pipeline.py --spec assets/example-abstract.json --outdir /tmp/out
# -> figure.svg / figure.pdf / figure.png / figure.eps / figure.tiff + pipeline_report.json
```

`assets/example-abstract.json` 为**示意**（占位面板/实体/数值），不冒充正式案例答案。

## 自查清单

- [ ] 问题/方法/结果/结论四面板齐全，keypoint 与 caption_only 分工清楚，面板按阅读顺序编号。
- [ ] 核心结果有 data_encoding，图例/色阶/单位与原始数据一一对应；每个编码实体带数值+单位标注。
- [ ] 每个编码实体的 value 落在对应 data_encoding 的 [min, max] 内（越界=色阶/图例与数值标签不一致）。
- [ ] 每个 relation 有 type（arrow/inhibit/contain/causal）+ source；同一对实体不存在方向相反的矛盾关系。
- [ ] 实体 category 若使用分类型颜色，legend.items 里有对应条目；分类型颜色灰度可辨。
- [ ] 长度通道柱高基线对齐（条形图），颜色通道用色盲/灰度安全调色板；一个通道只编码一个字段。
- [ ] 有尺度信息则加 scale_bar 比例尺（value/unit/px）。
- [ ] 每个实体/关系/数值有 source 可回溯。
- [ ] `result.json` 回填 `output_contract` 全字段 + case_id + status/sources/uncertainty/change_log。
- [ ] SVG/PDF/PNG 已产出，字体嵌入、DPI 达标。
