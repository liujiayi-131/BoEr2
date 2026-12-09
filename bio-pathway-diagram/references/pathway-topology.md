# 通路方向与拓扑布局

目标：让布局本身传达机制结构——上下游顺序、区室层级、跨膜位置、分支与反馈环走向。

## 区室（compartments）

自上而下排列（`compartments` 数组顺序即图面顺序）：

1. Extracellular（胞外）
2. Membrane（膜，跨膜受体画在膜上/跨膜）
3. Cytoplasm（胞质）
4. Nucleus（核）
5. （可选）Organelle（细胞器）

规则：

- 受体（receptor）放 `membrane`，配体（ligand）放 `extracellular`；跨膜受体不要画进胞质。
- 转录因子放 `nucleus`，其编码基因也放 `nucleus`（或单独 `nucleus` 内分区）。
- 每个实体写 `compartment`；渲染把实体放进对应区室带内。
- 跨区室边（如入核转运）自然跨越区室边界；`translocation` 边默认跨区室。

## 拓扑分层（无区室时）

用拓扑排序定左右顺序：上游在左、下游在右；反馈环的边从下游指回上游。

## 分支、并行、反馈环

- 分支：一个上游连多个下游，保持下游并列。
- 并行通路：不同区室带内各自独立成链。
- 反馈环：下游指回上游（跨区室或同区室），用对应箭头类型，负反馈用 `inhibition`，正反馈用 `activation`；证据不足用 `speculative`。

## 布局决策表

| 情况 | 处理 |
|-|-|
| 材料给了受体—胞内—核内层级 | 用 `compartments` 四带布局 |
| 材料只给线性通路 | 无区室，拓扑左右分层 |
| 方向缺失 | 不擅定上下游，标 `direction=unknown` + `uncertainty` |
| 实体过多（>12/带） | 拆分为多面板或精简，避免图面不可读 |
