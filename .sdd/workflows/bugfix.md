# Bug 修复流程（bugfix.md）— Coordinator 编排手册

> 适用场景：功能缺陷修复
> 参照规范：根目录 `.claude/CLAUDE.md`
> 进度记录：`.sdd/dashboard.md` + `.spec/epics/[name]/status.md`（若关联 epic）
> 全局 Bug 索引：`.sdd/bugs.md`（**步骤 0.5 / 9 / 9.5 强制读写**）
> 状态枚举：🔄 进行中 / ⏸ 暂停 / ⏳ 待验收 / ✅ 完成 / ❌ 已放弃 / ↩ 返工中
> 关联协议：[`spec-change.md`](../spec-change.md)、[`interrupt.md`](../interrupt.md)、[`infra-prereq.md`](../infra-prereq.md)

> **Coordinator 的全部职责**：① 初始上下文加载；② 与用户对话采集 Bug 信息、写 spec；③ 派发子 Agent；④ 转发用户回复给阻塞中的子 Agent；⑤ 维护状态（dashboard / status / **bugs.md**）；⑥ git 提交。所有汇总、引导、验收清单由子 Agent 完成。

---

## 路径分流

```
0. 上下文加载 🤖
   ↓
0.5 历史 Bug 检索 🤖→👤
   ↓
1. Bug 现象描述 👤（分配编号）
   ↓
2. Bug 复现路径确认 🤖
   ↓
3. Coordinator 编写 analysis.md → 👤
   ↓
   评估修复复杂度：
   ├── 标准路径：涉及 4+ 文件 / 跨模块 / DDL / i18n / MQ → 完整 10 步
   └── 快通道（≤ 3 文件、单模块、纯逻辑、无 DDL/i18n/MQ） → 简化路径
```

---

## 标准路径流程图

```
3. analysis.md → 👤
        ↓
4. tasks.md → 👤
        ↓
4.5 编码前基础设施核对 👤
        ↓
4.8 派发前分析
        ↓
5. DevAgent 按 DAG Layer 批量派发（报告写文件）
        ↓
6+7. ReviewAgent || WalkthroughAgent 并行派发（报告写文件）
   （❌ 阻塞 → 返回步骤 5）
        ↓
7.5 自检前基础设施核对 👤
        ↓
8. TestAgent 生成修复验证引导 🤖
        ↓
8.5 实现结果确认 👤
        ↓
8.7 文档同步 🤖→👤
        ↓
9. 代码提交 🤖 + 登记 bugs.md → status: ⏳ 待验收
        ↓
9.5 源 Feature 回写 🤖（若 trigger 指向某 feature）
        ↓
9.7 验收前基础设施核对 👤
        ↓
10. TestAgent 生成验收引导 🤖 → 用户验收 👤
    → bugs.md 置 ✅ → status: ✅ 完成
```

## 快通道流程图

```
3. analysis.md → 👤
   ↓
4. tasks.md → 👤
   ↓
5-7（合并）. DevAgent → ReviewAgent + WalkthroughAgent 并行
   ↓
8. TestAgent 生成修复验证引导 🤖
   ↓
9. 代码提交 + bugs.md 登记
   ↓
9.5 源 Feature 回写（若需）
   ↓
10. TestAgent 生成验收引导 🤖 → 用户验收 ✅
```

---

## 步骤详情

### 步骤 0 — 上下文加载 🤖

Read：CLAUDE.md / dashboard / 关联 epic status.md / **bugs.md 索引** / lessons index.md。处理中断栈。

---

### 步骤 0.5 — 历史 Bug 检索 🤖→👤

打断 A→B→A 回归循环的关键步骤。

Coordinator 在 `.sdd/bugs.md` 检索：
- 同模块历史 Bug（全状态）
- 关键词命中 Bug
- 同 Feature/Epic 全部 Bug

