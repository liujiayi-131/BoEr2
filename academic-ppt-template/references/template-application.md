# 模板套用（template application）

识别模板的母版、版式与占位符结构，把内容写入**正确的版式**，保留主题字体与主题色，处理占位符缺失时的替代方案。核心是"继承关系真实发生"，而不是把内容塞进默认模板。

## 第一步：读模板结构（脚本）

`scripts/inspect_template.py --template T.pptx` 输出：
- 幻灯片尺寸（英寸）；
- 每个版式（layout）的名称与占位符（idx/type/name/位置/尺寸）；
- 主题字体（major/minor 的 Latin 与 East Asian 字面）；
- 主题色（dk1/lt1/dk2/lt2/accent1–6/hlink/folHlink）。

**必须先跑这个脚本**，把版式清单与占位符几何拿到手，再决定内容映射；不凭猜测选版式。

## 第二步：内容→版式映射

按内容角色选版式（版式名模糊匹配关键词）：

| 内容 | 目标版式关键词 |
|-|-|
| 标题页 | title / title slide |
| 节标题 | section / section header |
| 正文（标题+要点） | title and content / content |
| 两栏对比 | two content / comparison |
| 图+图注 | picture with caption / picture |
| 表格 | title and content（正文用表格） |
| 空白/自由排版 | blank |

匹配不到时：退回"正文占位符最多的版式"，并把选择记录到 `change_log`。

## 第三步：写入占位符

- 标题写 title 占位符、正文写 body/content 占位符、图写 picture 占位符；**不要新建文本框硬套**。
- 主题字体与主题色**不覆盖**：写进占位符的文本自然继承主题字体；需要强调色时用主题 accent 色，不自造颜色。
- 保留母版页脚、页码、logo 位置。

## 占位符缺失的替代方案（按顺序）

1. 复用同一母版的其他版式（有合适占位符的）。
2. 在该版式上新增同位置/同尺寸的占位符式文本框，**复制模板既有字体字号**。
3. 仍不足：用文本框但保留母版背景与页脚；在 `change_log` 记录"某页因占位符缺失使用新增文本框"。

任何替代方案都不得覆盖主题字体/色，不得删改母版。

## 继承关系可查

交付时 `result.json` 记：模板路径、每页用的版式名、占位符写入情况、替代方案记录。评审据此核对"母版/版式/占位符继承关系真实发生"。
