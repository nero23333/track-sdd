# 开发流程（dev.md）— Coordinator 编排手册

> 适用场景：新功能开发（单 feature；多 feature 协同走 [epic.md](epic.md)）
> 参照规范：根目录 `.claude/CLAUDE.md`
> 进度记录：`.sdd/dashboard.md` + `.spec/epics/[name]/status.md`（若属于 epic）
> 状态枚举：🔄 进行中 / ⏸ 暂停 / ⏳ 待验收 / ✅ 完成 / ❌ 已放弃 / ↩ 返工中
> 关联协议：[`spec-change.md`](../spec-change.md)、[`interrupt.md`](../interrupt.md)、[`infra-prereq.md`](../infra-prereq.md)、[`alignment-protocol.md`](../alignment-protocol.md)

> **源文档对齐（仅属 epic 的 feature）**：本 feature 若属于某 epic，则其文档与实现必须对齐 epic 源文档，**新增两道对齐校验**——步骤 3.5（feature_align，编码前）+ 步骤 7.6（impl_align，编码后）。零散 feature 不触发（无源文档可对）。详见 [`alignment-protocol.md`](../alignment-protocol.md)。

> **本文件是 Coordinator 的编排清单**。
>
> **Coordinator 的全部职责**：① 初始上下文加载；② 与用户对话采集需求、写 spec 文档；③ 派发子 Agent；④ 转发用户回复给阻塞中的子 Agent；⑤ 维护状态文件（dashboard / status / bugs 索引）；⑥ git 提交。
>
> **Coordinator 不做**：汇总子 Agent 报告、输出测试或验收引导、整合回归项、二次复述子 Agent 详细内容。所有这些由子 Agent 自己完成并写文件。

---

## 流程图

```
0. 上下文加载 🤖（Coordinator）
        ↓
   spec 齐全？
   ├── 是 → 复述任务范围 👤 → 步骤 4.5
   └── 否 → 即兴启动（步骤 1-4）
        ↓
1. 需求确认 👤
        ↓
2. Coordinator 编写 product.md → 👤
        ↓
3. Coordinator 编写 technical.md → 👤
        ↓
3.5 Feature 对齐校验（align-agent feature_align）🤖→👤　【仅属 epic 的 feature】
        ↓
4. Coordinator 编写 tasks.md → 👤
        ↓
4.5 编码前基础设施核对 👤（暂停点 1：before-coding）
        ↓
4.8 派发前分析（Coordinator 整理 shared_context）
        ↓
5. DevAgent 按 DAG Layer 批量派发 🤖
   → Task 报告写入 .spec/features/<name>/dev-reports/task-N.md
        ↓
6+7. ReviewAgent 🤖 || WalkthroughAgent 🤖（并行派发）
     → 各自报告写文件
     （任一 ❌ 阻塞 → 返回步骤 5）
        ↓
7.5 自检前基础设施核对 👤（暂停点 2：before-self-check）
        ↓
7.6 实现对齐校验（align-agent impl_align）🤖→👤　【仅属 epic 的 feature】
    └── 🔴 漂移 → 处置决策树（待处置漂移阻断 feature 收尾）
        ↓
8. TestAgent 生成手动测试引导 🤖
   → .spec/features/<name>/test-guide.md
   → Coordinator 转述路径，用户照引导手动测试
        ↓
8.5 实现结果确认 👤（由 Coordinator 仅列出 dev-reports 目录索引）
        ↓
8.7 文档同步 🤖→👤
        ↓
9. 代码提交 🤖 → status: ⏳ 待验收
        ↓
9.7 验收前基础设施核对 👤（暂停点 3：before-acceptance）
        ↓
10. TestAgent 生成验收引导 🤖（整合历史回归 + 已知限制）
    → .spec/features/<name>/acceptance-guide.md
    → 用户照引导验收
        ↓
    若属于 epic 且跨过 20%/40%/60%/80%/100% 进度阈值
    → IntegAgent 集成审查 🤖
        ↓
    收尾 → status: ✅ 完成
```

