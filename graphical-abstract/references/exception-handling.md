# 异常处理

按「识别 → 定位 → 降级」处理；失败在 `result.json` 的 `status`/`uncertainty`/`change_log` 说明，不虚构软件状态或科学数据。

| 异常 | 处理 |
|-|-|
| 材料缺关键数值 | 不编码该值，写 `uncertainty`；结果面板告警 |
| 数值找不到来源 | 不臆造，写 `uncertainty` |
| 实体歧义/层级错位 | 用 `entity_type` 区分分子/细胞/材料/器件/样本；标 uncertainty |
| 面板缺 keypoint / 图注分工 | validate 告警，补 `on_figure`/`caption_only` |
| encoding.field 未在 data_encoding 声明 | validate 硬错 |
| min>=max / 缺 unit | validate 硬错 |
| 文字溢出画布 / 元素过大 | 缩小面积缩放系数或增画布，记 change_log |
| 字体缺失（中文变方框） | matplotlib 自动回退 CJK 字体；PDF 用 pdffonts 检查嵌入 |
| 导出工具缺失（pdftocairo/pdffonts/Pillow） | 单项格式跳过并记录到 export_report |
| 渲染脚本硬错 | run_pipeline 退出非零并打印 stderr 尾部 |

## 状态约定（result.json）

- `status`：success / partial / failed。
- `sources`：关键元素来源定位列表。
- `uncertainty`：缺数值、歧义、来源缺失等无法判定项。
- `change_log`：相对输入的改动与原因。

partial 必须写明局限；failed 必须写明失败点，不假装成功。
