# 生物实体与命名规范

目标：让图中每个实体可回溯到权威命名，避免「同名异义」和「异名同义」导致的错画。

## 实体类型（entity_type）

| 类型 | 含义 | 常见书写约定 |
|-|-|-|
| gene | 基因 | 人类：斜体大写（*TP53*）；小鼠：斜体首字母大写（*Trp53*） |
| protein | 蛋白 | 人类：正体大写或 p53（p53/TP53）；小鼠：正体大写（TRP53） |
| complex | 复合物 | 名称 + 组成，如「RAS–GTP complex」 |
| family | 家族 | 家族名 + 成员列表，如「MAPK family: MAPK1/3/6」 |
| compound | 小分子/化合物 | 规范化学名或常用缩写 |
| cell_type | 细胞类型 | 用规范细胞名 |
| compartment | 亚细胞区室 | 用规范区室名 |
| process | 过程/事件 | 明确时间与条件 |

## 基因 vs 蛋白

同一符号常既指基因又指蛋白（如 TP53）。必须用 `entity_type` 区分，并在图中用**斜体/正体**或**后缀**区分：

- 基因：*TP53*（斜体，HUGO 符号）；蛋白：p53 或 TP53（正体）。
- 物种前缀：`hTP53`（人）、`mTrp53`（鼠）在跨物种图里必须写，或依赖 `species` 字段。
- 图面写不清时，在 `label` 用明确形式（如「p53 protein」「*TP53* gene」），并把判定写进 `source`。

## 同义名、旧名、别名

- `aliases` 记录同义名与旧名（如 p53 的别名 TP53、cellular tumor antigen p53）。
- 图中只用**规范名** `label`；旧名放 `aliases`，不在图面单独画一个节点。
- 若材料只给旧名，先归一为规范名，再在 `source.verbatim` 保留原文。

## 复合物与家族成员

- 复合物：`entity_type=complex`，`members` 列出组成实体 id；画成一个节点并注明组成。
- 家族：`entity_type=family`，`members` 列出成员；家族名画一个节点，成员关系用 `contains`/`part_of` 边表达。
- 不把家族成员平铺成互相无关的节点，也不把复合物画成多个节点。

## 实体 ID 与来源标注

- `entity_id`：权威标识（UniProt、GeneID、ChEBI、Cell Ontology 等），有则填。
- `source.ref` + `source.verbatim`：回溯到材料的具体位置与原文。
- 找不到权威 ID 时，用 `source.ref` 定位材料，并在 `uncertainty` 说明。

## 同名异义 / 异名同义（校验脚本硬错）

- **同名异义**：两个实体 `label` 相同但 canonical id 不同 → 硬错，需用 `entity_id`/`species`/`entity_type` 消歧。
- **异名同义**：一个 `alias` 被映射到多个实体 → 硬错，需合并为一个实体并把另一个名并入 `aliases`。
