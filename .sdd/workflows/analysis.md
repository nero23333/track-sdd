# 代码分析流程（analysis.md）— Coordinator 编排手册

> 适用场景：在不改动代码的前提下，**理解功能 / 评估技术债 / 安全审计 / 性能分析 / 重构前现状摸底**。
> 参照规范：根目录 `.claude/CLAUDE.md`
> 进度记录：`.sdd/dashboard.md`（analysis 通常不长，不创建 epic status；属于 epic 内部的 analysis 例外）

> **本文件是 Coordinator 的编排清单**。analysis 流程的所有分析与报告产出由专用 `analysis-agent` 完成；Coordinator 仅做上下文准备、派发、转述报告路径。

---

## 一、analysis 的定位

analysis 是一种**只读流程**，由 `analysis-agent` 执行，支持三种 mode：

| mode | 用途 | 输入要点 | 报告路径 |
|------|------|---------|---------|
| `feature_scan` | 用户一段自然语言功能描述，产出 8 维度功能切片报告 | `feature_description` | `.spec/analysis/<name>/report.md` |
| `class_deepdive` | 针对某关键类，按 4-8 维度 + Public API + 入口反查再组装 | `class_target.{fqcn, prev_report_path}` | `.spec/analysis/<name>/classes/<SimpleName>.md` |
| `audit` | 沿用旧 findings 形态（debt / security / performance） | `audit_goals` `focus_files` | `.spec/analysis/<name>/audit.md` |

硬性产出与约束：

- ✅ 产出报告由 `analysis-agent` 写入文件
- ✅ Coordinator **仅转述报告路径**给用户，**不读报告内容**、**不二次汇总**
- ✅ 可触发后续动作：建议 dev / bugfix / refactor / lessons 记录
- ❌ 不直接修改代码（任何代码修改要走 dev / bugfix / refactor）
- ❌ 不直接修改业务 spec

典型场景：

| 场景 | mode | 目标 |
|------|------|------|
| 用户问"项目是否有 X 功能 / X 功能怎么实现的" | `feature_scan` | 8 维度功能理解 |
| 在 feature_scan 报告后用户要求"深入 Y 类" | `class_deepdive` | 该类的 4-8 维度细化 |
| 准备重构前 | `feature_scan` 或 `audit` | 摸清模块依赖、识别行为等价边界 |
| 接手老代码 | `feature_scan` | 生成功能切片说明 |
| 安全审计 | `audit` | 排查 SQL 注入、越权、敏感信息泄露 |
| 性能审计 | `audit` | 识别 N+1 查询、缓存缺失、慢路径 |
| 技术债评估 | `audit` | 提炼问题清单 + 优先级 |
| 跨 epic 调研 | `feature_scan` + 可能 `class_deepdive` | 评估某能力在现有代码中的可实现性 |

---

## 二、流程图

```
0. 上下文加载 🤖（Coordinator）
        ↓
1. 分析目标确认 👤（必须明确：mode + 描述/类名/审计目标）
        ↓
2. 命名 & 上下文索引构建 🤖（Coordinator 预生成 spec_index / 抓取 module CLAUDE.md / 命中 lessons）
        ↓
3. 派发 analysis-agent 🤖（按 mode 组装 prompt + shared_context 内联）
        ↓
4. 接收报告路径 🤖→👤（Coordinator 仅转述路径；不展开内容）
        ↓
5. 👤 用户自行查看报告
        ↓
6. 后续动作 👤
   - 显式发起 class_deepdive（指定类）→ 回到步骤 3（mode=class_deepdive）
   - 显式发起 bugfix / refactor / dev / lessons 记录
   - 归档结束
        ↓
7. 收尾归档 🤖
```

---

## 三、步骤详情

### 步骤 0 — 上下文加载 🤖（Coordinator）

1. 已加载根 `.claude/CLAUDE.md`
2. Read `.sdd/dashboard.md`；若属于 epic 内部 analysis，读 `.spec/epics/<name>/status.md`
3. Read `.sdd/bugs.md` 索引
4. Read `.sdd/lessons/index.md`，按主题选读相关分类文件

---

### 步骤 1 — 分析目标确认 👤

> **触发口令识别**：Coordinator 何时主动建议进入本流程，见根 [`.claude/CLAUDE.md`](../../.claude/CLAUDE.md) 第 5.1.1 节"流程触发启发式"。命中触发模式时必须先一句话确认再进入本步骤，禁止自行探索回答。


Coordinator 通过对话采集（按 mode 决定问什么）：

