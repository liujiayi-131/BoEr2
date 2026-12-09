# 异常处理（exception handling）

数据缺列、空值、量级异常、标签过长、字体缺失、导出失败、标注遮挡等，识别并合理处置，不编造状态或数据。

| 情形 | 处置 |
|-|-|
| 数据缺列/缺字段 | validate 报 missing data_ref/y；先补字段再渲染，不臆造数值 |
| 空值/缺失 | 该点不画或标缺失；不能当 0 画进柱高，uncertainty 记录 |
| 量级异常（单位/数量级） | 核对源表单位，改 y_axis.unit 或数据，不改数值硬画 |
| 系列 y 长度 ≠ x 长度 | hard error，先对齐行列再渲染 |
| 标签过长 | 缩短/旋转刻度标签，或换行；不缩到不可读 |
| 字体缺失/中文方框 | 自动选 CJK 字体；仍缺则 uncertainty 记录，换字体重导出 |
| 颜色重复（图例错配） | validate 报 duplicate colors，改配色 |
| 导出工具缺失（pdftocairo/pdffonts/Pillow） | 单项格式跳过并记录，已有格式不受影响 |
| SVG→PDF 字体未嵌入 | pdffonts 检出未嵌入 → 换字体或后端，重查 |
| 渲染/导出崩溃 | 保留已产出部分，status=partial，change_log 记录失败步骤 |

## 状态与记录

- `result.json`：`status`（success/partial/failed）、`sources`、`uncertainty[]`、`change_log[]`，与产物一致。
- 任何"无法判断"单独写进 uncertainty，不冒充确定结论。
- 不编造科学数据、不编造工具输出、不编造评测成绩。
