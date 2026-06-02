# Epic 流程（epic.md）— Coordinator 编排手册

> 适用场景：长线项目规划。需要由多个 feature 协同完成的大型工作。
> 参照规范：根目录 `.claude/CLAUDE.md`
> 进度记录：`.sdd/dashboard.md` + `.spec/epics/[name]/status.md`
> 对齐规范：[`.sdd/alignment-protocol.md`](../alignment-protocol.md)（源文档门禁、权威模型、漂移处置的权威定义；本文与之冲突以其为准）

> **本文件是 Coordinator 的编排清单**。Epic 文档（vision / roadmap / decisions）由 Coordinator 直接编写，对齐校验由 AlignAgent 派发、集成检查由 IntegAgent 在阈值触发时执行。

> **硬约束（源文档门禁）**：Epic **不允许即兴启动**。必须由用户提供"全局的、详细的、能形成完整功能闭环"的源文档，过 `gate_check` 门禁才能进入愿景编写。无源文档 / 门禁不通过 → Coordinator **拒绝启动**，要求用户补文档。（零散 feature 豁免——判据见 alignment-protocol §2）

---

## 一、Epic 的定位

Epic 是 **feature 之上的规划层**，只回答三件事：

1. **做什么**：整体愿景、范围、非目标
2. **拆成什么**：feature 清单与各自的目标
3. **按什么顺序做**：依赖关系、推进顺序、当前进度

**Epic 不下沉到技术细节**。技术方案仍然落在每个 feature 的 technical.md。
Epic 不替代 dev 流程，而是为多 feature 协同提供顶层视图和进度持久化。

---

## 二、流程图

```
0. 上下文加载 + 源文档门禁 🤖→👤
   ├── 检查 sources/ 是否有用户源文档；无 → 拒绝启动
   ├── 派 align-agent gate_check（五项证据锚定覆盖矩阵）
   └── 缺口未豁免 → 拒绝；放行 → copy verbatim 副本 + 建 sources/README 骨架
        ↓
1. 愿景对齐（Coordinator 编写 vision.md）→ 👤
        ↓
2. Feature 拆分（Coordinator 编写 roadmap.md）→ 👤
        ↓
2.5 Epic 对齐校验（align-agent epic_align）🤖→👤
    └── 🔴 漂移 → 处置决策树（修正回归 / 用户裁决登记）
        ↓
3. 依赖与顺序确认 👤
        ↓
4. 启动首个 Feature → 跳转 dev 流程
        ↓
   每完成一个 feature：
   ├── 回写 roadmap.md（Coordinator）
   ├── 进度跨过 20%/40%/60%/80%/100% → IntegAgent 集成审查 🤖
   └── 询问用户下一个 feature
        ↓
N. Epic 完结 🤖→👤
   ├── 可选：TestAgent 端到端测试（仅用户指定）
   └── 归档 → .spec/_archive/<epic-name>/
```

---

## 三、步骤详情

### 步骤 0 — 上下文加载 + 源文档门禁 🤖→👤（Coordinator）

1. 已加载根 `.claude/CLAUDE.md`
2. Read `.sdd/dashboard.md`
3. 检查 `.spec/epics/[epic-name]/` 是否存在文档

**vision.md + roadmap.md 均已确认（epic 续推）**：
- Read `.spec/epics/[name]/status.md` 拿当前推进进度
- 输出已完成 / 进行中 / 待启动 feature 清单 + 「待处置漂移数」
- 等待用户指示下一步动作（继续推进 / 新增 feature / 调整顺序 / 暂停 Epic）

**新 epic（vision/roadmap 尚无）→ 进入源文档门禁（不允许即兴启动）**：

#### 0.1 规模判定（零散 vs epic）

按 [`alignment-protocol.md`](../alignment-protocol.md) §2 判据：预计拆 3+ feature 或跨 3+ 物理模块 → 走 epic + 门禁；否则建议用户走零散 feature（dev.md，无需源文档）。

#### 0.2 源文档存在性检查

检查 `.spec/epics/[name]/sources/` 是否有用户提供的源文档。

