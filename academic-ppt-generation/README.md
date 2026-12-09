# 学术 PPT 生成与编辑（academic-ppt-generation）

一个可被 Agent 调用的 Skill：从论文正文、结果段落或提纲出发，生成与编辑学术 PPT——内容取舍与页序规划、每页叙事角色标注、图表重绘/引用原图、多轮修改版本比对与回退。玻尔产品周赛「学术 PPT 生成与编辑」赛题（challenge `ppt-6ad93034`）参赛作品。

## 解决什么问题

把同一份研究材料"翻译"成幻灯片，难点是取舍与重排，不是复制段落：哪些结果单独占一页、方法压到几条、图 3 和图 4 谁先出现、一页放几个要点。常见失败：段落整段塞进页面、数字抄错、放占位图或凭空曲线、改一页改坏母版、迭代后回不到上一版、导出崩版。

## 五个方向的覆盖

- **学术页面生成**：`page-planning.md` 给每页标叙事角色（title/motivation/gap/method/result/comparison/limitation/conclusion），先列候选再按听众与页数取舍。
- **内容编辑**：`content-editing.md` 支持压缩/扩写/换受众/换语言，保持术语符号数值与论文一致。
- **图表插入**：`figure-insertion.md` 决策树——有数据表用 `redraw_chart.py` 重绘，位图/照片引用原图+逐字图注。
- **演示稿迭代**：`versioning.md` 每版 `_vN.pptx` + `diff_slides.py` 逐页 diff + `change_log` 记 what/why/pages + 可回退。
- **模板约束与导出渲染**：`template-layout.md` + `render_preview.py` 母版排版与渲染质检。

## 目录结构

```
SKILL.md                  主流程（8 步）+ 决策规则 + 自查清单
SUBMISSION.md             好任务/好作品/好效果
references/               page-planning / figure-insertion / versioning / content-editing 等 11 份规则
scripts/                  build_pptx / render_preview / redraw_chart / diff_slides / validate_outline
assets/                   outline-schema（含 role）/ result-template（含 version）/ example-outline
```

## 使用方式

运行时遵守 Harbor 契约：读 `/input/case.json` 与 `/input/task.md`，产出可编辑 PPTX + 真实 PDF/PNG 预览 + 版本 diff + `result.json`。

```bash
python3 scripts/redraw_chart.py --spec fig3.json --out chart-fig3.png   # 可重绘的图
python3 scripts/build_pptx.py --outline outline.json --template t.pptx --out slides_v1.pptx
python3 scripts/render_preview.py --pptx slides_v1.pptx --outdir preview_v1
python3 scripts/diff_slides.py --old slides_v1.pptx --new slides_v2.pptx --out diff/v2-vs-v1.md
```

依赖：Python 3 + `python-pptx` + `matplotlib`；渲染用 LibreOffice + `pdftotext`/`pdftoppm`。
