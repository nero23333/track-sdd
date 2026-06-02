# 重构流程（refactor.md）— Coordinator 编排手册

> 适用场景：在不改变对外行为的前提下，改善代码结构、消除技术债务
> 参照规范：根目录 `.claude/CLAUDE.md`
> 进度记录：`.sdd/dashboard.md` + 所属 epic 的 `.spec/epics/[name]/status.md`（若关联）
> 状态枚举：🔄 进行中 / ⏸ 暂停 / ⏳ 待验收 / ✅ 完成 / ❌ 已放弃 / ↩ 返工中
> 关联协议：[`spec-change.md`](../spec-change.md)、[`interrupt.md`](../interrupt.md)、[`infra-prereq.md`](../infra-prereq.md)

> **Coordinator 的全部职责**：① 初始上下文加载；② 与用户对话采集重构目标、写 spec；③ 派发子 Agent；④ 转发用户回复给阻塞中的子 Agent；⑤ 维护状态（dashboard / status）；⑥ git 提交。所有汇总、引导、验收清单由子 Agent 完成。

---

## 流程图

```
0. 上下文加载 🤖
        ↓
1. 重构目标确认 👤
        ↓
2. 重构前备份 🤖（git tag）
        ↓
3. Coordinator 编写 proposal.md → 👤
        ↓
4. Coordinator 编写 tasks.md（含基础设施前置依赖 + frontmatter 策略）→ 👤
        ↓
4.5 编码前基础设施核对 👤
        ↓
4.8 派发前分析（Coordinator 自执行）
        ↓
5. DevAgent 按 DAG Layer 批量派发（按批次推进）
        ↓
6. ReviewAgent 评审 🤖（重点：对外行为等价性）
   （❌ 阻塞 → 返回步骤 5）
        ↓
7. 流程推演 🤖（重点：行为等价性逐路径对比）
        ↓
7.5 自检前基础设施核对 👤
        ↓
8. TestAgent 生成行为等价性测试引导 🤖
        ↓
8.5 实现结果确认 👤
        ↓
8.7 文档同步 🤖→👤
        ↓
9. 代码提交 🤖 → status: ⏳ 待验收
        ↓
9.7 验收前基础设施核对 👤
        ↓
10. TestAgent 生成验收引导（含历史回归 + 回退方式）🤖 → 用户验收 👤
    → status: ✅ 完成
```

---

## 步骤详情

### 步骤 0 — 上下文加载 🤖（Coordinator）

1. 已加载根 `.claude/CLAUDE.md`
2. Read `.sdd/dashboard.md` + 关联 epic status.md（若有）
3. **扫描历史 Bug**：在 `.sdd/bugs.md` 中检索重构涉及模块的历史 Bug；**重构最容易触发回归**，必须提前掌握
4. Read `.sdd/lessons/index.md`，按重构模块选读分类文件
5. 处理中断栈

---

### 步骤 1 — 重构目标确认 👤

Coordinator 与用户对话采集：
- **为什么重构**（现状问题：可读性 / 性能 / 模块边界 / 技术债务）
- **期望达到什么效果**（目标状态 + 验收标准）

整理为 `user_summary`。

---

### 步骤 2 — 重构前备份 🤖

Coordinator 执行（不调 Agent）：

```powershell
git tag refactor/[name]-before
```

在 dashboard.md / Epic status.md 的「Stash 标记」字段记录 tag 名称。告知用户"如需回退执行 `git checkout refactor/[name]-before`"。

---

### 步骤 3 — Coordinator 编写 proposal.md → 👤

#### 3.1 必读模板（硬约束）

Read `.spec/examples/refactor/proposal.md`。

#### 3.2 编写约束

- 明确"重构范围 / 改动点 / 风险点"三段
- **风险点段落必须列出"哪些路径最容易在重构中出现行为偏差"**
- 必须含"现有问题清单 + 技术债务评估 + 对外行为等价性边界"

#### 3.3 编写流程

1. Coordinator 主动 Read 涉及模块的代码（理解现状）、Grep 相关引用（评估改动面）
2. Write `.spec/refactor/<name>/proposal.md`
3. 输出关键决策 + 风险点
4. 👤 用户确认 → 步骤 4

