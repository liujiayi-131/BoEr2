# 数据编码与图例标注

目标：把核心结果映射到**颜色、长度、面积、亮度**等视觉通道，图例、色阶、单位与原始数据一一对应，并照顾色觉差异与灰度打印。

## 视觉通道

| channel | 视觉映射 | 适用 |
|-|-|-|
| color | 填充色沿连续色阶（viridis 等）变化 | 连续数值（表达量、浓度） |
| brightness | 填充明度（灰阶）变化 | 需灰度打印的连续数值 |
| length | 柱高随值变化（底部基线对齐） | 条形图（计数、表达量） |
| area | 图形面积随值变化 | 圆/气泡（计数、丰度） |

每个编码实体自动在图上标注**数值 + 单位**（如「8.4 FPKM」「72 count」），使色阶/柱高与实际数据可逐项核对。

## data_encoding 声明（每条一个字段）

```json
{"channel": "color", "field": "VEGF_expression", "unit": "FPKM",
 "palette": "viridis", "min": 0, "max": 10,
 "colorblind_safe": true, "grayscale_safe": true}
```

实体通过 `encoding: {field, value}` 引用；渲染器据此给实体上色/缩放，并在图底绘制色阶（colorbar）或大小参考。

## 色觉差异与灰度打印

- 连续色：默认 `viridis`（感知均匀、灰度打印可读）；避免红绿 `jet`。
- 分类型（图例 category）：用 Okabe-Ito 8 色（色盲安全）：#0072B2 蓝、#D55E00 橙、#009E73 绿、#CC79A7 粉、#E69F00 黄、#56B4E9 天蓝、#F0E442 亮黄、#000000 黑。
- `brightness` 通道天然灰度安全。
- 每个 data_encoding 声明 `colorblind_safe`/`grayscale_safe`。

## 图例 / 色阶 / 单位一致

- color/brightness：横向色阶条 + 最小/最大刻度 + `field (unit)`。
- length/area：小/中/大三个参考图形 + `field (unit)`。
- 图例与图面用同一套映射函数，改数值后重跑即一致。
- `validate` 检查：entity 的 encoding.field 必须在 data_encoding 中声明，且 min<max。

## 比例尺（scale_bar）

显微/组织/尺度类图形摘要可用 `scale_bar: {value, unit, px}` 在图上标注比例尺（如「10 µm」）。有尺度信息才加，无尺度信息不强加。

## 判定规则

- 一个视觉通道只编码一个数据字段；不把两个不同单位混进同一色阶。
- 材料缺 min/max → 用数据的实际范围，写入 `source`。
- 数值找不到来源 → 不编码，写 `uncertainty`。
