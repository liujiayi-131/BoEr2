# result.json 输出契约（result schema）

result.json 是每个案例的最终结构化交付，是「可核验性」的落点。**字段名与 `case.json` 的 `output_contract` 必须一致**；本文件给出标准结构作为兜底与补充。

## 铁律

1. 先读 `/input/case.json`，找到 `output_contract`（可能是字段清单、JSON Schema 或示例）。**逐字段回填**，字段名/类型与契约完全一致，不得自造字段名。
2. `case_id` 必须与 `case.json` 一致。
3. 无论契约里有没有，都**额外**带上以下标准字段：`status`、`status_note`、`sources`、`uncertainty`、`change_log`。
4. 所有引用的产物路径必须是**真实存在**的文件（相对 `/app/output` 或绝对路径均可，但提交前用 `ls` 确认存在）。
5. 不编造软件状态或科学数据；`status` 必须与产物实际存在情况一致。

## 标准结构（与契约字段合并后写入）

```json
{
  "case_id": "来自 /input/case.json",
  "status": "success | partial | failed",
  "status_note": "一句话说明 status 的原因",
  "presentation": {
    "editable_file": "outputs/<case_id>_slides.pptx",
    "rendered_pdf": "outputs/<case_id>_slides.pdf",
    "rendered_previews": ["outputs/preview/slide-01.png", "..."],
    "slide_count": 8,
    "max_slides": 8,
    "duration_min": 12,
    "template_used": "来自 case.json 的模板路径"
  },
  "narrative": {
    "research_question": "一句话",
    "gap": "为什么值得做",
    "method_core": "核心做法 + 关键条件",
    "key_results": ["按证据强度排序"],
    "conclusion": "最终主张",
    "limitations": ["适用边界"]
  },
  "page_evidence": [
    {
      "slide_id": 1,
      "title": "主张句",
      "claim": "一句可讲结论",
      "evidence": [
        {"kind": "figure|table|equation|section|data|quote",
         "ref": "Fig. 3", "location": "§3.2 / p.7",
         "verbatim": "原文短引", "unit": "%", "conditions": "300 K, 1 atm, n=3",
         "note": "为何支持本页主张"}
      ]
    }
  ],
  "speaker_notes_summary": "每页备注的四段是否齐全（可逐页给，也可汇总）",
  "sources": ["论文路径", "模板路径", "版本/页码范围"],
  "uncertainty": ["未 OCR 的图片公式", "证据缺失条目", "字体替换", "未渲染预览"],
  "change_log": ["对模板/数值/版式的每次改动"]
}
```

## 字段说明

- `status`：`success`=可编辑源文件+真实渲染预览+result.json 均完整；`partial`=产物不完整或某环节失败但已交付可用部分并写清局限；`failed`=无法产出可编辑源文件。**绝不在产物缺失时写 success**。
- `uncertainty`：逐条列出无法判断/证据缺失/未 OCR/字体替换等；没有写 `[]`，不要省略该字段。
- `change_log`：每条记录「改了什么、为什么、改在哪」；没有改动写 `[]`。
- `page_evidence`：每页至少一条证据；证据字段见 `evidence-mapping.md`。

## 与 output_contract 合并的优先级

1. 若契约字段与本文件标准字段**同名**，以契约为准（契约是权威）。
2. 若契约要求字段本文件没有，**照契约补上**，不删契约字段。
3. 若契约缺失/未声明，用本文件标准字段兜底。
4. 不确定契约含义时，宁可多给一个字段并说明，也不漏掉契约字段。

## 反面示例

- 漏 `case_id` 或 `case_id` 写错。
- `status=success` 但 `presentation.rendered_pdf` 文件不存在。
- `uncertainty` 缺字段或空着，而实际上有图片公式未 OCR。
- 契约要求 `slides` 字段而写成了 `presentation`。
