# 叙事顺序（narrative order）

在"问题—方法—结果—结论"主骨架上安排取舍与铺垫，形成有**起承转合**的讲述路径，而不是按论文目录（摘要—引言—方法—结果—讨论）逐节搬运。

## 主骨架与起承转合

| 段 | 主骨架 | 该页回答 | 叙事功能 |
|-|-|-|-|
| 起 | 问题/动机 | 为什么重要 | 抓住注意力、点题 |
| 承 | 缺口+方法 | 缺什么、怎么做 | 铺垫、给上下文 |
| 转 | 结果+对比 | 得到什么、比谁强 | 核心证据、转折点 |
| 合 | 结论+限制 | 意义与边界 | 收束、给可带走的一句 |

"转"是重点：结果的转折点（相对基线的提升、反直觉的发现、对假设的修正）要单独立页强调，不能让听众在细节里找不到高潮。

## 取舍与铺垫规则

1. **铺垫服务于转折**：背景与方法的每一页都为目标页（核心结果/创新点）铺垫；砍掉不铺垫任何目标页的内容。
2. **主线先行，细节备用**：主线上只放支撑结论的最小证据；方法参数、补充数据、对照细节压进备注或备用页（`qa_prep.md`）。
3. **一个转折点一页**：多个结果按"由总体到细节"或"由弱到强"排，最强的结果放最前或最后（据目标：`novelty` 最前，`progress-risk` 按时间序）。
4. **不按论文目录**：论文的 Discussion 里的限制要前置到结果页旁或结论页，不放最后孤零零一页；Methods 的细节不进主线。

## 页序模板（由 goal+audience 驱动）

默认：`title → motivation → gap → method → result(1..N) → comparison → limitation → conclusion`。

| goal | 页序调整 |
|-|-|
| `novelty` | 创新点/对比页前置（result→comparison 提前），背景压缩 |
| `correctness` | method 页加重（验证设计、可复现），result 强调验证 |
| `progress-risk` | 按时间序排 result，limitation/风险页加重 |
| `funding` | motivation 加重（价值），result 放代表性强页 + 路线页 |
| `teaching` | 背景/概念页增加，result 从简 |

页与页之间必须有 `transition`（见 `speaker-notes.md`），形成连续的讲述路径，不允许前后跳线。

## 写入 outline

`outline.narrative` 含 `research_question`、`gap`、`method_core`、`key_results`（按页序排序）、`conclusion`、`limitations`；并标注 `turning_point`（哪一页是转折/高潮）。每页 `role` 对应主骨架段。
