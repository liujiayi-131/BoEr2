# 论文转学术 PPT（paper-to-academic-ppt）

一个可被 Agent 调用的 Skill：把科研论文（PDF/预印本/研究报告）组织成结构清楚、证据可追溯、可编辑的学术汇报 PPT。这是玻尔产品周赛「论文转学术 PPT」赛题（challenge `ppt-c7b80f0d`）的参赛作品。

## 它解决什么问题

把论文做成能上台讲的学术汇报，常见失败不是"生成不出幻灯片"，而是生成了一份"看起来像 PPT、却进不了真实科研流程"的产物：段落被按顺序贴进页面、图表编号错位、示意图被当成实验数据、单位在搬运中被改写、模板样式被覆盖、备注只是复读页面文字、导出 PDF 后字体崩坏。

论文是连续叙述，PPT 是页级离散表达。两者之间的转换是一次结构重写：**一页一个主张，主张背后挂住论文里的某张图、某张表或某段结论**。

## 能力边界

- 负责：论文主线提取 → 页级主张设计 → 图表/证据定位与保留 → 讲解备注 → 按模板排版 → 可编辑源文件 + 真实渲染预览 + 结果可复核。
- 不负责：论文精读结论的生成、科研绘图本身的设计与美化、学术写作润色。

## 目录结构

```
SKILL.md                         # 主流程与规则（8 步工作流 + 决策规则 + 异常处理）
SUBMISSION.md                    # 好任务 / 好作品 / 好效果 说明
references/
  narrative-extraction.md        # 主线提取（叙事骨架 vs 目录压缩）
  evidence-mapping.md            # 图表引用与证据保留（防张冠李戴）
  speaker-notes.md               # 讲解备注（transition/emphasis/supplement/risk）
  template-layout.md             # 模板母版/版式约束与版面适配
  rendering-qa.md                # 导出渲染与可编辑性质检
  exception-handling.md          # 异常处理（加密 PDF、图片公式、字体缺失等）
scripts/
  build_pptx.py                  # outline JSON + 模板 → 可编辑 PPTX（含备注）
  render_preview.py              # PPTX → PDF/PNG 渲染 + 文本回读质检
  validate_outline.py            # 大纲/证据映射结构校验
assets/
  outline-schema.json            # 页级大纲与证据映射的 JSON 结构定义
  example-outline.json           # 最小示例（示意，非正式案例答案）
```

## 使用方式

运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，工作目录产出可编辑 PPTX、真实 PDF/PNG 渲染预览与 `result.json`。

```bash
# 解析论文
pdftotext -layout /input/paper.pdf /app/work/paper.txt

# 按 SKILL.md 规则产出 outline（见 assets/outline-schema.json）
# outline.json 含 narrative / slides[].title,claim,bullets,evidence,speaker_notes

# 生成可编辑 PPTX
python3 scripts/build_pptx.py --outline /app/work/outline.json \
  --template /input/template.pptx --out /app/output/slides.pptx

# 渲染质检
python3 scripts/render_preview.py --pptx /app/output/slides.pptx --outdir /app/output/preview

# 校验大纲
python3 scripts/validate_outline.py --outline /app/work/outline.json
```

依赖：Python 3 + `python-pptx`；渲染用 LibreOffice（soffice）+ `pdftotext`/`pdftoppm`。

## 评分维度对应

- 实际效果：主线重写 + 页级证据映射 + 源文件/渲染预览可复核。
- 使用增益：确定性脚本负责排版与渲染，Agent 只产出结构化 outline。
- 创新增益：图表定位与页级引用、模板占位符约束排版、备注与页面内容分离生成。
- 可靠体验：异常处理覆盖加密 PDF、图片公式、字体缺失、页数超限等。
- 生态贡献：规则、脚本、结构模板均可复用。
