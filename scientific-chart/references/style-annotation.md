# 样式调整与标注校验（style & annotation）

按目标期刊/模板调整字号、线宽、配色、图例位置、面板布局与留白，并检查轴标签、单位、刻度、图例、误差线、显著性、样本量。

## 样式规则化（可复用配置）

- 画布尺寸（`canvas.width_mm/height_mm`）、DPI、色彩空间、透明背景写在 `export`，不在代码里硬编码。
- 系列配色/标记形状/线型写在每个 series（`color/marker/linestyle`），同一图内唯一。
- 图例位置/显隐写在 `legend`，去边框（`frameon=False`）。
- 去掉上/右边框（顶/右脊线），留白由 `tight_layout` 统一。

## 标注校验清单（`validate_chart.py` 自动 + 人工/LLM 复核）

| 项 | 检查 |
|-|-|
| 轴标签与单位 | x.unit、y_axis.unit 存在且量级正确（K/%、μM 等） |
| 图例与系列 | 颜色唯一、label 与系列一一对应 |
| 误差线含义 | annotation.error_bars 写明 SD/SE/CI |
| 样本量 | annotation.sample_size 写明（n=…） |
| 显著性 | `significance[]` 每项 {series, x_index, label, note}，渲染括号+符号，validate 校验 series 存在、label 齐备 |
| 图注 | `caption` 存在且与 n/误差线/检验一致 |
| 命名 | `naming` 声明 organism/gene_convention 等，entities 与源材料一致，不拼错 |
| 遮挡 | 渲染 PNG 后目视抽查图例/标签/误差线/显著性括号不遮挡数据 |
| 数值标签 | 柱状图默认在图元上标注「数值 单位」（`value_labels`，默认 true），使柱高与源数据可逐项核对 |

## 中文与字体

- `render_chart.py` 自动选 CJK 字体（Noto Sans CJK JP 等），缺字时告警不静默方框。
- SVG 文字是可编辑 `<text>`，字体可替换；导出 PDF 后 `pdffonts` 查嵌入。
