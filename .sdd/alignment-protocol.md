# 源文档对齐协议（alignment-protocol.md）

> 本文件是 SDD 框架处理「**用户源文档 ↔ epic ↔ feature ↔ 实现**」对齐关系的**权威定义**。
> epic.md / dev.md 中所有与门禁、对齐校验、漂移处置相关的步骤，均以本文件为准；workflow 与本文冲突时以本文为准。
> 维护责任在 Coordinator（见 [`sync-protocol.md`](sync-protocol.md) 精神），不依赖人记得。
>
> **要解决的问题**：用户在缺少一份"全局的、详细的、能形成完整功能闭环"的源文档时就启动 epic，开发会随推进渐进漂移，最终偏离实际需求、被迫大规模返工甚至整体回滚。本协议把"事故后才发现"的偏移，系统性前移到"启动前 / 编码前 / 验收前"三道闸，并把损失单位从"整个 epic"降到"单 feature / 单文档"。

---

## 一、为什么需要源文档（设计意图）

- **让用户自己写源文档 = 让用户自己具备审核能力**，而非过度信任 AI 导致偏移。源文档是用户对"要做什么"的权威表达，AI 只负责落地。
- **源文档方向错误不是 SDD 框架的责任**。本协议只保证"按源文档忠实落地、不静默漂移"，不保证源文档本身正确。
- 因此：**人是对齐的最终权威，align-agent 只是辅助安全网**——它会有漏报/误报，价值在于把偏移摆到用户面前逼出裁决，而不是替用户判对错。

---

## 二、适用边界：哪些任务受本协议约束

| 任务类型 | 是否受约束 |
|---------|-----------|
| **Epic**（长线、多 feature） | ✅ 强制：必须有用户提供的源文档，过门禁才能启动 |
| **属于 epic 的 feature** | ✅ 强制：feature 文档与实现都要对齐源文档 + epic |
| **零散 feature**（不属任何 epic） | ❌ 豁免：直接走 dev.md，无需源文档 |
| bugfix / refactor / analysis | ❌ 豁免 |

**零散 vs 该走 epic 的判据**（防止把大需求伪装成零散 feature 绕过门禁）：

> 预计拆 **3+ feature** 或跨 **3+ 物理模块** → 强制按 epic + 本协议门禁启动。
> 二者皆不满足 → 零散 feature，走 dev.md。
>
> 启动 dev 流程时若 Coordinator 判断需求规模触及上述阈值，**必须**提示用户升级为 epic，不得擅自以零散 feature 推进。

---

## 三、权威度模型（调和方案）

权威度**不是静态排序，而是"未登记冲突时谁说了算" + "显式裁决是唯一例外"**：

```
已登记裁决（decisions.md / 对齐表）  ▶  源文档  ▶  未登记的 epic / feature 表述
```

- **源文档 = 默认权威**：定义"要实现什么 / 能力闭环 / 边界"。
- epic / feature **只能通过"用户显式裁决并记入对齐表（或 ADR）"来偏离源文档**。这是偏离源文档的**唯一合法路径**。
- **未经登记的偏离 = 漂移 = 必须处置**（改实现/文档回归对齐，或补登记裁决）。
- **源文档副本 verbatim 不可改正文**——所有落地差异集中记录在对齐表，保证副本始终是上游的忠实快照、可追溯。仅当用户在 epic 阶段**显式裁决并说明要改源文档来对齐**时，方可改源文档正文（极少见）。

> 一句话：源文档是"应该长什么样"，decisions.md + 对齐表是"在本项目实际怎么落"，二者的差集就是对齐表。

---

## 四、Epic 启动门禁：五项硬 checklist（证据锚定）

Epic 启动前，源文档必须经 `align-agent` 的 `gate_check` mode 核验。判定**不靠 Coordinator 主观拍板**，而靠**证据锚定**：每项必须能指向源文档的**具体章节/段落**，指不出出处 = 判缺。

| # | checklist 项 | 含义 |
|---|------------|------|
| ① | **能力清单 / 功能点编号** | 要做哪些能力，最好有编号（如 F-01~F-20） |
| ② | **边界与非目标** | 明确做什么、**明确不做什么**（防范围蔓延） |
| ③ | **关键数据模型或接口意图** | 核心实体/表/接口的意图（不要求完整 Schema，但要能据此推导） |
| ④ | **验收口径 / 成功标准** | 完成的标志、可量化指标（用户可主动延后） |
| ⑤ | **依赖与约束** | 技术栈 / 合规 / 时间窗口 / 性能或安全硬指标 |

### 门禁不是"五项必齐"的死规，而是"缺口不可被静默吞掉"

`gate_check` 产出**证据锚定覆盖矩阵**（见 `.spec/examples/epics/alignment.md`），缺口由**用户显式裁决**：

- **补源文档**，或
- **显式豁免**（如成功指标主动延后 → 记入 vision.md「未明确」/对齐表）

> 杜绝的是 **Coordinator 主观放水**，不是禁止用户合理延后。门禁价值 = 缺口必须被用户亲眼看见并拍板，不被 AI 顺手"看起来够了"地咽掉。

**判定结果**：

- 全部有出处 / 缺口已被用户显式豁免 → ✅ 放行，进入 vision 编写
- 存在未豁免缺口 → ❌ 阻断，列出缺口要求用户补源文档，**不进入 vision 编写**

---

## 五、三处对齐校验（align-agent）