**feature_scan**：
- 用户的功能描述（一句话原话即可）
- 是否限定模块（默认全仓）
- 命名建议（kebab-case，如 `order-export-feature-scan`）

**class_deepdive**：
- 必须**先**有 feature_scan 报告作为前置
- 用户指定要深入的类 FQCN（或 SimpleName，Coordinator 与用户确认 FQCN）
- 必须引用首轮报告路径作为 `prev_report_path`

**audit**：
- 审计目标（如"排查 <module> 模块的鉴权覆盖度"）
- 已知关注点列表
- 已知文件清单（如有）

整理为 `analysis_task`，命名 analysis 任务。

---

### 步骤 2 — 命名 & 上下文索引构建 🤖

**只在 feature_scan 与 audit 时执行完整索引；class_deepdive 复用首轮的上下文**。

Coordinator 自行（**不派 Agent**）：

1. **生成 spec_index**：
   - Glob `.spec/features/**`、`.spec/bugfix/**`、`.spec/refactor/**`、`.spec/epics/**`、`.spec/analysis/**`
   - 对每个目录读首文件（如 product.md / analysis.md / proposal.md / vision.md），取标题 + 1 句话摘要
   - 对照 `.sdd/dashboard.md` 历史记录区 + 各 epic status.md 历史记录区，**标注 active / archived**
   - 包含产出物路径：`dev-reports/`、`review-reports/`、`integ-reports/`、`walkthrough.md`、`test-reports/`

2. **抓取 module CLAUDE.md**：按 `scope_hint.modules`（缺省=全部）拼接对应 `<module>/.claude/CLAUDE.md`

3. **加载 lessons**：按 `feature_description` 关键词在 `.sdd/lessons/index.md` triggers 中命中匹配的分类文件

4. **加载 bugs**：`.sdd/bugs.md` 全文或按关键词过滤后的索引

5. **加载 epic snapshots**：所有相关 epic 的 status.md 历史记录段

这些内容将通过 `shared_context` 内联给 analysis-agent，**避免 agent 自己 Glob 整树**。

---

### 步骤 3 — 派发 analysis-agent 🤖

#### 派发示例（mode=feature_scan）

```
Agent(
  subagent_type="analysis-agent",
  description="Feature scan: <功能名>",
  prompt="""
  mode: feature_scan
  name: <kebab-name>
  feature_description: "<用户原话描述>"
  scope_hint:
    modules: [<相关模块>]
  report_path: .spec/analysis/<name>/report.md
  shared_context:
    dashboard_snapshot: |
      <.sdd/dashboard.md 历史记录段>
    epic_status_snapshots: |
      <相关 Epic status.md 历史记录段>
    spec_index: |
      <Coordinator 预生成的 spec 索引，含 active/archived 标注>
    bugs_index: |
      <.sdd/bugs.md 全文>
    module_claude_md: |
      <对应模块 .claude/CLAUDE.md>
    loaded_lessons: |
      <按关键词命中的 lessons 全文>
  """
)
```

#### 派发示例（mode=class_deepdive）

```
Agent(
  subagent_type="analysis-agent",
  description="Class deepdive: <类名>",
  prompt="""
  mode: class_deepdive
  name: <kebab-name>
  class_target:
    fqcn: <FQCN>
    prev_report_path: .spec/analysis/<name>/report.md
  report_path: .spec/analysis/<name>/classes/<SimpleName>.md
  shared_context:
    spec_index: |
      <同上，复用首轮索引；若已远超时效可重建>
    bugs_index: |
      <同上>
    module_claude_md: |
      <对应模块 .claude/CLAUDE.md>
    loaded_lessons: |
      <按类名/方法/关键词命中>
  """
)
```

#### 派发示例（mode=audit）

```
Agent(
  subagent_type="analysis-agent",
  description="Audit: <审计目标>",
  prompt="""
  mode: audit
  name: <kebab-name>
  audit_goals:
    - "<审计目标1>"
    - "<审计目标2>"
  focus_files:
    - <文件 glob>
  report_path: .spec/analysis/<name>/audit.md
  shared_context:
    spec_index: |
      <同上>
    bugs_index: |
      <同上>
    module_claude_md: |
      <对应模块 .claude/CLAUDE.md>
    loaded_lessons: |
      <按审计目标相关关键词命中>
  """
)
```

---

### 步骤 4 — 接收报告路径 🤖→👤

`analysis-agent` 返回一行：

```
analysis: 🟢 feature_scan 完成 | 状态: 已具备, 报告: .spec/analysis/<name>/report.md
```

