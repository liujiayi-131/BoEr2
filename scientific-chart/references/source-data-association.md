# 源数据关联（source-data association）

建立图元与源数据字段、行号的对应关系，支持从图回溯到数据、从数据定位到图元，便于复核与返修。

## 关联方式

每个系列（一个图元集合：一组柱/一条线/一组点/一个箱）带 `data_ref`：
```json
{"field": "conversion_new", "rows": [1,2,3], "table": "Table 2", "unit": "%"}
```
- `field`：源数据字段/列名；
- `rows`：源数据行号；
- `table`：表/文件定位；
- `unit`：数值单位。

x 轴也带 `source`（字段+表）。

## 双向可回溯

- **图→数据**：`render_chart.py` 输出 `data_mapping.json`，把每个系列的 color/marker/values/yerr/data_ref 列在一起；看到图里一根柱，就能按系列 color 找到它来自哪个字段哪几行。
- **数据→图元**：数据字段/行号变化 → 改 spec 的 series[].y/data_ref → 重跑 render_chart → 对应柱/点/线同步更新。
- 复核时逐系列核对：图面数值 == data_mapping.values == 源表 field 在 rows 行的值。

## 校验（`validate_chart.py` 自动执行）

- 每个系列必须有 `data_ref.field` 或 rows/table，否则告警"不可回溯"；
- series 的 y 长度与 x.values 长度一致（bar/line），防错位；
- 颜色唯一，防图例与系列错配。

## 返修

改数据 → 改 spec → 重跑，不需要手工改图元；映射报告与源表逐项对照，返修有据可查。
