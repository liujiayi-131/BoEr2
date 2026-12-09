# 导出渲染与可编辑性质检（rendering QA）

目标：导出 PDF 或换机打开后，字体、图形、项目符号不崩坏；源文件仍可逐页编辑。

## 渲染管线

1. `soffice --headless --convert-to pdf --outdir <outdir> <file>.pptx`
2. `pdftoppm -png -r 120 <file>.pdf <outdir>/slide` → `slide-01.png …`
3. `pdftotext -layout <file>.pdf <file>.txt` 回读文本。

## 质检项

| 检查 | 方法 | 通过标准 |
|-|-|-|
| 页数一致 | PDF 页数 == PPTX 页数 | 一致 |
| 无整页空白 | 每页 pdftotext 有文本，或确有图片页 | 非空 |
| 字体不缺字 | 页面文本含中文/公式/特殊符号时，渲染后不缺字形（不出现 □/乱码） | 无缺字 |
| 图形渲染 | 逐页 PNG 目视抽查（用 read_image 或渲染工具） | 图未溢出、未变形 |
| 项目符号 | pdftotext 回读要点仍为多条 | 未合并成一段 |
| 可编辑性 | 重新用 python-pptx 打开源 PPTX，逐页读占位符/文本 | 可逐页编辑 |

## 字体策略

1. 优先用模板声明的字体。
2. 字体缺失：用 `font-discovery` 列出可用字体，选同族替代并记录替换关系（`change_log`）。
3. 中英混排：英文数字用模板字体，中文用系统中文字体；避免只有英文体的字体渲染中文。
4. 若某字体无法确认可用，退到系统通用字体（如 Arial/Calibri/思源黑体），并记录。

## 失败处理

- 渲染失败≠任务失败：保留源 PPTX，把渲染错误写进 result.json 的 `uncertainty`，`status` 可仍为 success（源文件可编辑）或 partial。
- 若只缺个别字体导致缺字，记录替换后重渲；仍缺则标注"某字体缺失，某字符未渲染"。

## 产物清单

- `<case_id>_slides.pptx`（可编辑源）
- `<case_id>_slides.pdf`（渲染）
- `<outdir>/slide-01.png …`（逐页预览）
- `<case_id>_slides.txt`（渲染后文本回读，用于核对）
