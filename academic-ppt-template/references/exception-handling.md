# 异常处理（exception handling）

原则：**任何一步失败都要保存已完成的产物与中间 JSON，写清失败点，绝不返回空 result.json，绝不编造状态或数据。**

## 常见异常与处置

| 异常 | 处置 |
|-|-|
| PDF 加密 | 报告"PDF 加密无法解析"；若可获取解密版则换源，否则用可提取部分，`status=partial` |
| PDF 损坏/无法打开 | 记录错误；改用 `task.md`/`case.json` 指定的其他材料 |
| 图/表无法提取（扫描件/图片 PDF） | 用渲染页截图 + 原文图注；`uncertainty` 注明"图表为图片，未做像素级提取" |
| 公式为图片 | 引用编号与文字说明，不 OCR 数学；`uncertainty` 注明 |
| 模板不是 pptx / 打不开 | 报告实际格式；若是其他可编辑格式（odp/docx）记录并尝试，否则 `status=failed` |
| 模板占位符不足 | 复用同母版版式或加文本框但保留母版背景，记 `change_log` |
| 字体缺失 | `font-discovery` 找替代并记录替换关系 |
| 页数超限 | 合并/删除次要页，保留主结论页 |
| python-pptx 缺失 | `pip install python-pptx`；无法安装则报告依赖缺失，`status=failed` |
| 渲染工具缺失（无 soffice） | 跳过渲染，保留源 PPTX，`uncertainty` 注明"未渲染预览" |
| 输出目录不可写 | 报错并停止，不静默换目录 |

## 状态语义

- `success`：可编辑源文件 + 真实渲染预览 + result.json 均完整且可复核。
- `partial`：产物不完整或某环节失败，但已交付可用部分并写清局限。
- `failed`：无法产出可编辑源文件或 result.json 无法成立；仍要写 result.json 说明失败原因。

## 一致性要求

- `status` 与产物实际存在情况一致：说 success 但缺 PDF，属于虚构状态。
- `uncertainty` 逐条列出：未 OCR、证据缺失、字体替换、渲染未做、数值存疑等。
- `change_log` 逐条列出对模板/数值/版式的每次改动。
- 不把"找不到"写成"不存在"；不依据错误的领域标签补造数据。
