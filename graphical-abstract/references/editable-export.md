# 可编辑源文件与导出规范

目标：输出分层、命名清楚、文字可编辑的源文件，按规定格式与分辨率导出，处理字体嵌入、画布尺寸与印刷要求。

## 格式与做法

| 格式 | 用途 | 做法 |
|-|-|-|
| SVG | 可编辑源 | render_abstract 手写分层 SVG（`<g id="panels/edges/nodes/labels/legend/data-legend">` + `<text>`） |
| PDF | 矢量投稿 | matplotlib 同一布局直出（字体嵌入/子集） |
| PNG | 预览/位图 | matplotlib 按目标物理宽度×DPI 直出 |
| TIFF | 印刷/期刊 | PNG → Pillow 存 TIFF，LZW 压缩，写 DPI，可转 CMYK |
| EPS | 老刊投稿 | PDF → pdftocairo -eps |

**不依赖 cairosvg/Inkscape**：PDF/PNG 由 matplotlib 生成，EPS/TIFF 由 poppler/Pillow 生成。

## SVG 图层约定

- `<g id="panels">`：面板框 + 角色徽标 + 标题 + 要点。
- `<g id="edges">`：关系箭头。
- `<g id="nodes">`：实体形状（含数据编码后的填充/尺寸）。
- `<g id="labels">`：实体文字（`<text>`，可直接改）。
- `<g id="legend">`：分类图例。
- `<g id="data-legend">`：色阶 + 大小参考 + 单位。
- 根 `font-family` 可整体替换；文字不做描边，保证可编辑。

## 导出检查（export_figure.py）

- PDF：`pdffonts` 检查字体嵌入（防中文变方框）。
- PNG/TIFF：像素宽 ≥ 目标物理宽度 × DPI（默认 174 mm × 600 dpi）。
- 色彩空间：rgb 或 cmyk；投稿/印刷按期刊要求。

## 可改可重导出

「改一个要点或数值并重新导出」= 编辑 `panels[*].keypoint` 或 `entities[*].encoding.value` 后重跑：

```bash
python3 scripts/run_pipeline.py --spec spec.json --outdir outputs/
```

输出确定性可复现；`source.verbatim` 保留原文便于追溯改动。