- **无源文档** → **拒绝启动**：明确告知用户"Epic 不允许即兴启动，请先提供能形成完整功能闭环的源文档（放入 `.spec/epics/[name]/sources/`）"。不进入步骤 1。

#### 0.3 派发 gate_check 门禁核验

源文档存在 → 派 `align-agent`（mode=gate_check），对五项 checklist 做证据锚定覆盖核验：

```
Agent(
  subagent_type="align-agent",
  description="Gate check source docs for <epic-name>",
  prompt="""
  mode: gate_check
  epic_name: <epic-name>
  report_path: .spec/epics/<epic-name>/align-reports/gate-check-<ts>.md
  shared_context:
    source_docs: |
      <sources/ 下源文档全文或关键节选 + 出处索引>
    alignment_table: |
      （新 epic 尚无，留空）
  """
)
```

align-agent 返回一行 + 路径。Coordinator **只转述路径**，不展开覆盖矩阵内容。

#### 0.4 门禁裁定 👤

- align 报告 ✅（五项全有出处） → 进入 0.5
- align 报告 ❌（存在缺口） → Coordinator 转述缺口清单，用户裁决：
  - **补源文档** → 用户补充后重派 gate_check
  - **显式豁免某项**（如成功指标主动延后） → 记录豁免理由，进入 0.5

> Coordinator **不主观判**"够不够"，以 align 报告的覆盖矩阵为准；缺口必须经用户显式拍板，不得静默放行。

#### 0.5 建立 sources 对齐层

门禁通过后，Coordinator：
1. 确认 `sources/` 内是 **verbatim 源文档副本**（如用户给的是外部路径，copy 进来，不改正文）
2. 建 `.spec/epics/<name>/sources/README.md` 骨架（权威序 + 空对齐表 + 维护协议），参照 `.spec/examples/epics/sources-README.md`
3. 进入步骤 1

---

### 步骤 1 — 愿景对齐（Coordinator 编写 vision.md）→ 👤

#### 1.1 多轮对话采集愿景（Coordinator）

**不是一次性总结**，而是分轮次围绕以下四个维度采集，每一轮提 1-3 个具体问题，等用户回答后再进下一轮：

| 维度 | 关键问题示例 |
|------|------------|
| 核心问题与价值 | 这个 epic 要解决什么问题？完成后用户/系统获得什么能力？谁会用？ |
| 范围边界 | 包含哪些能力（必做）？**明确排除哪些能力**（非目标，防止范围蔓延）？与现有/邻近 epic 的边界？ |
| 关键约束 | 技术栈选型 / 合规要求 / 时间窗口 / 安全或性能硬性指标？ |
| 成功标准 | 从用户视角看，epic 完成的标志是什么？有可量化的指标吗？ |

Coordinator 在采集中：
- 复述用户回答确认理解
- 发现模糊或矛盾的回答时主动追问
- 不替用户决策，遇到选择题让用户选
- 用户主动跳过某维度（如"先不管成功标准"）时记录"未明确"，不擅自填补

#### 1.2 整理 user_summary 并向用户复述

采集完成后，Coordinator 整理出结构化的愿景摘要，向用户复述：

> "我整理的愿景如下：
> - **核心问题与价值**：[...]
> - **范围**：[...]
> - **非目标**：[...]
> - **约束**：[...]
> - **成功标准**：[...]（或 "用户主动延后"）
>
> 是否准确？如有补充请指出，确认后我编写 vision.md。"

👤 用户确认 → 步骤 1.3；用户补充 → 局部修订后再次复述。

#### 1.3 编写 vision.md

**必读模板**：Read `.spec/examples/epics/vision.md`（若存在；否则参照现有 epic 的 vision.md 结构）。

**编写约束**：
- 不下沉到技术方案（不提 entity / 接口签名 / 数据库表）
- "非目标"段落必须明确（防止后续范围蔓延）
- "成功标准"段落尽量可量化

Coordinator Write `.spec/epics/<epic-name>/vision.md` → 输出文档要点 + 待用户确认要点 → 👤 用户确认 → 步骤 2。

用户指出修改点 → Coordinator 局部 Edit 修订。

---

### 步骤 2 — Feature 拆分（Coordinator 编写 roadmap.md）→ 👤