> Coordinator 本步骤读取的代码上下文将通过 `shared_context` 内联给 DevAgent。

---

### 步骤 4 — Coordinator 编写 tasks.md → 👤

#### 4.1 必读模板

Read `.spec/examples/refactor/tasks.md`。

#### 4.2 任务设计硬约束

适用 dev.md 步骤 4.2 同样的硬约束（参 `.claude/CLAUDE.md` 第十一节）：
- 横切优先（按重构模块/业务边界切，不按层切）
- **单模块 Task**（禁止跨模块 Task）
- DAG 至少一层并行（独立模块重构时）
- 每个 Task 默认 = 1 subtask

**重构特有**：按批次（Layer）组织，每批可独立验证行为等价；DDL/Entity Task 必须单独成 Task（仅用于隔离 APT 字段常量风险，由验收阶段重启服务验证）。

#### 4.3 tasks.md frontmatter

```yaml
---
parallel_layers:
  - [Task 1, Task 2]              # 独立模块的重构并行
  - [Task 3]                      # 依赖前层产出的整合 Task
---
```

**APT 字段常量风险**：DDL 变更后字段常量需重启服务重新生成；DevAgent 在 Task 报告"APT 字段常量风险"段会标注，由用户在验收阶段步骤 8/10 重启服务时一并解决。

#### 4.4 基础设施前置依赖

**重构常见的基础设施依赖**：
- 表结构调整 → `db-schema` / before-coding
- 模块路径变更导致配置项 key 变化 → `config` / before-self-check
- MQ 资源命名调整 → `mq` / before-self-check

#### 4.5 编写流程

1. Write `.spec/refactor/<name>/tasks.md`
2. **DAG 并行性自检** + **单模块自检**（同 dev.md 步骤 4.5）
3. 输出任务清单 + 策略字段 + 基础设施前置依赖
4. 👤 用户确认 → 步骤 4.5

---

### 步骤 4.5 — 编码前基础设施核对（按需 👤）

同 dev.md 步骤 4.5：清单为空时**静默跳过**，有项时 👤 逐项确认。**重构特别注意**：表结构变更需要在 APT 重新生成前完成 DDL，否则编译期失败。

---

### 步骤 4.8 — 派发前分析（Coordinator 自执行，不调 Agent）

**目的**：整理共享上下文、确认 DAG / 编译策略。

#### 4.8.1 解析 tasks.md frontmatter

Read tasks.md frontmatter，确认 `parallel_layers`。

#### 4.8.2 整理共享上下文

Coordinator 内存中已有 proposal.md / tasks.md 全文。补充：

1. **module_claude_md_map**：扫描 tasks.md 涉及的 unique module_hint，Read 对应 `<module>/.claude/CLAUDE.md`
2. **loaded_lessons**：按 tasks.md 内容 + `flow_type=refactor` 匹配 triggers → Read 命中分类完整文件
3. **related_bugs**：步骤 0 已扫描历史 Bug，按重构涉及模块筛出全部历史 Bug 摘要（**重构最易触发已修复 Bug 复发**，覆盖范围要宽）

---

### 步骤 5 — DevAgent 按 DAG Layer 批量派发 🤖

**派发粒度：Task 级**。同 Layer 内不同 module_hint 并行；同 module_hint 串行。

```
for Layer in parallel_layers:
  执行依赖检查（同 dev.md 步骤 5.0）
  按 module_hint 分组；跨模块并行，同模块串行
  
  Agent(
    subagent_type="dev-agent",
    description="Refactor <name> Task <N>",
    prompt="""
    flow_type: refactor
    name: <refactor-name>
    tasks_path: .spec/refactor/<name>/tasks.md
    task_index: Task <N>
    subtasks: [...]
    module_hint: <主要模块>
    report_path: .spec/refactor/<name>/dev-reports/task-<N>.md
    shared_context:
      proposal_spec: | ...
      module_claude_md: | ...
      loaded_lessons: | ...
      related_bugs: | ...
    
    硬约束：保持对外行为完全等价。不引入新功能、不修复无关 Bug。
    发现顺手想改的问题，记录到 tasks.md 末尾的「待办」区。
    """
  )
  
  接收一行返回（同 dev.md 5.1）
```