Coordinator **仅转述**：

> "analysis 完成。报告已写入 `.spec/analysis/<name>/report.md`，请查看。后续如需深入某关键类，请明确告知类名，我会派 class_deepdive。"

**严禁**：
- Coordinator 打开报告 Read
- Coordinator 摘要报告内容
- Coordinator 主动建议"是否深入 X 类"——必须由用户显式发起

---

### 步骤 5 — 用户查看报告 👤

用户自行打开报告。Coordinator 静默等待。

---

### 步骤 6 — 后续动作 👤

| 用户指令 | Coordinator 动作 |
|---------|------------------|
| "深入分析 X 类" | 回到步骤 3，mode=class_deepdive，`prev_report_path` 指向首轮报告 |
| "再发起一份功能分析：Y" | 新的 feature_scan 任务（新 name） |
| "立即开 bugfix" | 按 `bugfix.md` 流程启动；analysis 报告作为 trigger 引用 |
| "立即开 refactor" | 按 `refactor.md` 流程启动；proposal.md 引用 analysis 报告 |
| "记入 lesson" | 按 `sync-protocol.md` 场景 2 走 lesson 追加 |
| "归档结束" | 进入步骤 7 |

---

### 步骤 7 — 收尾归档 🤖

1. Coordinator 更新 dashboard.md 历史记录：
   ```
   | 日期 | analysis | <name> | ✅ 完成 | feature_scan + N 个 class_deepdive |
   ```
2. 若属于 epic 内部 analysis：同步 epic status.md 历史记录区
3. 经验教训收集 🤖→👤：Coordinator 询问是否将本次分析中识别出的方法论记入 `.sdd/lessons/<category>.md`
4. 提交：`docs(analysis): 归档 <name> 分析报告`

---

## 四、与其他流程的关系

| 场景 | 关系 |
|------|------|
| analysis → bugfix | analysis 发现明确 Bug → 开 bugfix，analysis 报告作为 trigger |
| analysis → refactor | analysis 识别债务 → 开 refactor，proposal.md 引用 analysis 报告 |
| analysis → epic | analysis 发现需要跨多 feature 解决 → 开 epic，roadmap 引用 analysis 报告 |
| analysis → dev | analysis 输出"功能尚未具备"结论 → 用户决定是否开 dev 新功能 |
| refactor 启动前的 analysis | refactor 流程步骤 3 现状分析其实是个内嵌 analysis；规模大时建议先单独跑 feature_scan |
| dev 启动前的 analysis | dev 一般不需要单独 analysis；若新功能涉及大量已有代码改造，建议先单独跑 feature_scan |

---

## 五、不适合用 analysis 的场景

| 场景 | 用什么 |
|------|--------|
| 只想搜代码找某个符号在哪里 | 直接 Grep，不开 analysis 流程 |
| 看一个函数怎么用 | 直接 Read，不开 analysis 流程 |
| 验证一个具体怀疑（5 分钟以内可结论） | 直接对话验证，不开 analysis |
| 想动手改代码 | 开 dev / bugfix / refactor |

**analysis 的最小规模**：feature_scan 涉及 ≥ 3 个文件；class_deepdive 该类有 ≥ 2 个 public 方法或被多处调用；audit 关注点 ≥ 2。否则太重。

---

## 六、关联文件

| 文件 | 说明 |
|------|------|
| `.claude/agents/analysis-agent.md` | 本流程的执行 Agent 定义 |
| `.sdd/dashboard.md` | 全局仪表板（analysis 历史记录） |
| `.spec/epics/[epic]/status.md` | Epic 级状态（若属于 epic 内部 analysis） |
| `.sdd/bugs.md` | 历史 Bug 索引（步骤 0 / 2 装入 shared_context） |
| `.sdd/lessons/*.md` | 经验教训库（步骤 0 / 2 装入 shared_context；步骤 7 追加） |
| `.spec/analysis/[name]/report.md` | feature_scan 报告 |
| `.spec/analysis/[name]/classes/<SimpleName>.md` | class_deepdive 报告 |
| `.spec/analysis/[name]/audit.md` | audit 报告 |
| `.spec/examples/analysis/report.md` | feature_scan 报告模板 |
| `.spec/examples/analysis/class-deepdive.md` | class_deepdive 报告模板 |
| `.sdd/workflows/dev.md` | 后续 dev 流程入口 |
| `.sdd/workflows/bugfix.md` | 后续 bugfix 流程入口 |
| `.sdd/workflows/refactor.md` | 后续 refactor 流程入口 |
