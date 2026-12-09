# 可编辑源文件与导出

目标：交付分层、命名清晰、字体可替换的源文件，并保证 PDF/PNG/SVG 等导出在分辨率、字体和图层上可用。

## 格式与做法

| 格式 | 用途 | 做法 |
|-|-|-|
| SVG | 可编辑源 | render_pathway 手写分层 SVG（`<g id="compartments/edges/nodes/labels/legend">` + `<text>`） |
| PDF | 矢量投稿 | matplotlib 同一布局直出（字体嵌入/子集） |
| PNG | 预览/位图 | matplotlib 按目标物理宽度×DPI 直出 |
| TIFF | 印刷/期刊 | PNG → Pillow 存 TIFF，LZW 压缩，写 DPI，可转 CMYK |
| EPS | 老刊投稿 | PDF → pdftocairo -eps |

**不依赖 cairosvg/Inkscape**：PDF/PNG 由 matplotlib 从同一布局生成，EPS/TIFF 由 poppler/Pillow 生成，运行时只需这些标准工具。

## SVG 图层约定

- `<g id="compartments">`：区室背景带与标签。
- `<g id="edges">`：相互作用线 + 边标注。
- `<g id="nodes">`：实体形状。
- `<g id="labels">`：实体文字（`<text>`，可直接改标签）。
- `<g id="legend">`：图例。
- 根 `font-family` 可整体替换字体；文字不做描边（outline），保证可编辑。

## 导出检查（export_figure.py）

- PDF：`pdffonts` 检查字体嵌入。
- PNG/TIFF：像素宽 ≥ 目标物理宽度 × DPI（默认 174 mm × 600 dpi）。
- 色彩空间：rgb 或 cmyk。

## 源文件可改可重导出

「改一个标签并重新导出」= 编辑 `entities[*].label` 后重跑：

```bash
python3 scripts/run_pipeline.py --spec spec.json --outdir outputs/
```

输出确定性可复现；`source.verbatim` 保留原文，便于追溯改动。
