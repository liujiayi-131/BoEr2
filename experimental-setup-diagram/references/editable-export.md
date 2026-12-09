# 可编辑性与导出规范

目标：图层、文字、图例、配色可修改；字体嵌入、矢量导出、分辨率与画布尺寸符合投稿与汇报要求。

## 格式与做法

| 格式 | 用途 | 做法 |
|-|-|-|
| SVG | 可编辑源 | render_route 手写分层 SVG（`<g id="lanes/edges/nodes/labels/legend/edge-legend">` + `<text>`） |
| PDF | 矢量投稿 | matplotlib 同一布局直出（字体嵌入/子集） |
| PNG | 预览/位图 | matplotlib 按目标物理宽度×DPI 直出 |
| TIFF | 印刷/期刊 | PNG → Pillow 存 TIFF，LZW 压缩，写 DPI，可转 CMYK |
| EPS | 老刊投稿 | PDF → pdftocairo -eps |

**不依赖 cairosvg/Inkscape**：PDF/PNG 由 matplotlib 生成，EPS/TIFF 由 poppler/Pillow 生成。

## SVG 图层约定

- `<g id="lanes">`：阶段泳道（背景 + 阶段名/目标/方法）。
- `<g id="edges">`：流向线 + 分支/循环标注。
- `<g id="nodes">`：实体形状（步骤/判定/里程碑/起止/输入输出）。
- `<g id="labels">`：实体文字（`<text>`，可直接改标签）。
- `<g id="legend">`：颜色图例。
- `<g id="edge-legend">`：流向类型图例。
- 根 `font-family` 可整体替换字体；文字不做描边，保证可编辑。

## 导出检查（export_figure.py）

- PDF：`pdffonts` 检查字体嵌入（防中文变方框）。
- PNG/TIFF：像素宽 ≥ 目标物理宽度 × DPI（默认 174 mm × 600 dpi）。
- 色彩空间：rgb 或 cmyk。

## 可改可重导出

「改一个标注并重新导出」= 编辑 `entities[*].label` 或 `phases[*].goal` 后重跑：

```bash
python3 scripts/run_pipeline.py --spec spec.json --outdir outputs/
```

输出确定性可复现；`source.verbatim` 保留原文便于追溯改动。