#### 2.1 多轮对话采集 feature 拆分思路（Coordinator）

vision.md 确认后，继续多轮对话采集 feature 拆分输入：

| 维度 | 关键问题示例 |
|------|------------|
| 期望粒度 | 希望多少个 feature？每个 feature 大致几周完成？是否希望"骨架先行 + 增量补全"模式？ |
| 已知依赖 | 哪些能力必须先有？是否有强依赖第三方接口/基础设施就绪的部分？ |
| 优先级 | 哪些能力是 MVP 必须？哪些可以后置？是否有外部 deadline 倒推？ |
| 并行可能 | 哪些 feature 能交给不同人/不同会话并行推进？ |

#### 2.2 整理 user_summary 并向用户复述

> "我整理的 feature 拆分输入如下：
> - **期望粒度**：[...]
> - **已知依赖**：[...]
> - **优先级**：[...]
> - **并行机会**：[...]
>
> 是否准确？确认后我编写 roadmap.md。"

👤 用户确认 → 步骤 2.3。

#### 2.3 编写 roadmap.md

**必读模板**：Read `.spec/examples/epics/roadmap.md`（若存在）。

**编写约束**：
- 含 feature 推进序列表（feature 名称 / 目标 / 依赖 / 当前状态 / 关键产出）
- 含关键产出表（明确每个 feature 的对外接口 / 事件 / 表 / Entity 等）
- 含推进顺序建议（哪些可并行）

Coordinator Write `.spec/epics/<epic-name>/roadmap.md` → 输出关键决策 → 👤 用户审稿 → 步骤 2.5。

---

### 步骤 2.5 — Epic 对齐校验(align-agent epic_align)🤖→👤

vision.md + roadmap.md 均确认后，派 `align-agent`（mode=epic_align）核验"愿景/路线图 ↔ 源文档"无漂移——确保按 vision + roadmap 实施后能兑现源文档的功能闭环。

```
Agent(
  subagent_type="align-agent",
  description="Epic alignment check for <epic-name>",
  prompt="""
  mode: epic_align
  epic_name: <epic-name>
  report_path: .spec/epics/<epic-name>/align-reports/epic-align-<ts>.md
  shared_context:
    source_docs: | <sources/ 源文档全文或节选 + 出处索引>
    alignment_table: | <sources/README 对齐表 + decisions.md 摘要>
    epic_vision: | <vision.md 全文>
    epic_roadmap: | <roadmap.md 全文>
  """
)
```

align-agent 返回一行 + 路径。Coordinator **只转述路径，零总结零概括**，让用户自行查阅报告。

**处置**（按 alignment-protocol §6 决策树）：
- 🟢 全对齐 → 步骤 3
- 🟡 建议 → 用户判断是否登记
- 🔴 漂移 → 用户裁决：
  - **修正回归** → Coordinator 局部修订 vision/roadmap（走 spec-change）后重派 epic_align
  - **接受漂移** → 用户显式裁决 → Coordinator 登记（重大→ADR/decisions.md；局部→对齐表加一行）+ 更新 sources/README 对齐表 → 处置态置「已裁决接受」

> Coordinator 不替用户裁决、不无裁决放过 🔴、不展开报告内容。

---

### 步骤 3 — 依赖与顺序确认 👤

用户审阅 roadmap.md，确认：
- Feature 拆分粒度合理（不过粗也不过细）
- 依赖关系正确
- 推进顺序符合实际优先级

Coordinator 操作（用户确认后）：
1. 创建 `.spec/epics/<epic-name>/status.md`（用 `.sdd/status.md.template`）
2. 更新 `.sdd/dashboard.md` 「活跃 Epic」表追加一行

---

### 步骤 4 — 启动首个 Feature 🤖→dev

按 roadmap.md 选定第一个待启动 feature，跳转到 [dev.md](dev.md) 流程。

跳转携带上下文：
- 在 feature 的 product.md 顶部记录 `epic: [epic-name]`
- 在 Epic status.md「当前活跃任务」中填入该 feature 信息，状态 🔄 进行中

**关键约束**：dev 流程对该 feature 的推进是独立的，但完成验收后必须回到本流程处理步骤 5。

---

