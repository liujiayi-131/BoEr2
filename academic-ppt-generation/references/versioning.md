# 演示稿迭代与版本管理（versioning）

多轮修改中保持版本可比对：记录每轮改了什么、为什么改、改坏后如何回退。可核验性要求"逐页 diff、运行日志和版本记录"支撑他人复跑。

## 版本约定

- 每次成稿保存为带版本号的源文件：`<case_id>_slides_v1.pptx`、`v2`、`v3`…；**最终交付版**用固定名 `<case_id>_slides.pptx`（指向最新版本）。
- 每轮修改后立即更新 `change_log`，每条记录：`version`、`what`（改了什么）、`why`（为什么改）、`where`（哪几页）、`rolled_back_from`（如回退则记录来源版本）。
- 版本目录结构（运行时产物，非提交包）：
  ```
  /app/output/
    slides_v1.pptx  slides_v1.pdf  ...
    slides_v2.pptx  slides_v2.pdf  ...
    slides.pptx   (最新)
    diff/v2-vs-v1.md
    versions.json
  ```

## 每轮修改流程

1. 修改前：确认当前版本号，复制上一版为 `_vN.pptx`。
2. 修改：按指令改内容（见 `content-editing.md`）；只改目标页，**不得顺手改母版或其他页**。
3. 记录：把"改了什么/为什么/改在哪"写入 `change_log`。
4. 比对：用 `scripts/diff_slides.py` 生成新旧两版的逐页文本 diff，确认改动只落在预期页。
5. 渲染：重新导出 PDF/PNG，确认无新增崩版。
6. 提交版本：更新 `versions.json` 与最终文件名。

## 逐页 diff（脚本）

`scripts/diff_slides.py --old a.pptx --new b.pptx --out diff.md`：
- 用 python-pptx 提取每页的标题、正文、备注文本，按页对齐输出差异。
- 输出每页"新增/删除/未变"三态，并列出改动页号。
- 用途：确认"这轮只改了第 N 页"、定位误改、回退前确认差异范围。

## 回退（rollback）

- 回退 = 把上一版 `_v(N-1).pptx` 复制回当前交付名，并在 `change_log` 记录 `rolled_back_from=v(N-1)`、原因。
- 回退前先跑 `diff_slides.py` 确认差异范围，避免误退掉想要的改动。
- 已发布的版本不覆盖：回退产生新版本号，不删旧文件。

## versions.json 结构

```json
{"case_id": "...", "current": "v3", "history": [
  {"version":"v1","note":"初始骨架","change":"首版成稿"},
  {"version":"v2","note":"压缩方法页","change":"方法页 5 条→3 条","pages":[3],"why":"页数超限"},
  {"version":"v3","note":"回退图 4","change":"回退 result 页引用","pages":[5],"rolled_back_from":"v1"}
]}
```

## 硬规则

- 最终交付只保留最新版为 `<case_id>_slides.pptx`；历史版与 diff 作为复核材料保留在输出目录。
- `change_log` 不得为空：即使首版也写"初始生成"。
- 改坏后回退是正常流程，记录清楚即可，不算失败；但**不得**用回退掩盖事实错误（编号/数值错误必须改对，不是退回旧错版）。
