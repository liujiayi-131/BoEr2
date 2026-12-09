# 结构关系与层级表达（structure & hierarchy）

处理包含、并列、上下游、因果、时序等关系的图形语法，保证层级深度、箭头方向与分组边界正确。结构画错比画得难看更致命。

## 关系类型 → 图形语法

| 关系类型 | 箭头/端符 | 语义 |
|-|-|-|
| activation / converts / transports / regulates | 实线箭头 → | 正向/促进/转化 |
| inhibition | 实线 + T 形端 ⊣ | 抑制/阻断 |
| binding | 实线 + 圆点端 ● | 结合/相互作用 |
| contains / part_of | 空心菱形端 ◇ | 包含/组成 |
| generic | 实线（无箭头或普通箭头） | 关系未定 |

`render_schematic.py` 的 marker defs 已内置 arrow/bar/dot/diamond 四种端符，按关系 type 自动选用。

## 层级与分组

- 上下游按拓扑分层（`render_schematic.py` 的 `assign_layers`：无入边者为根，最长路径定层），保证"上游在左、下游在右"。
- **包含 vs 并列**：part_of/contains 用容器关系（子元素画在父元素内或用菱形端），并列用同层并排——不要用并列箭头表达包含。
- **因果 vs 时序**：因果用箭头（有方向），时序用从左到右的顺序排列（可不带箭头，或 generic 箭头+序号标注）。
- 分组边界：同一 category 的实体用同色/同形，组间留白分开，不混排。

## 校验

- 关系 type 与端符一致（activation 不得画 T 形）。
- 方向 from→to 与原文一致（上下游不颠倒）。
- 生成后人工/LLM 回读 SVG：箭头方向、端符类型、层级分组与实体—关系清单逐条对照。