---

## 步骤详情

### 步骤 0 — 上下文加载 🤖（Coordinator）

1. 已加载根 `.claude/CLAUDE.md`（会话启动时自动加载）
2. Read `.sdd/dashboard.md` 确认全局状态
3. 若 dashboard 有活跃 Epic 且本 feature 属于该 epic：Read `.spec/epics/[epic]/status.md` + `roadmap.md`
4. Read `.sdd/bugs.md` 索引，识别本 feature 同模块的历史 Bug
5. Read `.sdd/lessons/index.md`，按本任务模块选读 1-2 个分类文件
6. 检查 `.spec/features/[name]/` 是否存在文档
7. 输出本次任务相关历史风险提示 + 等待用户确认

**spec 齐全** → 复述任务范围 + 历史风险点 → 👤 确认 → 跳到步骤 4.5
**spec 缺失** → 进入步骤 1 即兴启动

---

### 步骤 1-3 — 需求确认 + 编写 product.md + technical.md

Coordinator 与用户多轮对话采集需求、Read 现有代码建立上下文、写规格文档；每份文档完成后等待 👤 确认。读取的代码上下文保留在内存中，将通过 `shared_context` 在步骤 5 内联传给 DevAgent。

**约束**：
- 写文档前先 Read 对应 `.spec/examples/features/*` 模板
- product.md 不写技术细节
- technical.md 引用的类必须 Grep 确认存在

---

### 步骤 3.5 — Feature 对齐校验（align-agent feature_align）🤖→👤【仅属 epic 的 feature】

**仅当本 feature 属于某 epic 时执行**；零散 feature 静默跳过。

product.md + technical.md 确认后，派 `align-agent`（mode=feature_align）核验"feature 文档 ↔ epic roadmap ↔ 源文档"无漂移——确保本 feature 及后续 feature 能按计划拼出功能完全体。

```
Agent(
  subagent_type="align-agent",
  description="Feature alignment check for <name>",
  prompt="""
  mode: feature_align
  epic_name: <epic-name>
  feature_name: <feature-name>
  report_path: .spec/epics/<epic-name>/align-reports/<feature>-feature-align-<ts>.md
  prev_report_path: <同 feature 上一份 feature-align 报告，可空>
  shared_context:
    source_docs: | <sources/ 源文档全文或节选 + 出处索引>
    alignment_table: | <sources/README 对齐表 + decisions.md 摘要>
    epic_roadmap: | <roadmap.md 全文>
    feature_product: | <product.md 全文>
    feature_technical: | <technical.md 全文>
  """
)
```

align-agent 返回一行 + 路径。Coordinator **只转述路径，零总结零概括**。

**处置**（按 alignment-protocol §6 决策树）：
- 🟢 → 步骤 4
- 🟡 → 用户判断是否登记
- 🔴 漂移 → 用户裁决：修正回归（局部修订 product/technical 走 spec-change 后重派 feature_align）/ 接受漂移（用户显式裁决 → 登记 ADR 或对齐表一行 → 处置态「已裁决接受」）

> Coordinator 不替用户裁决、不无裁决放过 🔴、不展开报告内容。

---

### 步骤 4 — Coordinator 编写 tasks.md → 👤

#### 4.1 必读模板

Read `.spec/examples/features/tasks.md`。

#### 4.2 任务设计硬约束

参 `.claude/CLAUDE.md` 第十一节：横切优先、单模块 Task、DAG 至少一层并行、每个 Task 默认 = 1 subtask。

模块标签：`[BE]` / `[BE/<sub>]` / `[FE-portal]` / `[FE-portal/<feature>]` / `[FE-admin]` / `[FE-admin/<feature>]` / `[FE-desktop]`。

#### 4.3 tasks.md frontmatter

```yaml
---
parallel_layers:
  - [Task 1, Task 2, Task 3]   # Layer 0
  - [Task 4, Task 5, Task 6]   # Layer 1
---
```

