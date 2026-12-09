# 相互作用与调控语义

目标：把材料里的动词映射为**可区分的箭头类型与端点样式**，并用线型标注证据强度，让读者能区分「已证实的促进」和「推测的关联」。

## 关系类型 → 端点样式（marker）

| 输入动词 | type | 端点/箭头样式 | 默认边标注 |
|-|-|-|-|
| 促进、激活、上调 | activation | 实心箭头 → | activates |
| 抑制、阻断、下调 | inhibition | T 形短线 ⊣ | inhibits |
| 磷酸化 | phosphorylation | 箭头 → | P |
| 泛素化 | ubiquitination | 箭头 → | Ub |
| 甲基化/乙酰化 | methylation/acetylation | 箭头 → | Me / Ac |
| 结合、互作、形成复合物 | binding | 两端圆点 ●—● | binds |
| 募集、招募 | recruitment | 箭头 → | recruits |
| 转运、转位、入核/出核 | translocation | 箭头 →（跨区室） | translocates |
| 剪切、切割 | cleavage | 箭头 → | cleaves |
| 转化、生成 | conversion | 箭头 → | converts |
| 含、组成、属于 | contains/part_of | 空心菱形 ◇ | contains |
| 无法判定 | generic | 箭头（点线） | （空，补 uncertainty） |

修饰类关系（磷酸化/泛素化/甲基化/乙酰化）用「箭头 + 修饰标记」区分：端点仍为箭头，但边标注 `P`/`Ub`/`Me`/`Ac`，与普通激活区分开。

## 证据强度 → 线型

| evidence | 含义 | 线型 |
|-|-|-|
| strong | 直接实验证据 | 实线 |
| moderate | 部分/间接/单一来源 | 虚线（6,3） |
| weak | 关联或推断 | 点线（2,3） |
| speculative | 作者推测/待确认 | 点线 + 边标注加 `?` |

证据强度与关系类型是两个正交维度：线型编码「证据多强」，箭头/端点编码「是什么关系」。

## 方向（direction）

- `forward`：从 from 到 to。
- `bidirectional`：两端都有箭头（如可逆结合）。
- `unknown`：方向不明，须在 `uncertainty` 写明，并用 `generic`/点线，不擅自定方向。

## 判定规则

1. 动词多义时按上下文判定；「regulates」只用于材料未指明激活还是抑制。
2. 材料只写「A 与 B 相互作用」未写方向 → `binding` + `direction=unknown`（若确实只是结合）或 `generic`。
3. 磷酸化/泛素化等修饰是**有方向**的酶促反应，默认 from=酶 to=底物；证据不足时标 `moderate/weak`，不标成普通激活。
4. 每条边写 `source.ref/verbatim`，无法判定的写进 `uncertainty`，不虚构。
