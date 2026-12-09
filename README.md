# 玻尔产品周赛 · 科研可视化与演示 Skill 合集

本仓库汇集「玻尔产品周赛」（郑大分站赛）科研可视化与学术演示方向的一组可被 Agent 调用的 Skill。每个 Skill 独立一个子文件夹，内含 `SKILL.md` 主文件与必要资源（规则、脚本、模板）。已完成「科研示意图生成与编辑」「科研数据图表生成与编辑」「论文转学术PPT」「学术PPT生成与编辑」「学术汇报内容组织」「学术PPT模板与格式适配」六个，其余 Skill 为规划中，将在对应赛题完成后逐步补齐。

## Skill 能力总览

| 顺序 | Skill 文件夹 | 题目 | 能力简介 | 状态 |
|-|-|-|-|-|
| 1 | [`scientific-schematic`](scientific-schematic/) | 科研示意图生成与编辑 | 抽取可回溯的实体—关系清单，生成分层可编辑 SVG，图例与数据一一对应，导出 PDF/EPS/PNG/TIFF 并做期刊参数检查 | ✅ 已完成 |
| 2 | [`scientific-chart`](scientific-chart/) | 科研数据图表生成与编辑 | 从数据表生成柱状/折线/散点/箱线/热图/多面板，图元与源数据字段行号双向可回溯，可编辑 SVG + PDF/PNG/TIFF/EPS 期刊检查 | ✅ 已完成 |
| 3 | `bio-pathway-diagram` | 生物机制图与通路图 | 生成生物机制图、信号通路与代谢通路图，保持节点/边/箭头/方向语义一致，可编辑可复用 | 规划中 |
| 4 | `experimental-setup-diagram` | 实验装置与技术路线图 | 生成实验装置示意图与技术路线图，标注关键部件与流程步骤，保留条件与参数 | 规划中 |
| 5 | `graphical-abstract` | 图形摘要 | 把论文核心结论浓缩为单图图形摘要，一图讲清问题—方法—关键结果—意义 | 规划中 |
| 6 | [`paper-to-academic-ppt`](paper-to-academic-ppt/) | 论文转学术PPT | 把论文组织成主线成立、证据可追溯、可编辑可放映的学术汇报 PPT：主线提取、页级主张、图表/证据映射、讲解备注、模板排版、真实渲染预览 | ✅ 已完成 |
| 7 | [`academic-ppt-generation`](academic-ppt-generation/) | 学术PPT生成与编辑 | 从论文/结果段落/提纲生成与编辑学术 PPT：页序规划与叙事角色、图表重绘/引用原图、内容编辑、多轮版本比对与回退 | ✅ 已完成 |
| 8 | [`academic-presentation-organization`](academic-presentation-organization/) | 学术汇报内容组织 | 按报告目标/听众/时长组织汇报：可检查目标、起承转合叙事、每页唯一主张与证据强度标注、问答预案 | ✅ 已完成 |
| 9 | [`academic-ppt-template`](academic-ppt-template/) | 学术PPT模板与格式适配 | 识别母版/版式/占位符并真实套用、图表等比缩放/裁切、整册版式一致并逐页校验导出 | ✅ 已完成 |

## 通用约定

- 每个 Skill 提供 `SKILL.md`（含 `name`/`description` YAML frontmatter）、`references/` 规则、`scripts/` 可运行脚本与 `assets/` 结构模板；不依赖未说明的个人文件或手工操作。
- 提交包只收文本类文件；不提交正式案例答案、白板或预生成结果。
- 详情以各 Skill 文件夹内的 `SKILL.md` 与 `SUBMISSION.md` 为准。