**按批次（Layer）推进**：每个 Layer 完成后 Coordinator 可选择立即跑步骤 6-7（小批评审 + 推演），或所有 Layer 完成后统一进入步骤 6+7。

---

### 步骤 6+7 — ReviewAgent + WalkthroughAgent 并行派发 🤖

单条 message 内同时调用：

```
Agent(subagent_type="review-agent",
  prompt="""
  mode: auto
  scope: refactor
  name: <refactor-name>
  diff_source: working
  module_hint: <主要模块>
  spec_refs: [.spec/refactor/<name>/tasks.md]
  report_path: .spec/refactor/<name>/review-reports/<timestamp>.md
  shared_context:
    proposal_spec: | ...
    module_claude_md: | ...
    loaded_lessons: | ...
  
  重构评审重点：对外行为等价性、未无意改变边界条件 / 异常处理、未引入 proposal.md 范围之外的改动。
  """)

Agent(subagent_type="walkthrough-agent",
  prompt="""
  flow_type: refactor
  name: <refactor-name>
  module_hint: <主要模块>
  diff_summary: | <聚合 DevAgent 报告>
  report_path: .spec/refactor/<name>/walkthrough.md
  shared_context:
    proposal_spec: | ...
    module_claude_md: | ...
    loaded_lessons: | ...
    related_bugs: | ...
  
  重构推演重点：逐路径对比重构前后行为；proposal.md 标注的高风险路径必查。
  """)
```

两个 Agent 各返回一行摘要 + 路径，Coordinator 直接转述给用户。❌ 阻塞 → 整理为修复指令重派 DevAgent。

---

### 步骤 7.5 — 自检前基础设施核对（按需 👤）

同 dev.md 步骤 7.5：清单为空时**静默跳过**，有项时 👤 逐项确认。

---

### 步骤 8 — TestAgent 生成行为等价性测试引导 🤖

Coordinator 派发 TestAgent（scope=refactor-test-guide）：

```
Agent(
  subagent_type="test-agent",
  description="Generate refactor test guide for <name>",
  prompt="""
  scope: refactor-test-guide
  name: <refactor-name>
  module_hint: <主要模块>
  report_path: .spec/refactor/<name>/test-guide.md
  spec_refs: [.spec/refactor/<name>/proposal.md, .spec/refactor/<name>/tasks.md]
  shared_context:
    proposal_spec: | <proposal.md 全文，含高风险路径标注>
    module_claude_md: | ...
    related_bugs: | <重构涉及模块的历史 Bug 摘要>
  rollback_tag: refactor/<name>-before
  """
)
```

TestAgent 在引导中特化"行为等价性"段落（逐路径列重构前预期 vs 重构后预期），并在「已知限制」段列出回退方式 `git checkout refactor/<name>-before`。

返回一行 → Coordinator 转述路径。用户照引导验证。

---

### 步骤 8.5 — 实现结果确认 👤

Coordinator 仅列出 `.spec/refactor/<name>/dev-reports/` / `walkthrough.md` / `test-guide.md` 路径 + tasks.md 末尾「待办」区位置。用户阅文件确认。

---

### 步骤 8.7 — 文档同步（按需 🤖→👤）

重构原则上不改对外行为，但以下仍需同步（任一 yes → 涉及；全部 no → **静默跳过**）：
- 模块路径 / 类名 / 方法名被外部引用的标识符变化
- 配置项 / 环境变量调整
- 部署或集成方式变化

---

### 步骤 9 — 代码提交 🤖

Coordinator 执行（PowerShell git）：
1. 提交信息：`refactor(<scope>): <描述>`
2. 包含 dev-reports / review-reports / walkthrough.md / test-guide.md 一并提交
3. 更新 Epic status.md（或 dashboard.md）状态 → ⏳ 待验收
4. 进入步骤 9.7

---

### 步骤 9.7 — 验收前基础设施核对（按需 👤）

清单为空时**静默跳过**，有项时 👤 逐项确认；用户跳过的项将由 TestAgent 在步骤 10 验收引导"已知限制"中列出。

---

### 步骤 10 — TestAgent 生成验收引导 🤖

Coordinator 派发 TestAgent（scope=refactor-acceptance），传入历史回归 + 回退方式：