输出相似 Bug 表给用户判断：
- 复发 → 复用原编号，状态改 🔁，frontmatter 标 `is_recurrence: true`
- 关联但非复发 → 填 `caused_by` / `related_to`
- 无关联 → 全新 Bug

👤 确认后进入步骤 1。

---

### 步骤 1 — Bug 现象描述 👤

用户按格式描述（编号、现象、复现路径、频率、是否阻塞、环境）。Coordinator 在 `.sdd/bugs.md` 索引追加一行（🔄 修复中）。

**编号规则**：新 Bug = 当前最大编号 + 1；复发复用原编号。

---

### 步骤 2 — Bug 复现路径确认 🤖

Coordinator 自己读代码（或调 Explore agent 帮忙定位）。读取的代码上下文保留在内存中，将通过 `shared_context` 传给 DevAgent。

---

### 步骤 3 — Coordinator 编写 analysis.md → 👤

#### 3.1 必读模板

Read `.spec/examples/bugfix/analysis.md`。

#### 3.2 编写约束

- frontmatter 全部填：`bug_id` / `epic` / `feature` / `trigger` / `caused_by` / `related_to` / `is_recurrence`
- 必含：现象 / 复现 / 根因 / 修复方案 / 影响范围 / 回归测试点
- `is_recurrence=true` → 正文必有「上次修复为何失效」段落

#### 3.3 路径评估 5 项 checklist

| # | 检查项 |
|---|--------|
| 1 | 涉及文件数 ≤ 3 ？ |
| 2 | 单模块？ |
| 3 | 纯逻辑（无 DDL）？ |
| 4 | 不涉及 i18n？ |
| 5 | 不涉及 MQ？ |

全 yes → 快通道；任一 no → 标准；复发 Bug 强制标准。

👤 确认 → 步骤 4。

---

### 步骤 4 — Coordinator 编写 tasks.md → 👤

#### 4.1 必读模板

Read `.spec/examples/bugfix/tasks.md`。

#### 4.2 任务设计

同 dev.md 4.2 硬约束。

#### 4.3 tasks.md frontmatter

```yaml
---
parallel_layers:
  - [Task 1, Task 2]   # 若有多个独立修复点
---
```

#### 4.4 基础设施前置依赖

tasks.md 顶部必含「## 基础设施前置依赖」段。

#### 4.5 编写流程

修复范围严格限定 analysis.md 定义的修改点，不做范围外重构。👤 确认后：
- 标准路径 → 步骤 4.5
- 快通道 → 跳到步骤 5

---

### 步骤 4.5 — 编码前基础设施核对（按需 👤）

清单空 → 静默跳过；有项 → 👤 逐项确认。

---

### 步骤 4.8 — 派发前分析

Coordinator 整理 `shared_context`（analysis.md / 模块 CLAUDE.md / lessons / related_bugs）。准备 `.spec/bugfix/<bug-name>/dev-reports/` 目录。

---

### 步骤 5 — DevAgent 按 DAG Layer 批量派发 🤖

```
for Layer in parallel_layers:
  Agent(
    subagent_type="dev-agent",
    description="Fix <bug-name> Task <N>",
    prompt="""
    flow_type: bugfix
    name: <bug-name>
    tasks_path: .spec/bugfix/<bug-name>/tasks.md
    task_index: Task <N>
    subtasks: [...]
    module_hint: <主要模块>
    report_path: .spec/bugfix/<bug-name>/dev-reports/task-<N>.md
    shared_context:
      analysis_spec: | <analysis.md 全文>
      module_claude_md: | ...
      loaded_lessons: | ...
      related_bugs: | ...

    硬约束：修复范围严格限定 analysis.md，不做范围外重构。
    """
  )
```

DevAgent 一行返回 → Coordinator 记录路径。

---

### 步骤 6+7 — ReviewAgent + WalkthroughAgent 并行派发 🤖

单条 message 内同时调用：