### 步骤 5 — Feature 完结回写 + 集成审查触发 🤖

每当一个 feature 通过 dev 流程的验收（dev.md 步骤 10），Coordinator 在收尾阶段执行：

#### 5.1 回写 roadmap.md

- 将该 feature 状态改为 ✅ 完成（可选附 commit hash）
- 检查依赖该 feature 的下游 feature 是否解锁

#### 5.2 更新进度

- Epic status.md「历史记录」追加本 feature
- Epic status.md「当前活跃任务」清空
- dashboard.md 同步 Epic 进度

#### 5.3 IntegAgent 阈值检查

计算进度是否跨过 20%/40%/60%/80%/100% 阈值：

```
旧%  = 完成前 / 总数 × 100
新%  = (完成前+1) / 总数 × 100
若 [20, 40, 60, 80, 100] 中任一阈值落在 (旧%, 新%] 区间
→ 触发 IntegAgent
```

**保底规则**（避免大 epic 触发过疏）：

若**连续 4 个 feature 完成后仍未触发 IntegAgent**，强制触发一次。

实现方式：Epic status.md 维护 `since_last_integ` 计数器：
- 触发 IntegAgent 后清零
- 每完成一个 feature 计数 +1
- 计数 ≥ 4 且本次未跨阈值时强制触发

**派发**（epic 文档内联，避免 IntegAgent 重读）：

```
Agent(
  subagent_type="integ-agent",
  description="Integration check at <N>% milestone for <epic-name>",
  prompt="""
  epic_name: <epic-name>
  epic_path: .spec/epics/<epic-name>/
  milestone: <N>%
  completed_features: [<feature list>]
  recent_features: [<recent feature list>]
  remaining_features: [<remaining feature list>]
  shared_context:
    epic_vision: |
      <vision.md 全文>
    epic_roadmap: |
      <roadmap.md 全文>
    epic_decisions: |
      <decisions.md 全文，无则空>
  """
)
```

#### 5.4 处理 IntegAgent 报告

Coordinator 阅读后：
- 🟢 集成一致 → 询问用户是否继续下一个 feature
- 🟡 漂移项 → 输出给用户，询问是否需要 **Coordinator 修订** roadmap
- 🔴 阻塞项 → 输出给用户，决定开 bugfix 流程修复 / 追加 feature task / 修订 roadmap

#### 5.5 询问下一个 feature

> "Feature [name] 已完成。下一个推进的 feature 是 [按依赖推荐]，是否开始？或调整 roadmap？"

---

### 步骤 6 — 决策记录（按需）🤖→👤

Epic 推进过程中遇到重大技术决策（影响多个 feature 的选型 / 架构 / 约定），Coordinator 直接编写 ADR 追加到 decisions.md：

**必读模板**：Read `.spec/examples/epics/decisions.md`（若存在；否则参照现有 ADR 格式）。

**编写约束**：
- 每条 ADR 含：编号 / 标题 / 状态 / 背景 / 选项 / 决策 / 理由 / 影响
- ADR 编号在 Epic 范围内单调递增
- 追加式写入（不覆盖历史 ADR）

Coordinator Edit / Write `.spec/epics/<epic-name>/decisions.md` → 输出新 ADR 要点 → 👤 用户确认。

---

### 步骤 7 — Epic 完结 🤖→👤

当 roadmap.md 中所有 feature 状态均为 ✅ 完成：

#### 7.1 完结总结

Coordinator 输出 Epic 完结总结：
- 完成的 feature 清单 + 关键产出
- 期间产生的 Bug（关联 bugs.md）
- 与初始 vision.md 的偏差说明（如有）
- 历次 IntegAgent 报告的关键发现

#### 7.2 可选：TestAgent 端到端测试

询问用户："是否对本 epic 跑完整端到端测试？"

用户确认 → 派发：

```
Agent(
  subagent_type="test-agent",
  description="Full epic E2E test for <epic-name>",
  prompt="""
  epic_name: <epic-name>
  epic_path: .spec/epics/<epic-name>/
  feature_list: [全部 feature]
  focus: <用户特别关心的场景，可选>
  service_url: http://localhost:<port>
  """
)
```

