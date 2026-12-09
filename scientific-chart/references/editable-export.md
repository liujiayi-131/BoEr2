# 可编辑源文件与导出适配（editable source & export）

输出符合投稿要求的可编辑矢量文件或演示文稿，控制分辨率、色彩空间、字体嵌入与透明背景等导出参数。

## 源文件（真正可编辑）

- **SVG 是主源文件**：`render_chart.py` 以 `svg.fonttype='none'` 输出，文字是 `<text>` 元素（可选中、可替换）。
- **图表 spec JSON 是数据源**：改数值/颜色/标记/单位后重跑 `render_chart.py` 即同步重绘，不手改图元（source-preserving edit）。

## 导出链（复用 `export_figure.py`）

| 格式 | 用途 | 做法 |
|-|-|-|
| SVG | 可编辑源 | render_chart 直接产出 |
| PNG | 预览/位图 | render_chart 按 DPI 直出（或用 export_figure 从 SVG 出） |
| PDF | 矢量投稿 | cairosvg svg2pdf（字体嵌入/子集） |
| TIFF | 印刷/期刊 | PNG → Pillow 存 TIFF，LZW，可转 CMYK |
| EPS | 老刊投稿 | PDF → pdftocairo -eps |

## 期刊参数检查（自动记录到 export_report.json）

- **尺寸**：目标物理宽度 mm → 像素宽 = mm/25.4×DPI。
- **分辨率**：PNG/TIFF 像素宽 ≥ 目标（线稿 600dpi、位图 300dpi）。
- **字体**：PDF 用 `pdffonts` 查嵌入，未嵌入告警。
- **色彩空间**：RGB 默认；需 CMYK 时 TIFF 转 CMYK。
- **透明背景**：`export.transparent` 控制（png/svg），期刊一般要白底。

## 可编辑性自查

- 打开 SVG：文字可选、字体可换；
- 改 spec 一个数值/颜色 → 重跑 → SVG/PDF/PNG 同步更新，data_mapping 仍与源表一致。