| mode | 触发时机 | 校验对象 | 落点 |
|------|---------|---------|------|
| `gate_check` | epic 启动前（步骤 0） | 源文档 ↔ 五项 checklist | `.spec/epics/<name>/align-reports/gate-check-<ts>.md` |
| `epic_align` | vision+roadmap 确认后（epic 步骤 2.5） | vision/roadmap ↔ 源文档 | `.spec/epics/<name>/align-reports/epic-align-<ts>.md` |
| `feature_align` | 属 epic 的 feature 的 product+technical 写完后（dev 步骤 3.5） | feature 文档 ↔ epic ↔ 源文档 | `.spec/epics/<epic>/align-reports/<feature>-feature-align-<ts>.md` |
| `impl_align` | feature 全 task 完成 + review + walkthrough 跑完后（dev 步骤 7.6） | **实现** ↔ feature ↔ epic ↔ 源文档 | `.spec/epics/<epic>/align-reports/<feature>-impl-align-<ts>.md` |

> 零散 feature 不触发 `feature_align` / `impl_align`（无源文档可对）。

**主 Agent 输出纪律（贯穿全部 align 派发点）**：align-agent 落盘后，Coordinator **只输出落盘路径，零总结、零概括**，让用户自行查阅报告。这既省主 Agent 上下文，又确保用户在功能落地全程深度参与、对功能保持把控（利于后续维护、拓展）。

---

## 六、漂移三态与处置闭环

### 6.1 漂移结论三级

| 结论 | 含义 | 处置 |
|------|------|------|
| 🟢 对齐 | 无偏离，或偏离已在对齐表登记 | 继续 |
| 🟡 建议 | 轻微/风格差异 | 用户判断是否登记 |
| 🔴 漂移 | 未登记的实质偏离 | **必须处置**，见决策树 |

### 6.2 每条 🔴 必须落一个处置态

| 处置态 | 含义 |
|--------|------|
| `已修正` | 改实现/文档回归对齐 |
| `已裁决接受(ADR-NN 或 对齐表行)` | 用户显式裁决接受偏离，已登记 |
| `待处置` | 尚未处置 |

align-agent 每轮**先读上一份同 mode 报告**，把仍 `待处置` 的单列「**重复漂移**」区并**升级措辞**，明示"第 N 次出现，未处置"，逼出闭环，不让其沉默累积。

### 6.3 漂移处置决策树（Coordinator 转述 + 用户裁决）

```
align-agent 报告
 ├─ 🟢 全对齐 → 继续
 ├─ 🟡 建议 → 用户判断是否登记
 └─ 🔴 漂移 → Coordinator 原样转述路径，用户裁决：
       ├─ 修正回归：改 spec（走 spec-change）/ 重派 dev-agent / 开 bugfix → 处置态 = 已修正
       └─ 接受漂移：用户显式裁决 → Coordinator 登记（见 §7 摩擦分级）
                                   + 更新 sources 对齐表 → 处置态 = 已裁决接受
```

> Coordinator **不替代用户决策**，**不无裁决放过 🔴**，**不展开报告内容**（仅转述路径）。

### 6.4 收尾硬阻断（反告警疲劳的最强一招）

> **`impl_align` 报告中只要存在 `待处置` 的 🔴，feature 不允许进入 ✅ 完成**。
> 漂移不处置，feature 结不了案。疲劳无法对硬门控橡皮图章。

---

## 七、裁决摩擦分级（降低"懒得登记"的动机）

| 偏离影响面 | 登记方式 |
|-----------|---------|
| 影响多个 feature 的重大偏离 | 完整 ADR（八段式，写入 `decisions.md`） |
| 局部小偏离 | **对齐表加一行**：一句话 + 日期 + 源文档出处 |

> 降摩擦 = 减少积压 = 减少告警疲劳。

---

## 八、对齐表与维护

每个 epic 的 `sources/README.md` 承载该 epic 的**对齐表**（已拍板内容 ↔ 源文档原述），结构见 `.spec/examples/epics/sources-README.md`。

| 触发事件 | 维护动作 |
|---------|---------|
| 新增/变更 ADR | 先写 `decisions.md`，再在对齐表加行/改行，引用 ADR 编号 |
| 上游源文档被修订 | **重新 copy 覆盖** `sources/` 副本（保持 verbatim）+ 逐条复核对齐表是否仍成立 |
| roadmap 重大调整（feature 增删/拆并） | 更新对齐表「实施切分」行 |
| 源文档 TODO/Open Issue 被拍板 | 从「待拍板」移入对齐表 |
| 漂移被用户裁决接受 | 按 §7 登记（ADR 或对齐表一行） |

---

## 九、dashboard 可见性

`dashboard.md`「活跃 Epic」表每行含「**待处置漂移数**」字段（汇总该 epic 全部 align-reports 中 `待处置` 的 🔴 数）。非零则每次会话启动即可见，被动逼出处置，零额外成本。

---

## 十、关联文件

| 文件 | 说明 |
|------|------|
| `.sdd/workflows/epic.md` | 门禁（步骤 0）+ epic_align（步骤 2.5）+ 漂移处置 |
| `.sdd/workflows/dev.md` | feature_align（步骤 3.5）+ impl_align（步骤 7.6）+ 收尾硬阻断 |
| `.claude/agents/align-agent.md` | AlignAgent 系统提示词（4 mode） |
| `.spec/epics/<name>/sources/` | 用户源文档 verbatim 副本 + README（对齐表） |
| `.spec/epics/<name>/align-reports/` | align-agent 各 mode 落盘的漂移报告 |
| `.spec/epics/<name>/decisions.md` | ADR（重大偏离裁决） |
| `.spec/examples/epics/sources-README.md` | 源文档对齐层示例 |
| `.spec/examples/epics/alignment.md` | align-agent 漂移报告 / 覆盖矩阵格式示例 |
| `.sdd/sync-protocol.md` | 框架文件同步协议 |
