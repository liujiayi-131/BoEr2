# 科学实体与关系抽取（entity-relation extraction）

从文字描述、数据表或草图中识别实体、属性、相互作用类型与方向，形成可核对的**实体—关系清单**。这一步决定图是否正确，也是布局与校验的依据。

## 产出物：实体—关系清单（JSON）

结构见 `assets/entity-relation-schema.json`：
- `entities[]`：id、label（与材料一致）、type、attributes、category、color/shape、source（ref+verbatim）。
- `relations[]`：id、from、to、type、direction、label、source。

## 抽取规则

1. **实体**：一个科学对象一个实体（基因/蛋白/复合物/化合物/过程/状态/组织等）；label 用材料原文用名，不自行改名、不翻译丢失。
2. **属性**：物种、浓度、时间点、单位等只写材料中出现的值，不臆造（"actual source data for charts"）。
3. **关系类型**：activation/inhibition/binding/conversion/transport/regulates/contains/part_of/generic，从原文动词判定：
   - "activates/upregulates/promotes/induces" → activation
   - "inhibits/represses/suppresses/blocks" → inhibition
   - "binds/interacts/associates" → binding
   - "is converted to/produces/catalyzes" → conversion
   - "translocates/transports" → transport
   - 不确定 → generic，`uncertainty` 记录，不得猜成激活/抑制。
4. **方向**：from→to 即方向；"A 抑制 B" 是 A→B（inhibition），不要画成 B→A；双向写 bidirectional。
5. **可核对**：每个实体/关系必须有 `source.ref`（Fig.x/p.y 或 Table）与逐字 `verbatim`。没有来源依据的元素不画，或标"作者推断"并进 uncertainty。

## 抽取后必做校验

`scripts/validate_diagram.py --spec S.json`：
- 结构：id 唯一、关系 from/to 指向存在的实体；
- 可回溯：每个实体/关系有 source.ref；
- 图例-数据：每个实体 category 有图例项、颜色唯一、与 data.categories 一一对应。

校验不通过不渲染；硬错误（id 缺失/引用不存在）必须修，软问题（缺 source 等）记 issues 并说明。
