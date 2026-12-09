# 异常处理

按「识别 → 定位 → 降级」处理，任何失败都在 `result.json` 的 `status`/`uncertainty`/`change_log` 说明，不虚构软件状态或科学数据。

| 异常 | 处理 |
|-|-|
| 输入材料缺方向/证据 | 标 `direction=unknown` 或 `evidence=speculative`，写入 `uncertainty`；不擅定方向 |
| 实体名歧义（同名基因与蛋白） | 用 `entity_type`/`species`/`entity_id` 消歧；无法判定时保留两种解读并写 `uncertainty` |
| 同名异义 / 异名同义 | validate 报硬错；合并实体或加消歧字段后重跑 |
| 关系引用不存在的实体/区室 | validate 报硬错，退出非零 |
| 字体/图元缺失 | matplotlib 自动回退 CJK 字体；若仍缺字，在 `uncertainty` 说明并保留文本 |
| 导出工具缺失（pdftocairo/pdffonts/Pillow） | 单项格式跳过并记录到 export_report，已有格式不受影响 |
| 图面元素过多不可读 | 精简/拆分多面板，或提高 canvas 高度；在 `change_log` 记录 |
| 渲染脚本硬错 | run_pipeline 退出非零并打印 stderr 尾部，便于定位 |

## 状态约定（result.json）

- `status`：success / partial / failed。
- `sources`：关键元素的来源定位列表。
- `uncertainty`：无法判定/待确认的项。
- `change_log`：相对输入的改动与原因。

partial 结果必须写明局限；失败结果必须写明失败点，不假装成功。