```
Agent(subagent_type="review-agent",
  prompt="""
  mode: auto
  scope: bugfix
  name: <bug-name>
  diff_source: working
  module_hint: <主要模块>
  spec_refs: [.spec/bugfix/<bug-name>/tasks.md]
  report_path: .spec/bugfix/<bug-name>/review-reports/<timestamp>.md
  shared_context:
    analysis_spec: | ...
    module_claude_md: | ...
    loaded_lessons: | ...
  """)

Agent(subagent_type="walkthrough-agent",
  prompt="""
  flow_type: bugfix
  name: <bug-name>
  module_hint: <主要模块>
  diff_summary: | <聚合 DevAgent 报告>
  report_path: .spec/bugfix/<bug-name>/walkthrough.md
  shared_context:
    analysis_spec: | ...
    module_claude_md: | ...
    loaded_lessons: | ...
    related_bugs: | ...
  """)
```

**bugfix 评审重点**（ReviewAgent）：修复是否完整覆盖根因 / 是否引入新问题 / 影响范围可控。
**bugfix 推演重点**（WalkthroughAgent）：原 Bug 路径已修复 / 同路径无回归 / 历史 Bug 防御逻辑仍在。

Coordinator 接收两条一行摘要 + 路径，转述路径给用户。❌ 阻塞 → 整理修复指令重派 DevAgent。

---

### 步骤 7.5 — 自检前基础设施核对（按需 👤）

清单空 → 静默跳过。

---

### 步骤 8 — TestAgent 生成修复验证引导 🤖

Coordinator 派发 TestAgent（scope=bugfix-test-guide）：

```
Agent(
  subagent_type="test-agent",
  description="Generate test guide for <bug-name>",
  prompt="""
  scope: bugfix-test-guide
  name: <bug-name>
  module_hint: <主要模块>
  report_path: .spec/bugfix/<bug-name>/test-guide.md
  spec_refs: [.spec/bugfix/<bug-name>/tasks.md, .spec/bugfix/<bug-name>/analysis.md]
  shared_context:
    analysis_spec: | <analysis.md 全文>
    module_claude_md: | ...
    related_bugs: | ...
  """
)
```

TestAgent 完成环境/数据检查 + 写「修复验证引导」（含原 Bug 路径用例 + 相关路径回归）到 `report_path`。

返回一行 → Coordinator 转述路径。用户照引导手动验证。

**子 Agent 阻塞中转**：TestAgent BLOCKED → Coordinator 原样转述 → 收回复重派。

---

### 步骤 8.5 — 实现结果确认 👤

Coordinator 仅列出 `dev-reports/` / `walkthrough.md` / `test-guide.md` 路径。用户阅文件确认。

---

### 步骤 8.7 — 文档同步（按需 🤖→👤）

3 项 checklist：API / 字段 / 行为变化。任一 yes → 涉及；全 no → 静默跳过。

---

### 步骤 9 — 代码提交 🤖

PowerShell git：
1. 提交：`fix(<scope>): <描述>（BUG-NNN）`
2. **更新 `.sdd/bugs.md`**：状态 → ⏳ 待验收，填修复 commit hash；详情区追加段落
3. 包含 dev-reports / review-reports / walkthrough.md / test-guide.md 一并提交
4. 更新 Epic status.md（若关联）或 dashboard.md → ⏳ 待验收
5. 中断栈同步（若从 dev 中断出来）

---

### 步骤 9.5 — 源 Feature 回写 🤖

**触发**：analysis.md frontmatter `feature` 非 `—`。
1. 回写 `.spec/features/[feature]/tasks.md`「验收 Bug 记录」段
2. 追加 `.spec/features/[feature]/regression.md` 一条回归用例

---

### 步骤 9.7 — 验收前基础设施核对（按需 👤）

清单空 → 静默跳过。

---

### 步骤 10 — TestAgent 生成验收引导 🤖

Coordinator 派发 TestAgent（scope=bugfix-acceptance）：

