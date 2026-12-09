# 异常处理

按「识别 → 定位 → 降级」处理；失败在 `result.json` 的 `status`/`uncertainty`/`change_log` 说明，不虚构软件状态或科学数据。

| 异常 | 处理 |
|-|-|
| 步骤编号缺失/重复 | validate 告警/硬错；补编号或改后缀后重跑 |
| 工艺描述顺序歧义 | 不臆造 sequence，标 `uncertainty` |
| 分支缺条件 | branch 边 `label`（是/否）必填；缺失告警 |
| 循环缺终止条件 | loop 边标「循环」，终止条件写入 uncertainty/decision 标签 |
| 阶段目标/方法缺失 | 泳道字段留空，写入 uncertainty |
| 里程碑引用不存在的实体 | validate 硬错 |
| 字体缺失（中文变方框） | matplotlib 自动回退 CJK 字体；PDF 用 pdffonts 检查嵌入 |
| 导出工具缺失（pdftocairo/pdffonts/Pillow） | 单项格式跳过并记录到 export_report |
| 画布溢出/元素过多 | 精简或增画布高度，在 change_log 记录 |
| 渲染脚本硬错 | run_pipeline 退出非零并打印 stderr 尾部 |

## 状态约定（result.json）

- `status`：success / partial / failed。
- `sources`：关键元素来源定位列表。
- `uncertainty`：顺序缺失、歧义、循环终止条件等无法判定项。
- `change_log`：相对输入的改动与原因。

partial 必须写明局限；failed 必须写明失败点，不假装成功。
