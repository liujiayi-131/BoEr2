# 数据图表生成（chart generation）

从表格、统计结果或实验记录出发，按图型要求生成柱状图、折线图、散点图、箱线图、热图或多面板组合图，保证数据到图元的映射可解释。

## 图型与数据要求（`assets/chart-schema.json`）

| 图型 | 关键字段 | 图元映射 |
|-|-|-|
| bar | x.values（类别）+ series[].y + 可选 yerr | 柱高=数值，柱位置=类别，误差线=不确定度 |
| line | x.values + series[].y + marker | 点位置=(x,y)，线连接同系列 |
| scatter | series[].x + series[].y | 每点=(x,y) |
| box | series[].y = 一组观测值 | 箱=四分位、须=中位、线=极值 |
| heatmap | matrix + row/col_labels | 色阶=数值，行列=分组 |
| multi_panel | panels[]（每个为单图规格） | 子图网格，共享轴可设 |

## 数据到图元的可解释映射

- 每个系列显式写 `color`（柱/线/点颜色）+ `marker`（散点/折线形状）+ `linestyle`，颜色同图内唯一——图例与系列一一对应。
- 柱高/点位置/色阶由数值直接决定，不改数值、不放大缩小、不偏移。
- 数值、单位、量级、坐标轴范围与源数据一致；空值/缺失单独处理（见异常处理）。

## 生成方式

`scripts/render_chart.py --spec S.json --out figure.svg --png figure.png`：matplotlib 出图，`svg.fonttype='none'` 保证文字是可编辑 `<text>`；CJK 字体自动选用（Noto Sans CJK 等），避免中文方框。