```
Agent(
  subagent_type="test-agent",
  description="Generate acceptance guide for <bug-name>",
  prompt="""
  scope: bugfix-acceptance
  name: <bug-name>
  module_hint: <主要模块>
  report_path: .spec/bugfix/<bug-name>/acceptance-guide.md
  spec_refs: [.spec/bugfix/<bug-name>/analysis.md]
  skipped_infra_items: [<步骤 9.7 用户跳过的项>]
  shared_context:
    analysis_spec: | ...
    module_claude_md: | ...
    related_bugs: |
    regression_items: |
  """
)
```

TestAgent 整合历史回归 + 已知限制，写验收引导到 `report_path`。

返回一行 → Coordinator 转述路径。用户照引导验收。

**验收通过后**（Coordinator 收尾）：
1. `.sdd/bugs.md`：状态 ⏳ → ✅ 已修复
2. 同步源 feature 的 tasks.md Bug 状态 → ✅
3. tasks.md 末尾追加「## 基础设施变更最终状态」（若清单非空）
4. 更新 Epic status.md（或 dashboard.md）→ ✅ 完成
5. 历史记录写入，「关联 Bug」列填 BUG-NNN
6. 经验教训收集（复发 Bug 强烈建议）
7. 提交剩余变更：`docs(<scope>): 更新 [bug-name] 验收文档`
8. 若从 dev 中断出来，按中断协议恢复上层

---

## 快通道执行细节

合并步骤 5-7 为单次 DevAgent + 单次 ReviewAgent + 单次 WalkthroughAgent（仍并行派发）：

```
Agent(subagent_type="dev-agent",
  prompt="""
  task_index: ALL（快通道）
  subtasks: <tasks.md 全部子任务列表>
  report_path: .spec/bugfix/<bug-name>/dev-reports/all.md
  shared_context: <标准格式内联>
  """)

完成后并行：
Agent(subagent_type="review-agent", ...)
Agent(subagent_type="walkthrough-agent", ...)

🟢 通过 → 步骤 8
🔴 阻塞 → 重派 DevAgent 修复指定问题，再评审
```

**快通道硬约束**：
- 复发 Bug 不走快通道（必须完整流程）
- 修复后发现新 Bug → 按完整流程开新 bugfix

---

## 子 Agent 阻塞中转协议

子 Agent 返回 `⏸ BLOCKED` → Coordinator 把 `need_from_user` + `resume_with` 原样转述用户 → 等回复 → 用 `resume_payload` 重派同一 Agent。

---

## 规格变更协议

修复方案中途调整时遵循 [`spec-change.md`](../spec-change.md)。

---

## 关联文件

| 文件 | 说明 |
|------|------|
| `.sdd/bugs.md` | 全局 Bug 索引 |
| `.sdd/lessons/*.md` / `spec-change.md` / `interrupt.md` / `infra-prereq.md` | 通用 |
| `.claude/agents/dev-agent.md` / `review-agent.md` / `walkthrough-agent.md` / `test-agent.md` | 子 Agent |
| `.claude/skills/api-test/` / `db-query/` | Skills |
| `.spec/bugfix/[bug-name]/analysis.md` / `tasks.md` | Coordinator 编写 |
| `.spec/bugfix/[bug-name]/dev-reports/task-N.md` | DevAgent 产出 |
| `.spec/bugfix/[bug-name]/review-reports/<ts>.md` | ReviewAgent 产出 |
| `.spec/bugfix/[bug-name]/walkthrough.md` | WalkthroughAgent 产出 |
| `.spec/bugfix/[bug-name]/test-guide.md` | TestAgent 产出（步骤 8） |
| `.spec/bugfix/[bug-name]/acceptance-guide.md` | TestAgent 产出（步骤 10） |
| `.spec/bugfix/[bug-name]/test-reports/<ts>.md` | api-test Skill 产出 |
| `.spec/features/[feature-name]/regression.md` | 步骤 9.5 回写 |
| `<backend>/sql/test-data-<bug-name>.sql` | DevAgent 生成测试数据 |