#### 4.4 基础设施前置依赖

tasks.md 顶部必含「## 基础设施前置依赖」段落（详见 `.sdd/infra-prereq.md`）。无依赖时明确写"本次任务无基础设施前置依赖"。

#### 4.5 自检 + 用户确认

- DAG 并行性自检：parallel_layers 至少一层 ≥2 Task
- 单模块自检：每 Task 仅含一种 tag
- Tag 格式自检
- 同物理模块并行项必须有"业务独立性证据"注释

👤 用户确认 → 步骤 4.5

---

### 步骤 4.5 — 编码前基础设施核对（按需 👤）

抽 `before-coding` 项。清单为空 → 静默跳过；有项 → 👤 逐项确认。

---

### 步骤 4.8 — 派发前分析（Coordinator 整理 shared_context）

Coordinator 在内存中已有 product.md / technical.md / tasks.md 全文。补充：

1. **module_claude_md_map**：扫 tasks.md 的 module_hint，Read 每个 `<module>/.claude/CLAUDE.md`
2. **loaded_lessons**：按 tasks.md 内容 + `flow_type=dev` 匹配 triggers，Read 命中分类完整文件
3. **related_bugs**：从 bugs.md 筛同 feature/epic 全部 Bug + 同模块历史 Bug

确认产出目录已存在：`.spec/features/<name>/dev-reports/`、`review-reports/`、`test-reports/`。

---

### 步骤 5 — DevAgent 按 DAG Layer 批量派发 🤖

派发粒度：**Task 级**。同 Layer 内按物理模块边界判定并行性。

#### 5.0 派发前依赖检查

确认当前 Layer 所有前置 Layer 的 Task 均已完成（tasks.md 中状态为 `[x]`）。任一前置未完成 → 暂停，向用户报告。

#### 5.1 派发循环

```
for Layer in parallel_layers:
  执行 5.0 依赖检查
  按 module_hint 分组：同模块串行 / 跨模块并行

  Agent(
    subagent_type="dev-agent",
    description="Implement <name> Task <N>",
    prompt="""
    flow_type: dev
    name: <feature-name>
    tasks_path: .spec/features/<name>/tasks.md
    task_index: Task <N>
    subtasks:
      - index: "N.1"
        content: "<子任务原文>"
    module_hint: <top>
    submodule_hint: <sub，可选>
    report_path: .spec/features/<name>/dev-reports/task-<N>.md
    shared_context:
      product_spec: |
        <product.md 全文>
      technical_spec: |
        <technical.md 全文>
      module_claude_md: |
        <对应模块 CLAUDE.md 全文>
      loaded_lessons: |
        <命中 lesson 全文>
      related_bugs: |
        <历史 Bug 摘要>
    """
  )
```

接收 DevAgent 一行返回：
- ✅ 完成 → 记录报告路径
- ⏸ 阻塞 → 把 BLOCKED 体的 `need_from_user` + `resume_with` 原样转述用户 → 收到 `resume_payload` 重派
- ❌ 中止 → 与用户对接，必要时修订 technical.md / tasks.md

Coordinator **仅转述报告路径给用户**，不展开报告内容。

#### 5.2 module_hint 推导

按 tag 顶层映射到项目实际的物理模块（如 `<backend>` / `<frontend-portal>` / `<frontend-admin>` / `<desktop>`）。

所有 Layer 完成 → 步骤 6+7（并行派发）。

---

### 步骤 6+7 — ReviewAgent + WalkthroughAgent 并行派发 🤖

**关键**：在**同一条 message** 内同时调用两个 Agent。