TestAgent 发现的 Bug 按标准流程开 bugfix；全部修复后再次 TestAgent → 全部通过后进入归档。

用户拒绝 → 跳过测试直接归档。

#### 7.3 归档

```bash
# 创建归档目录（首次执行 epic 完结时）
mkdir -p .spec/_archive
# 移动 epic 目录
mv .spec/epics/<epic-name> .spec/_archive/<epic-name>
```

同步操作：
- Epic status.md（已在归档目录里）保留作为该 epic 的历史快照
- dashboard.md「活跃 Epic」表移除该 epic 行
- dashboard.md「已归档 Epic」区追加

#### 7.4 询问经验教训

Coordinator 列出 epic 级值得记录的教训候选项 → 用户选择 → 写入 `.sdd/lessons/` 对应分类。

#### 7.5 提交

`git commit -m "feat(<epic-name>): epic 完结归档"`，合入步骤 7 中所有产生的文件变更。

---

## 四、规格变更

Epic 推进过程中 vision.md 或 roadmap.md 发生变更，遵循 [`spec-change.md`](../spec-change.md) 通用协议。**Coordinator 自行修订**（局部 Edit），不调子 Agent。

新增 feature 或调整顺序时，Coordinator **必须**先与用户对话确认改动方案，再修订 roadmap.md。**不得自行增删 feature 而不通过用户确认**。

**源文档不可改正文**：`sources/` 下的源文档副本是上游 verbatim 快照，**严禁改正文**。所有落地差异集中记入 `sources/README` 对齐表（见 [`alignment-protocol.md`](../alignment-protocol.md) §3/§8）。仅当用户在 epic 阶段**显式裁决并说明要改源文档来对齐**时，方可改源文档正文。vision/roadmap 修订后若影响对齐，应重派 `align-agent epic_align` 复核。上游源文档被修订时，重新 copy 覆盖副本 + 逐条复核对齐表。

---

## 五、Epic 与独立 Feature 的关系

**不是所有 feature 都必须属于某个 Epic**。零散的小功能开发，直接走 dev 流程即可，feature 的 product.md 顶部 `epic` 字段填 `—`，进度记录在 dashboard.md 的「当前活跃任务」区。

**独立 feature 升级为 Epic 的时机**：当发现一个"小功能"实际需要拆成多个 feature 才能完成，立即暂停 dev 流程，按本流程启动 Epic，将已有 feature 归入新 Epic。

---

## 六、关联文件

| 文件 | 说明 |
|------|------|
| `.sdd/dashboard.md` | 全局仪表板（活跃 Epic + 归档 Epic 列表） |
| `.spec/epics/[epic-name]/status.md` | Epic 级任务状态（活跃任务、中断栈、历史记录） |
| `.sdd/spec-change.md` | 规格变更通用协议 |
| `.sdd/interrupt.md` | 中断协议（Epic 可被中断，整个 Epic 视为顶层任务压栈） |
| `.claude/agents/integ-agent.md` | IntegAgent 系统提示词 |
| `.claude/agents/test-agent.md` | TestAgent 系统提示词（仅用户指定时调用） |
| `.spec/epics/[epic-name]/vision.md` | Epic 愿景（Coordinator 编写） |
| `.spec/epics/[epic-name]/roadmap.md` | Feature 清单与推进进度（Coordinator 编写） |
| `.spec/epics/[epic-name]/decisions.md` | ADR 决策记录（Coordinator 编写，按需追加） |
| `.spec/epics/[epic-name]/sources/` | **用户源文档 verbatim 副本 + README（对齐表）**——门禁强制，不可改正文 |
| `.spec/epics/[epic-name]/align-reports/` | align-agent 各 mode 落盘的对齐/漂移报告 |
| `.sdd/alignment-protocol.md` | 源文档门禁 / 权威模型 / 漂移处置权威定义 |
| `.claude/agents/align-agent.md` | AlignAgent 系统提示词（gate_check / epic_align / feature_align / impl_align） |
| `.spec/_archive/[epic-name]/` | 已完结 epic 归档目录 |
| `.spec/examples/epics/` | Epic 文档格式示例（含 sources-README.md / alignment.md，Coordinator 编写规格前必读） |
