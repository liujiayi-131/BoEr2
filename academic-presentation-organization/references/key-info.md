# 重点信息与证据强度（key info）

确定每页**唯一主张**、支撑证据与图形表达，把一段文字压缩成**一句可讲的结论**，并标注该结论的**证据强度**。这是"页级主张"与"可核验"的落点。

## 每页唯一主张

- 每页一个主张（`claim` 一句话），标题是主张句不是章节名；页面所有要点、图、表都服务这一句。
- 一段文字 → 一句结论的压缩规则：保留"什么条件下、什么方法、得到什么数/结论"；删背景、删过程、删修饰。
- 一个主张撑不起一页就并入相邻页；两个主张挤一页就拆页或删一个。

## 证据强度标注（evidence strength）

每页结论标一个强度，**结论表述的强度不得超过证据强度**：

| strength | 含义 | 判定 | 结论写法 |
|-|-|-|-|
| `strong` | 实验直接证据、可复现、有对照 | 实验数据 + 对照 + 统计量 | 可直接断言 |
| `moderate` | 计算/部分证据/单一数据集 | 模型或 n 较小 | 加限定（"在本数据上""模型显示"） |
| `weak` | 相关/趋势/单点 | 相关性、无对照 | "提示""可能与……相关" |
| `speculative` | 作者推测/假设 | "may/suggest/possibly" | "作者推测""待验证" |

标注写入 `slides[].evidence_strength`；生成后核验：页面用词强度与标注一致（例如 `weak` 证据不得写"证明"，`speculative` 不得写"表明"）。

## 支撑证据与图形表达

- 每页 `evidence[]` 至少一条，含 `ref/location/verbatim/unit/conditions`（见 `evidence-mapping.md`）。
- **图形表达**：有数据表可重绘（`redraw_chart.py`），位图引用原图，示意图仅作概念说明——见 `figure-insertion.md`。
- 主张、证据、图形三者对齐：页面那句话说的数，就是图里那个数，编号对得上。

## 结论强度与目标联动

- 结论强度受 `goal.conclusion_strength` 与 `evidence_strength` 双重约束，取更保守者。
- `novelty/correctness` 目标可写强结论，但必须并置 `limitation` 页；`progress-risk/teaching` 用中强度，风险/未知与结论并置。

## 写入 outline

每页：`title`（主张句）、`claim`（一句结论）、`evidence_strength`（strong/moderate/weak/speculative）、`bullets`（≤5 条）、`evidence[]`、`figures/tables`。