```
Agent(subagent_type="review-agent",
  prompt="""
  mode: auto
  scope: feature
  name: <feature-name>
  diff_source: working
  module_hint: <主要模块>
  spec_refs: [.spec/features/<name>/tasks.md]
  report_path: .spec/features/<name>/review-reports/<timestamp>.md
  shared_context:
    product_spec: | ...
    technical_spec: | ...
    module_claude_md: | ...
    loaded_lessons: | ...
  """)

Agent(subagent_type="walkthrough-agent",
  prompt="""
  flow_type: dev
  name: <feature-name>
  module_hint: <主要模块>
  diff_summary: |
    <Coordinator 聚合的 DevAgent 报告变更文件 + 关键方法>
  report_path: .spec/features/<name>/walkthrough.md
  shared_context:
    product_spec: | ...
    technical_spec: | ...
    module_claude_md: | ...
    loaded_lessons: | ...
    related_bugs: | ...
  """)
```

两个 Agent 各自返回一行摘要 + 路径。Coordinator 直接转述：

```
📋 Review 报告: <path>
📋 Walkthrough 报告: <path>
```

- 任一 ❌ 阻塞 → Coordinator 把对应文件中阻塞项段落整理为"DevAgent 修复指令"重派 DevAgent
- 全 🟢 / 🟡 → 步骤 7.5

---

### 步骤 7.5 — 自检前基础设施核对（按需 👤）

抽 `before-self-check` 项。清单为空 → 静默跳过；有项 → 👤 逐项确认。

---

### 步骤 7.6 — 实现对齐校验（align-agent impl_align）🤖→👤【仅属 epic 的 feature】

**仅当本 feature 属于某 epic 时执行**；零散 feature 静默跳过。

全部 task 完成 + ReviewAgent + WalkthroughAgent 跑完后，派 `align-agent`（mode=impl_align）核验"实现 ↔ feature 文档 ↔ epic ↔ 源文档"无漂移——确保实现兑现承诺、不范围蔓延、不漏能力。

```
Agent(
  subagent_type="align-agent",
  description="Implementation alignment check for <name>",
  prompt="""
  mode: impl_align
  epic_name: <epic-name>
  feature_name: <feature-name>
  report_path: .spec/epics/<epic-name>/align-reports/<feature>-impl-align-<ts>.md
  prev_report_path: <同 feature 上一份 impl-align 报告，可空>
  shared_context:
    source_docs: | <sources/ 源文档全文或节选 + 出处索引>
    alignment_table: | <sources/README 对齐表 + decisions.md 摘要>
    epic_roadmap: | <roadmap.md 全文>
    feature_product: | <product.md 全文>
    feature_technical: | <technical.md 全文>
    diff_summary: | <Coordinator 聚合的 DevAgent 报告变更文件 + 关键方法签名 + 调用关系>
    prev_pending: | <上一份 impl-align 报告的「待处置」🔴 列表，可空>
  """
)
```

align-agent 返回一行 + 路径。Coordinator **只转述路径，零总结零概括**，让用户自行查阅报告（确保用户对功能落地全程把控）。

**处置**（按 alignment-protocol §6 决策树）：
- 🟢 → 步骤 8
- 🟡 → 用户判断是否登记
- 🔴 漂移 → 用户裁决：修正回归（重派 dev-agent / 必要时开 bugfix → 处置态「已修正」）/ 接受漂移（用户显式裁决 → 登记 ADR 或对齐表一行 → 处置态「已裁决接受」）

> **收尾硬阻断**：impl_align 报告中只要存在 `待处置` 的 🔴，本 feature **不允许进入 ✅ 完成**（见步骤 10 收尾）。漂移不处置，feature 结不了案。

> Coordinator 不替用户裁决、不无裁决放过 🔴、不展开报告内容。

---

### 步骤 8 — TestAgent 生成手动测试引导 🤖

Coordinator 派发 TestAgent（scope=feature-test-guide）：

```
Agent(
  subagent_type="test-agent",
  description="Generate test guide for <name>",
  prompt="""
  scope: feature-test-guide
  name: <feature-name>
  module_hint: <主要模块>
  report_path: .spec/features/<name>/test-guide.md
  spec_refs: [.spec/features/<name>/tasks.md]
  shared_context:
    product_spec: | <product.md 全文>
    technical_spec: | <technical.md 全文>
    module_claude_md: | <模块 CLAUDE.md>
    related_bugs: |
  """
)
```

