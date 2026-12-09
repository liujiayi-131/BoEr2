# 步骤顺序表达

目标：把工艺/实验描述转成**带编号的流程图**，明确主序列、并行支路、循环回流与终止条件，编号与正文逐条对照。

## 实体类型与图形

| 类型 | 图形 | 说明 |
|-|-|-|
| start | 圆 | 开始 |
| end | 圆 | 结束/终止 |
| step | 圆角矩形 | 步骤，带 `step_number` |
| decision | 菱形 | 判定/分支点 |
| milestone | 六边形 | 里程碑（阶段完成标志） |
| input/output | 平行四边形 | 输入/输出物料或数据 |
| apparatus | 矩形 | 装置/部件 |
| deliverable | 圆角矩形 | 交付物 |

## 编号规则（编号与正文逐条对照）

- 每个 `step` 必填 `step_number`（1、2、3…；并行支路用 2a/2b）。
- 渲染自动在标签前加「编号. 」，如「1. 前驱体配制」。
- `source.ref + verbatim` 记录该步骤对应正文位置与原文，保证可逐条核对。
- `validate` 检测**重复编号**（硬错）与**缺编号的 step**（告警）。

## 关系类型与流向

| 输入描述 | type | 线型/样式 | 边标注 |
|-|-|-|-|
| 然后、接着、随后 | sequence | 实线箭头 → | （空） |
| 若…则、否则、判定 | branch | 实线箭头 → | 是/否（label 必填） |
| 并行、同时 | join | 实线箭头 → | （可选） |
| 循环、重复、返回 | loop | 虚线箭头（红色）⤳ | 循环 |
| 结束、终止、停机 | terminate | 实线箭头 → 到 end | （空） |
| 依赖、需先完成 | dependency | 虚线箭头（棕色）⤳ | （可选） |
| 物料/能量/信息流 | material_flow | 实线箭头（绿色）→ | （可选） |

## 主序列 / 并行 / 循环 / 终止

- **主序列**：sequence 链，编号递增，从左到右。
- **并行支路**：decision 分出多条 branch（是/否），或 join 汇合；并行支路用编号后缀（2a/2b）区分。
- **循环回流**：loop 边从下游指回上游，`direction=backward`，虚线红色，标「循环」；须注明循环终止条件（写进 `uncertainty` 或节点标签）。
- **终止条件**：必须有 end 实体，且到 end 的边用 `terminate`。

## 判定规则

1. 材料写「如果…否则」→ decision + 两条 branch（label=是/否）。
2. 材料写「重复/直到…」→ loop 边，终止条件写入 uncertainty 或 decision 标签。
3. 材料未给顺序 → 不臆造 sequence，标 `uncertainty`。
4. 每个元素写 `source.ref/verbatim`，无法判定不虚构。