```
Agent(
  subagent_type="test-agent",
  description="Generate acceptance guide for refactor <name>",
  prompt="""
  scope: refactor-acceptance
  name: <refactor-name>
  module_hint: <主要模块>
  report_path: .spec/refactor/<name>/acceptance-guide.md
  spec_refs: [.spec/refactor/<name>/proposal.md]
  skipped_infra_items: [<步骤 9.7 用户跳过项>]
  rollback_tag: refactor/<name>-before
  shared_context:
    proposal_spec: | ...
    module_claude_md: | ...
    related_bugs: |   # 重构涉及模块的所有历史 Bug 摘要
    regression_items: |   # 受影响 feature 的 regression.md 合并
  """
)
```

TestAgent 整合所有项写验收引导到 `report_path`，特别突出：
- **行为等价性逐路径核对**（覆盖原有所有功能路径，重点 proposal.md 高风险路径）
- **历史回归项**（重构最易触发已修复 Bug 复发）
- **回退方式** `git checkout refactor/<name>-before`
- **Bug 报告模板含"重构前 vs 重构后"字段**

返回一行 → Coordinator 转述路径。

**测试中发现行为不等价**：
- 不阻塞 → 记录到「关联 Bug」区，继续
- 阻塞且可修复 → 立即开 bugfix 流程
- 阻塞且不可修复 → 用户执行回退 + Coordinator 在 dashboard / Epic status 记录失败原因

**验收通过后**（Coordinator 收尾）：

1. 确认「关联 Bug」区所有 bug 已登记到 `.sdd/bugs.md`
2. 若重构触发某 ✅ 已修复 Bug 复发，bugfix 流程已将其状态改 🔁，建议在 lessons 记录
3. 在 tasks.md 末尾追加「## 基础设施变更最终状态」
4. 更新 Epic status.md / dashboard.md → ✅ 完成
5. 历史记录写入，「关联 Bug」列填全部编号
6. 清空「关联 Bug」区
7. 删除备份 tag（可选，PowerShell）：`git tag -d refactor/[name]-before`
8. 经验教训收集 🤖→👤
9. 提交所有剩余文件变更：`docs(<scope>): 更新 [refactor-name] 验收文档`

---

## 规格变更协议

重构方案中途调整时遵循 [`spec-change.md`](../spec-change.md)。**Coordinator 自行修订** proposal.md「重构方案」段落（局部 Edit），不调子 Agent。

---

## 关联文件

| 文件 | 说明 |
|------|------|
| `.sdd/dashboard.md` | 全局仪表板（含备份 tag 名称） |
| `.sdd/bugs.md` | 历史 Bug 全局索引，步骤 0 / 4.8 / 9.5 / 10 强制读写 |
| `.sdd/lessons/*.md` | 经验教训库（步骤 0 / 4.8 / 6 查阅，步骤 10 收尾追加） |
| `.sdd/spec-change.md` | 规格变更通用协议 |
| `.sdd/infra-prereq.md` | 基础设施前置依赖协议 |
| `.sdd/interrupt.md` | 中断和恢复协议 |
| `.claude/agents/dev-agent.md` / `review-agent.md` / `walkthrough-agent.md` / `test-agent.md` | 子 Agent |
| `.claude/skills/api-test/` / `db-query/` / `snowflake-id/` / `bcrypt-hash/` | Skills |
| `.spec/refactor/[refactor-name]/proposal.md` / `tasks.md` | Coordinator 编写 |
| `.spec/refactor/[refactor-name]/dev-reports/task-N.md` | DevAgent 产出 |
| `.spec/refactor/[refactor-name]/review-reports/<ts>.md` | ReviewAgent 产出 |
| `.spec/refactor/[refactor-name]/walkthrough.md` | WalkthroughAgent 产出 |
| `.spec/refactor/[refactor-name]/test-guide.md` | TestAgent 产出（步骤 8） |
| `.spec/refactor/[refactor-name]/acceptance-guide.md` | TestAgent 产出（步骤 10） |
| `.spec/refactor/[refactor-name]/test-reports/<ts>.md` | api-test Skill 产出 |
| `.spec/features/[feature-name]/regression.md` | 受影响 feature 的回归测试点 |
| `.spec/examples/refactor/` | 各文档的格式示例（Coordinator 编写规格前必读） |