TestAgent 内部完成：
- 环境就绪检查（调 api-test ping）
- DB 数据就绪检查（调 db-query 抽查 test-data-<name>.sql 是否执行）
- 缺数据 → 抛阻塞让用户执行 SQL（或生成补充脚本）
- 写「手动测试引导」到 `report_path`

返回 Coordinator 一行：`test: 引导已生成, 路径: <report_path>`

Coordinator 转述路径给用户，**不展开引导内容**。

**用户阅读引导后**：
- 自行手动测试 → 通过即进入 8.5
- 要求 AI 协助某接口 → Coordinator 用 `resume_payload="测试 X 接口 ..."` 重派 TestAgent

**子 Agent 阻塞中转**：TestAgent 抛 BLOCKED → Coordinator 原样转述 `need_from_user` + `resume_with` → 收到用户回复后重派。

---

### 步骤 8.5 — 实现结果确认 👤

Coordinator 仅列出：
- `.spec/features/<name>/dev-reports/` 目录索引（文件名清单）
- `.spec/features/<name>/walkthrough.md` 路径
- `.spec/features/<name>/test-guide.md` 路径

用户阅文件后确认进入 8.7。

---

### 步骤 8.7 — 文档同步（按需 🤖→👤）

3 项 checklist：API 变更？字段增删改？行为逻辑变化？
任一 yes → 涉及 → 更新对外文档 → 👤 确认 → 步骤 9
全 no → 静默跳过

---

### 步骤 9 — 代码提交 🤖

Coordinator 执行（PowerShell git）：
1. `git add ...; git commit -m "feat(<scope>): <描述>"`
2. **包含产出物**：dev-reports / review-reports / walkthrough.md / test-guide.md 一并提交
3. 更新 Epic status.md → ⏳ 待验收 + dashboard.md 同步
4. 进入步骤 9.7

---

### 步骤 9.7 — 验收前基础设施核对（按需 👤）

抽 `before-acceptance` 项。清单空 → 静默跳过；有项 → 👤 逐项确认；用户跳过的项由 TestAgent 在步骤 10 验收引导"已知限制"段统一列出。

---

### 步骤 10 — TestAgent 生成验收引导 🤖

Coordinator 派发 TestAgent（scope=feature-acceptance），传入历史回归项：

```
Agent(
  subagent_type="test-agent",
  description="Generate acceptance guide for <name>",
  prompt="""
  scope: feature-acceptance
  name: <feature-name>
  module_hint: <主要模块>
  report_path: .spec/features/<name>/acceptance-guide.md
  spec_refs: [.spec/features/<name>/tasks.md, .spec/features/<name>/regression.md]
  skipped_infra_items: [<步骤 9.7 用户跳过的项>]
  shared_context:
    product_spec: | ...
    technical_spec: | ...
    module_claude_md: | ...
    related_bugs: | <从 bugs.md 筛同 feature/epic/同模块>
    regression_items: | <从 .spec/features/<name>/regression.md（若存在）>
  """
)
```

TestAgent 内部完成：
- 整合历史回归用例
- 整合已知限制（跳过的基础设施项）
- 写「验收引导」到 `report_path`

返回一行 → Coordinator 转述路径给用户。

**用户验收过程**：
- 通过 → 进入收尾
- 要求 AI 协助 → Coordinator 重派 TestAgent 带 `user_request`
- 发现 Bug → 按 Bug 优先级处理（阻塞 → 立即开 bugfix 中断；不阻塞 → 记录到 Epic status.md「关联 Bug」区）

**验收通过后**（Coordinator 执行收尾，按顺序）：

