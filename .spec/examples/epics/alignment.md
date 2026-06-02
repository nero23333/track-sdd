# 对齐报告格式示例（align-agent 各 mode）

> 本文件是 `align-agent` 落盘报告的格式示例。真实报告写入 `.spec/epics/<epic>/align-reports/<mode>-<ts>.md`。
> Coordinator **不展开报告内容，只转述路径**——所以报告必须自洽、可独立阅读。
> 规则权威定义见 [`../../../.sdd/alignment-protocol.md`](../../../.sdd/alignment-protocol.md)。

---

## 示例 A — gate_check（epic 启动门禁，五项覆盖矩阵）

```markdown
# 对齐报告（gate_check）：〈epic 名〉

**校验时间**：YYYY-MM-DD HH:mm
**mode**：gate_check
**校验对象 ↔ 基准**：sources/ 源文档 ↔ 五项 checklist
**使用上下文**：source_docs

---

## 五项覆盖矩阵（证据锚定）

| # | checklist 项 | 源文档出处 | 判定 |
|---|------------|-----------|------|
| ① | 能力清单 / 功能点编号 | 产品视图 §3 F-01~F-20 | ✅ |
| ② | 边界与非目标 | 产品视图 §2.3「非目标」 | ✅ |
| ③ | 关键数据模型或接口意图 | 技术定稿 §5 Schema | ✅ |
| ④ | 验收口径 / 成功标准 | — | ❌ 缺口 |
| ⑤ | 依赖与约束 | 技术方案 §2.1 技术栈表 | ✅ |

## 缺口清单（需用户裁决：补文档 / 显式豁免）

- ④ 验收口径：源文档未见可量化成功标准的出处。

## 结论
❌ 门禁不通过（缺口 1 项：④ 验收口径）。需用户补源文档或显式豁免后放行。
```

---

## 示例 B — impl_align（实现对齐，三态漂移 + 重复漂移区）

```markdown
# 对齐报告（impl_align）：〈feature 名〉

**校验时间**：YYYY-MM-DD HH:mm
**mode**：impl_align
**校验对象 ↔ 基准**：实现(diff) ↔ feature technical ↔ roadmap ↔ 源文档
**使用上下文**：source_docs / alignment_table / epic_roadmap / feature_product / feature_technical / diff_summary / prev_pending

---

## 🔴 漂移项（2 条，必须处置）

### 1. 实现新增了源文档没有、也未登记的批量删除接口
- **基准（源文档/epic）**：技术定稿 §5.4 仅定义单条删除；roadmap F-07 关键产出无批量接口
- **现状（实现）**：〈SomeController.batchDelete()〉（task-3 报告 / 对应源文件）
- **偏离**：范围蔓延，源文档未要求，对齐表无登记
- **是否已登记**：否（→ 漂移）
- **处置态**：待处置

### 2. 〈某表〉.status 字段实现为 String，源文档要求枚举
- **基准**：技术定稿 §5.2：status 为 enum{A,B,C}
- **现状**：实现用 varchar 自由文本（task-2 报告）
- **偏离**：弱化了源文档的约束
- **是否已登记**：否
- **处置态**：待处置

## 🟡 建议项（1 条）
- 命名 `qty` 与源文档 `quantity` 不一致（不阻断，建议统一）。

## 🟢 对齐项摘要
- 单条 CRUD / 分页 / 鉴权 与 technical.md 一致。

## 重复漂移区（继承自上一轮，仍待处置）
- 🔴 第 2 次：字段 status 类型偏离（首次出现于上一份 impl-align 报告）——**两轮未处置，请优先裁决**。

---

## 结论
🔴 存在 2 条待处置漂移（其中 1 条已重复 2 轮）。**收尾硬阻断生效：feature 不得进入 ✅ 完成**，须先按决策树处置。
```

---

## 处置态枚举（每条 🔴 必须落其一）

| 处置态 | 含义 |
|--------|------|
| `已修正` | 改实现/文档回归对齐 |
| `已裁决接受(ADR-NN 或 对齐表行)` | 用户显式裁决接受偏离，已登记 |
| `待处置` | 尚未处置——跨流程门控仍 `待处置` 即阻断 feature 收尾 |

> `epic_align` / `feature_align` 报告结构同示例 B（去掉 diff、基准换成 vision/roadmap 或 feature 文档）。
