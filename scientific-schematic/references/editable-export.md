# 可编辑源文件与导出适配（editable source & export）

输出分层源文件、可编辑文字与可替换字体，覆盖 PDF/EPS/SVG/TIFF/PNG 导出与期刊参数检查。可编辑性决定图能否被继续维护，导出合规决定图能否投出去。

## 源文件（真正可编辑）

- **SVG 是主源文件**：`render_schematic.py` 生成分层 SVG（`<g id="edges/nodes/labels/legend">`），文字是 `<text>` 元素（可选中、可替换），`font-family` 写在根 `<svg>` 上（改一处即可换字体）。
- **实体—关系 JSON 是数据源**：改 label/关系/图例颜色后重新 `render_schematic.py` 即可同步重绘，不整图重画（source-preserving edit）。

## 导出链（`export_figure.py`）

| 格式 | 用途 | 做法 |
|-|-|-|
| SVG | 可编辑源 | render_schematic 手写分层 SVG（`<g>` + `<text>`） |
| PDF | 矢量投稿 | matplotlib 同一布局直出（字体嵌入/子集） |
| PNG | 预览/位图 | matplotlib 按目标物理宽度×DPI 直出 |
| TIFF | 印刷/期刊 | PNG → Pillow 存 TIFF，LZW 压缩，写 DPI，可转 CMYK |
| EPS | 老刊投稿 | PDF → pdftocairo -eps |

**不依赖 cairosvg/Inkscape**：PDF/PNG 由 matplotlib 从同一布局生成，EPS/TIFF 由 poppler/Pillow 生成，运行时只需这些标准工具。

## 期刊参数检查（自动记录到 export_report.json）

- **尺寸**：目标物理宽度 mm（单栏~89、1.5 栏~120、双栏~174）→ 像素宽 = mm/25.4×DPI。
- **分辨率**：PNG/TIFF 像素宽 ≥ 目标（默认 600dpi 线稿，300dpi 位图）。
- **字体**：PDF 用 `pdffonts` 查嵌入状态，未嵌入字体告警。
- **色彩空间**：RGB 默认；需 CMYK 时 TIFF 转 CMYK。
- **格式**：按 `--formats` 产出，失败单项记录错误不整体崩。

## 可编辑性自查

- 打开 SVG：文字可选、图层可分、字体可换；
- 改 JSON 一个 label 或颜色 → 重跑 → SVG/PDF/PNG 同步更新，且图例-数据仍一致。
