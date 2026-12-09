# 异常处理（exception handling）

来源缺失、描述矛盾、数据与图例不符、字体缺失、导出失败时，识别并合理处置，不编造状态或数据。

| 情形 | 处置 |
|-|-|
| 来源缺图/缺文字描述 | 只画有依据的实体/关系；无依据元素删除或标"作者推断"并记 uncertainty |
| 描述矛盾（一处激活一处抑制） | 不臆断，取更具体/更晚的原文为准，uncertainty 记录冲突与选择 |
| 数据表与图例类别不一致 | validate_diagram 报 issues，修正 data.categories 或 legend 后重绘 |
| 实体无 source.ref | validate 告警；补定位或删除该实体 |
| 关系 from/to 指向不存在实体 | hard error，先补实体再渲染 |
| 字体缺失 | SVG 是文本元素+font-family，用系统可用字体替换（改 font-family），重导出查缺字 |
| 导出工具缺失（pdftocairo/pdffonts/Pillow） | 单项格式跳过并在 export_report 记录缺失；已有格式不受影响 |
| SVG→PDF 字体未嵌入 | pdffonts 检出未嵌入 → 换字体或换导出后端，重查 |
| 渲染/导出崩溃 | 保留已产出的部分文件，status=partial，change_log 记录失败步骤 |

## 状态与记录

- `result.json`：`status`（success/partial/failed）、`sources`、`uncertainty[]`、`change_log[]`，与产物一致。
- 任何"无法判断"单独写进 uncertainty，不冒充确定结论。
- 不编造科学数据、不编造工具输出、不编造评测成绩。