0. **【仅属 epic 的 feature】对齐硬阻断检查**：核对本 feature 的 `impl_align` 报告——只要存在 `待处置` 的 🔴 漂移，**禁止进入 ✅ 完成**。Coordinator 转述待处置漂移路径，要求用户先按决策树处置（修正回归 / 显式裁决登记），处置后状态全部转为 `已修正` / `已裁决接受` 方可继续收尾。
1. 确认「关联 Bug」区所有 bug 都已登记到 `.sdd/bugs.md`
2. 本 feature 新 bug 标注「所属 Feature/Epic」
3. 把本次回归测试点写入 `.spec/features/[name]/regression.md`
4. 在 tasks.md 末尾追加「## 基础设施变更最终状态」
5. **若属于 epic**：更新 Epic status.md + roadmap.md + dashboard.md（含「待处置漂移数」字段，按 align-reports 汇总）
6. **若不属于 epic**：更新 dashboard.md
7. 清空 Epic status.md「关联 Bug」区
8. **经验教训收集** 🤖→👤
9. **IntegAgent 触发检查（仅 epic 内）** 🤖：跨过 20%/40%/60%/80%/100% 阈值时派发；IntegAgent 报告写入 `.spec/epics/<name>/integ-reports/<milestone>.md`，Coordinator 转述路径
10. 提交所有剩余文件变更：`docs(<scope>): 更新 [feature-name] 验收文档`

流程结束。

---

## 子 Agent 阻塞中转协议

子 Agent 返回 `⏸ BLOCKED` 时，Coordinator 操作：

```
1. 读取 BLOCKED 体的 reason / need_from_user / resume_with / detail_file
2. 把 need_from_user + resume_with 原样转述给用户（不省略、不改写、不展开 detail_file）
3. 等待用户回复
4. 用 resume_payload=<用户回复> 重派同一 Agent
```

Coordinator **不替代用户决策**，也**不展开 detail_file 内容**——用户需要详情自行查看文件。

---

## 规格变更协议

遵循 [`spec-change.md`](../spec-change.md)。dev 流程对应 `product.md` / `technical.md`，Coordinator 自行修订（局部 Edit）。

---

## 关联文件

| 文件 | 说明 |
|------|------|
| `.sdd/dashboard.md` / `.sdd/bugs.md` / `.sdd/lessons/index.md` | 全局状态与索引 |
| `.sdd/spec-change.md` / `interrupt.md` / `infra-prereq.md` | 通用协议 |
| `.claude/agents/dev-agent.md` | DevAgent |
| `.claude/agents/review-agent.md` | ReviewAgent |
| `.claude/agents/walkthrough-agent.md` | WalkthroughAgent |
| `.claude/agents/test-agent.md` | TestAgent（测试 / 验收引导生成） |
| `.claude/agents/integ-agent.md` | IntegAgent（epic 集成审查） |
| `.claude/agents/align-agent.md` | AlignAgent（feature_align / impl_align，仅属 epic 的 feature） |
| `.sdd/alignment-protocol.md` | 源文档对齐 / 漂移处置权威定义 |
| `.spec/epics/<epic>/align-reports/<feature>-*.md` | AlignAgent 产出（feature_align / impl_align 报告） |
| `.claude/skills/api-test/` / `db-query/` / `snowflake-id/` / `bcrypt-hash/` | Skills |
| `.spec/features/[name]/product.md` / `technical.md` / `tasks.md` | Coordinator 编写 |
| `.spec/features/[name]/dev-reports/task-N.md` | DevAgent 产出 |
| `.spec/features/[name]/review-reports/<ts>.md` | ReviewAgent 产出 |
| `.spec/features/[name]/walkthrough.md` | WalkthroughAgent 产出 |
| `.spec/features/[name]/test-guide.md` | TestAgent 产出（步骤 8） |
| `.spec/features/[name]/acceptance-guide.md` | TestAgent 产出（步骤 10） |
| `.spec/features/[name]/test-reports/<ts>.md` | api-test Skill 产出 |
| `.spec/features/[name]/regression.md` | 验收阶段追加 |
| `<backend>/sql/test-data-<name>.sql` | DevAgent 生成的测试数据 |
