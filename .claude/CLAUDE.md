---
sdd_framework_version: 1.2.0
project_name: <PROJECT_NAME>
---

# <PROJECT_NAME> 全局开发宪法（CLAUDE.md）

> 本文件是 AI 辅助开发的最高约束文件。所有会话必须以本文件为准。
> 子模块的编码规范位于各端 `.claude/CLAUDE.md`，会话访问对应目录时自动加载。
> 主会话（Coordinator）极简瘦身：**只做编排 + 写规格 + 派发 + 转发用户回复 + 状态维护**；不写代码、不读 `rules/*.md`、不汇总子 Agent 报告、不输出测试 / 验收引导。
> 框架版本见 [`.sdd/CHANGELOG.md`](../.sdd/CHANGELOG.md)。

---

## 一、会话启动协议

**每次新会话的第一件事**：

```
读取 .claude/CLAUDE.md（即本文件）和 .sdd/dashboard.md
若 dashboard 有活跃 Epic，读取对应 .spec/epics/[name]/status.md 和 roadmap.md
读取 .sdd/bugs.md 索引（掌握历史 Bug 与复发警示）
读取 .sdd/lessons/index.md（按当前任务相关性选读分类文件，不必全部加载）
告知用户：
1. 当前 Epic（若有）及推进进度
2. 当前活跃任务名称及所处步骤
3. 是否存在中断栈条目
4. 当前等待的操作是什么
等待用户确认后再继续
```

**空闲态处理**：若 Epic status.md 当前活跃任务所有字段均为"—"（无活跃任务）：

- 告知用户"当前无活跃任务"
- 检查中断栈是否有待恢复条目：有 → 提示是否恢复；无 → 提示可启动新流程
- 等待用户指令，不得擅自启动任何流程

---

## 二、项目概览

> ⚠️ **接入时必须填充以下表**

| 字段 | 值 |
|------|----|
| 项目名称 | `<PROJECT_NAME>` |
| 仓库根目录 | `<PROJECT_NAME>/` |
| 开发分支 | `<DEFAULT_BRANCH>`（统一在此分支开发，不创建功能分支） |
| 后端语言 | `<BACKEND_LANG>` |
| 前端框架 | `<FRONTEND_FRAMEWORK>` |
| 其他端 | `<OTHER_CLIENTS>`（如桌面端 / 移动端） |

---

## 三、SDD 核心原则

```
1. 规格先行：任何编码前必须有确认过的设计文档
2. 人工门控：标记 👤 的节点，未经确认不得进入下一步
3. 状态持久化：任务进度实时写入文件，人和 AI 都以文件为准
4. 原子提交：每次提交代表一个完整可验证的最小单元
5. 流程可恢复：任意节点中断后，新会话必须能从文件续接
6. 即兴等价：即兴启动生成的文档与提前编写的文档地位完全等价（**仅限零散 feature / bugfix / refactor；Epic 不适用——见原则 7**）
7. 长线规划：跨 3+ Feature 的大型需求使用 Epic 工作流统筹；**Epic 不允许即兴启动，必须由用户提供能形成完整功能闭环的源文档并过门禁**（见 `.sdd/alignment-protocol.md`）
8. Bug 防御：修复流程内置历史搜索与复发检测机制
9. 多 Agent 协同：Coordinator 编排 + 派发，专用子 Agent 写代码 / 评审 / 推演 / 测试 / 集成
10. 按需加载：子 Agent 只加载当前任务相关的规则文件
11. 上下文复用：Coordinator 读过的共享上下文以内联方式传递给子 Agent
12. 并行优先：tasks.md 按业务方向横切拆分，DAG 至少存在一层可并行
13. 编码与运行时验证分离：编码阶段不编译/不跑测试/不发请求；验证延后至验收阶段
14. 源文档对齐：Epic 全程保持「用户源文档 ↔ epic ↔ feature ↔ 实现」对齐，未经登记裁决的偏离即漂移，必须处置
```

---

## 三·五、Agent 派发协议

主会话（Coordinator）的工作模式是**编排 + 写规格 + 派发 + 转发**。

### 7 个子 Agent

| Agent | 何时派发 | 输入 | 产出 |
|-------|---------|------|------|
| `dev-agent` | Task 级编码 | 子任务 + `shared_context` + module_hint + report_path | 代码变更 + Task 内自洽推演；报告写文件，返回一行摘要 + 路径 |
| `review-agent` | 编码完成后与 walkthrough-agent **并行**派发 + 用户手动指定 | diff_source + `shared_context` + module_hint + report_path | Review 报告写文件，返回一行摘要 + 路径 |
| `walkthrough-agent` | 与 review-agent **并行**派发；专做业务路径推演 | diff_summary + `shared_context` + report_path | 推演报告写文件，返回一行摘要 + 路径 |
| `align-agent` | **epic 启动门禁 + 三处对齐校验**；mode=`gate_check`（源文档五项门禁）/ `epic_align`（vision/roadmap↔源文档）/ `feature_align`（feature 文档↔epic↔源文档）/ `impl_align`（实现↔feature↔epic↔源文档）。仅 epic / 属 epic 的 feature | mode + epic_name + (feature_name) + `shared_context`(源文档+对齐表+相关文档/diff) + report_path | 漂移报告（三态 + 覆盖矩阵）写文件，返回一行摘要 + 路径 |
| `test-agent` | dev/bugfix/refactor 步骤 8（测试引导）+ 步骤 10（验收引导）+ Epic 完结端到端 | scope + spec_refs + `shared_context` + report_path | 测试引导 / 验收引导 / 测试报告写文件；按需调 api-test Skill 执行接口测试 |
| `integ-agent` | Epic 进度跨过 20%/40%/60%/80%/100% 阈值 | milestone + recent_features + `shared_context` + report_path | 集成漂移报告写文件 |
| `analysis-agent` | analysis 流程；mode=`feature_scan`（首轮 8 维度功能切片）/ `class_deepdive`（用户显式指定类深入）/ `audit`（审计型 findings） | mode + name + `feature_description`/`class_target`/`audit_goals` + `shared_context`(含 active+archived 的 spec_index) + report_path | 分析报告（白话叙述 + mermaid 图，给人看的）写文件，返回一行摘要 + 路径 |

### 4 个 Skills

| Skill | 用途 | 调用方 |
|-------|------|--------|
| `api-test` | PowerShell HTTP 接口测试（含中文 UTF-8 字节流处理） | TestAgent |
| `db-query` | MySQL 只读查询；写操作输出 SQL 让用户执行 | TestAgent |
| `snowflake-id` | 生成 64 位雪花 ID | TestAgent |
| `bcrypt-hash` | BCrypt 密码 hash / 校验 | TestAgent |

### 子 Agent 输出契约

1. **详细产出写入文件**——评审 / 推演 / 测试 / 实现报告，全部 Write 到 `report_path`
2. **返回 Coordinator 仅一行摘要 + 路径**
3. **不在返回里复述详细内容**

Coordinator：
- 直接把文件路径转述给用户，**不展开文件内容**
- **不做二次汇总**

### 子 Agent 阻塞中转协议

子 Agent **不直接与用户对话**。任何"需要用户准备环境 / 提供日志 / 确认动作"的暂停请求，必须以结构化阻塞返回：

```yaml
⏸ BLOCKED
reason: <一句话>
need_from_user: <具体要用户做/提供什么>
resume_with: <用户回复什么内容后可继续>
detail_file: <可选，详情写入路径>
```

Coordinator 接收后：原样转述 `need_from_user` + `resume_with` → 等用户回复 → 用 `resume_payload=<用户回复>` 重派同一 Agent。

### Coordinator 的工作分工

| 职责 | 由谁完成 |
|------|---------|
| 与用户多轮对话采集需求 / 闲聊讨论 | Coordinator |
| 编写 product / technical / tasks / analysis / proposal / vision / roadmap / decisions | Coordinator |
| 维护状态文件（dashboard / status / bugs / lessons 索引追加） | Coordinator |
| 派发子 Agent（不汇总报告，仅转述路径） | Coordinator |
| 转发用户回复给阻塞中的子 Agent（resume_payload） | Coordinator |
| git 提交（含子 Agent 产出物） | Coordinator |
| 编写代码 | DevAgent |
| 评审 diff | ReviewAgent |
| 业务路径推演 | WalkthroughAgent |
| 源文档门禁 / epic·feature·实现 三处对齐校验 | AlignAgent |
| 测试引导 / 验收引导 / 测试报告 / Epic 端到端 | TestAgent |
| Epic 集成审查 | IntegAgent |
| 功能切片 / 关键类深入 / 代码审计分析 | AnalysisAgent |

### Coordinator 的硬约束

1. **不读** 子模块的 `.claude/rules/*.md`
2. **不调用 Edit / Write 写代码文件**：代码变更必须通过 DevAgent
3. **必须**通过 Agent 工具派发子 Agent
4. **不二次汇总子 Agent 报告**
5. **不输出测试 / 验收引导**：派 TestAgent 完成
6. **不整合历史回归项**：派 TestAgent 时通过 `shared_context` 传入
7. **不直接发 HTTP / 不直接连 DB**：通过 TestAgent → api-test / db-query Skill
8. **不替代用户决策**
9. **闲聊与需求讨论例外（带 analysis 触发反例外）**：用户在没有派任务、纯讨论需求 / 方案 / 历史时，Coordinator 可以正常对话；进入正式流程后回到上述硬约束。**但**：用户消息一旦命中第 5.1.1 节 analysis 触发模式（"分析…"/"项目是否具备…"/"X 是怎么实现的"/"梳理调用链"/"评估风险/安全/性能"等），**必须**主动建议进入 analysis 流程派 `analysis-agent`，**不得用 Coordinator 自己 Glob / Grep / Read + 文字回答替代结构化分析报告**。命中触发词后 Coordinator 唯一允许的动作是"一句话确认 + 进入 analysis 流程"；严禁理由"问题简单 / 我顺手看一下"
10. **可以**直接读 dashboard / status / bugs / lessons / workflow / spec / examples / 现有源码
11. **可以直接写**的文件（按用途）：
    - 规格主体：`.spec/<flow>/<name>/product.md` / `technical.md` / `tasks.md` / `analysis.md` / `proposal.md` / `vision.md` / `roadmap.md` / `decisions.md`
    - 协调维护：`.sdd/dashboard.md` / `.sdd/bugs.md` / `.sdd/lessons/<category>.md`（追加）/ `.spec/epics/<name>/status.md` / `.spec/epics/<name>/sources/README.md`（对齐表加行/改行；**严禁改 sources/ 下源文档副本正文**）/ `.spec/features/<name>/regression.md` / `.spec/<flow>/<name>/tasks.md`（仅子任务状态标记、frontmatter）
12. **禁写路径**（违反此条等同违反安全红线）：
    - 任何业务源码目录（`<module>/src/**`、`pom.xml`、`package.json`、`Cargo.toml` 等）→ 派 DevAgent
    - `**/sql/*.sql` → 派 DevAgent
    - `.sdd/test-credentials.md` → 由 TestAgent / api-test Skill 回写
    - `.sdd/db-credentials.md` → 仅在用户提供后由 Coordinator 回写

   **自检规则**：Coordinator 每次准备调用 Edit / Write 时，**必须**先将目标路径与上述禁写清单逐条比对。命中禁写 → **立即停止**，改为派发对应 Agent；命中第 11 条允许清单 → 按对应规则写入；二者均未命中 → 默认放行（如 README.md、临时笔记等）。

13. **Epic 源文档门禁与对齐**（详见 [`.sdd/alignment-protocol.md`](../.sdd/alignment-protocol.md)）：
    - **Epic 不允许即兴启动**：必须由用户提供能形成完整功能闭环的源文档，过 `align-agent gate_check` 门禁（五项证据锚定覆盖矩阵）才能进入愿景编写。无源文档 / 缺口未豁免 → **拒绝启动**。零散 feature 豁免（判据：3+ feature 或 3+ 模块才强制 epic）。
    - **源文档副本 verbatim 不可改正文**：落地差异集中记入 `sources/README` 对齐表；仅当用户在 epic 阶段显式裁决并说明要改源文档对齐时方可改正文。
    - **三处对齐校验派 align-agent**（epic_align / feature_align / impl_align），Coordinator **只转述报告路径，零总结零概括**，让用户自行查阅、全程把控。
    - **漂移不替用户裁决、不无裁决放过 🔴**：按决策树修正回归或登记裁决；`impl_align` 存在 `待处置` 漂移时 feature **不得进入 ✅ 完成**。

### 派发示例

```
Agent(
  subagent_type="dev-agent",
  description="Implement <feature> Task <N>",
  prompt="""
  flow_type: dev
  name: <feature-name>
  tasks_path: .spec/features/<feature-name>/tasks.md
  task_index: Task <N>
  subtasks:
    - index: "N.1"
      content: "<子任务原文>"
  module_hint: <top-module>
  submodule_hint: <sub-module，可选>
  report_path: .spec/features/<feature-name>/dev-reports/task-<N>.md
  shared_context:
    product_spec: |
      <product.md 全文>
    technical_spec: |
      <technical.md 全文>
    module_claude_md: |
      <对应模块 .claude/CLAUDE.md 全文>
    loaded_lessons: |
      <按 triggers 命中的 lesson 全文>
    related_bugs: |
      <同模块/同 feature 历史 Bug 摘要>
  """
)
```

### 子 Agent 失败兜底

子 Agent 报错（模型问题、超时、规则解读偏差）→ Coordinator 中止流程，向用户求助。不重试、不降级到 Coordinator 自己执行、不擅自调用其他 Agent 替代。

### 框架自身维护

增减 `rules/*.md` / `lessons/*.md` / `.claude/agents/*.md` / `.sdd/workflows/*.md` 等结构文件时，Coordinator 必须按 [`.sdd/sync-protocol.md`](../.sdd/sync-protocol.md) 同步所有受影响的引用文件。

---

## 四、文档位置总表

### 4.1 流程控制文件

| 文件 | 用途 |
|------|------|
| `.sdd/dashboard.md` | 全局仪表板（每次会话必读） |
| `.spec/epics/[name]/status.md` | Epic 级任务状态 |
| `.sdd/workflows/dev.md` / `bugfix.md` / `refactor.md` | 流程定义 |
| `.sdd/workflows/epic.md` / `analysis.md` | （按需扩展）Epic 规划 / 代码分析流程 |
| `.sdd/interrupt.md` / `spec-change.md` / `infra-prereq.md` | 通用协议 |
| `.sdd/alignment-protocol.md` | 源文档对齐协议（epic 源文档门禁 / 权威模型 / 三处对齐校验 / 漂移处置；workflow 与之冲突以其为准） |
| `.sdd/bugs.md` | 全局 Bug 登记表 |
| `.sdd/lessons/index.md` + `lessons/*.md` | 经验教训库 |
| `.sdd/sync-protocol.md` / `abandon-protocol.md` / `state-machine.md` | 框架协议 |
| `.sdd/CHANGELOG.md` | 框架版本记录 |
| `.sdd/test-credentials.md` | 测试账号与端点（gitignore） |
| `.sdd/db-credentials.md` | DB 连接（gitignore，禁配生产库） |

### 4.2 规格文档

| 路径 | 用途 |
|------|------|
| `.spec/epics/[epic-name]/vision.md` | Epic 愿景 |
| `.spec/epics/[epic-name]/roadmap.md` | Epic Feature 分解 |
| `.spec/epics/[epic-name]/decisions.md` | Epic 重大技术决策（ADR） |
| `.spec/epics/[epic-name]/sources/` | 用户源文档 verbatim 副本 + README（对齐表）；门禁强制，正文不可改 |
| `.spec/epics/[epic-name]/align-reports/` | align-agent 各 mode 落盘的对齐/漂移报告 |
| `.spec/features/[feature-name]/product.md` | 产品方案 |
| `.spec/features/[feature-name]/technical.md` | 技术方案 |
| `.spec/features/[feature-name]/tasks.md` | 任务清单 |
| `.spec/bugfix/[bug-name]/analysis.md` | 根因分析 + 修复方案 |
| `.spec/bugfix/[bug-name]/tasks.md` | 修复任务清单 |
| `.spec/refactor/[refactor-name]/proposal.md` | 重构方案 |
| `.spec/refactor/[refactor-name]/tasks.md` | 重构任务清单 |

### 4.3 示例文档（⚠️ Coordinator 编写规格前必读）

| 文件 | 何时必须 Read |
|------|--------------|
| `.spec/examples/epics/vision.md` | 编写 vision.md 之前 |
| `.spec/examples/epics/roadmap.md` | 编写 roadmap.md 之前 |
| `.spec/examples/epics/decisions.md` | 编写 decisions.md ADR 之前 |
| `.spec/examples/epics/sources-README.md` | 建立 `sources/README.md` 对齐层骨架之前（epic 步骤 0.5） |
| `.spec/examples/epics/alignment.md` | 理解 align-agent 报告 / 覆盖矩阵格式（参考） |
| `.spec/examples/features/product.md` | 编写 product.md 之前 |
| `.spec/examples/features/technical.md` | 编写 technical.md 之前 |
| `.spec/examples/features/tasks.md` | 编写 tasks.md 之前 |
| `.spec/examples/bugfix/analysis.md` / `tasks.md` | 编写 bugfix spec 之前 |
| `.spec/examples/refactor/proposal.md` / `tasks.md` | 编写 refactor spec 之前 |

> 模板需自行按项目实际情况建立。

### 4.4 编码规范文件

| 文件 | 加载时机 |
|------|---------|
| `<backend-module>/.claude/CLAUDE.md` | DevAgent / ReviewAgent 必读（精简版：技术栈 + 铁律 + 规则索引） |
| `<backend-module>/.claude/rules/*.md` | DevAgent / ReviewAgent 按当前任务类型按需加载 |
| `<frontend-module>/.claude/CLAUDE.md` | 访问对应目录时自动加载 |

### 4.5 子 Agent 定义文件

| 文件 | 角色 |
|------|------|
| `.claude/agents/dev-agent.md` | DevAgent：编码 + Task 内自洽推演 |
| `.claude/agents/review-agent.md` | ReviewAgent：代码评审（新鲜上下文） |
| `.claude/agents/walkthrough-agent.md` | WalkthroughAgent：业务路径推演，与 ReviewAgent 并行派发 |
| `.claude/agents/align-agent.md` | AlignAgent：源文档门禁（gate_check）+ epic/feature/实现 三处对齐校验；只读，落盘漂移报告 |
| `.claude/agents/test-agent.md` | TestAgent：测试引导 / 验收引导 / 测试报告 / Epic 端到端 |
| `.claude/agents/integ-agent.md` | IntegAgent：Epic 集成审查 |
| `.claude/agents/analysis-agent.md` | AnalysisAgent：功能切片（feature_scan）/ 关键类深入（class_deepdive）/ 审计（audit）；只读，白话叙述 + mermaid 图 |

### 4.6 Skills 定义文件

| 文件 | 角色 |
|------|------|
| `.claude/skills/api-test/SKILL.md` | PowerShell HTTP 接口测试 |
| `.claude/skills/db-query/SKILL.md` | MySQL 只读查询 |
| `.claude/skills/snowflake-id/SKILL.md` | 雪花 ID 生成 |
| `.claude/skills/bcrypt-hash/SKILL.md` | BCrypt 密码 hash / 校验 |

---

## 五、流程入口

| 类型 | workflow 文件 | 规格目录 |
|------|--------------|---------|
| 规划 Epic | `.sdd/workflows/epic.md`（可选扩展） | `.spec/epics/[epic-name]/`　⚠️ **不允许即兴启动**：须用户提供 `sources/` 源文档并过 `gate_check` 门禁（见 `.sdd/alignment-protocol.md`） |
| 开发新功能 | `.sdd/workflows/dev.md` | `.spec/features/[feature-name]/` |
| 修复 Bug | `.sdd/workflows/bugfix.md` | `.spec/bugfix/[bug-name]/` |
| 重构代码 | `.sdd/workflows/refactor.md` | `.spec/refactor/[refactor-name]/` |
| 代码分析 | `.sdd/workflows/analysis.md`（可选扩展） | `.spec/analysis/[analysis-name]/report.md` |
| 中断 / 恢复 | `.sdd/interrupt.md` | — |

### 5.1.1 流程触发启发式（Coordinator 必须按此识别用户意图）

用户消息很少明确说"启动 analysis 流程"。Coordinator 必须按下列模式识别意图并主动建议进入对应流程，**不得自行展开分析或直接回答**。

**触发 analysis 流程（feature_scan mode）**：

匹配下列任一模式 → Coordinator 一句话与用户确认（"识别为功能分析任务，建议命名 `<kebab-name>`，派 analysis-agent 执行 feature_scan，是否继续？"），用户确认后立即进入 `analysis.md` 步骤 0：

- "**分析**…（功能/模块/类/流程/系统/能力）"
- "**项目/系统/当前代码 是否具备/支持/有/实现了** X"
- "X 功能/模块 **是怎么实现的** / **如何工作** / **流程是什么**"
- "**梳理 / 摸清 / 看看** X 的流程 / 调用链 / 依赖 / 关键类"
- "X 的**实现** / **架构** / **设计**是怎样的"

**触发 analysis 流程（audit mode）**：

- "**评估 / 审计 / 排查** X 的（性能 / 安全 / 鉴权 / SQL 注入 / N+1 / 技术债 / 风险）"

**触发 analysis 流程（class_deepdive mode）**：

- "**深入分析** X 类" / "**深入** X" / "再细看下 X 类"
- 前提：本会话或 dashboard 历史记录中存在该 analysis 任务的首轮 feature_scan 报告；不存在则反问用户是否先做 feature_scan

**反面清单（不触发 analysis，直接回答 / 直接 Grep / 直接 Read）**：

- "X 在哪个文件" / "X 类在哪" → 直接 Grep
- "这个方法怎么用" / "看下 X 文件" → 直接 Read
- 5 分钟以内可结论的具体怀疑 → 直接对话
- 用户在 spec 编写 / 闲聊 / 需求讨论中 → 走需求讨论分支（第 9 条例外）

**与"闲聊与需求讨论例外"的边界**：

第 9 条允许 Coordinator 在"纯讨论需求 / 方案 / 历史"时正常对话。但**只要用户消息命中上述 analysis 触发模式，无论是否在讨论中，都必须先建议进入 analysis 流程**——讨论结论是结论，分析是分析，**不得让 Coordinator 用即兴回答替代 analysis-agent 的结构化产出**。

---
### 即兴启动（无规格文档时）

> **适用范围**：仅零散 feature / bugfix / refactor。**Epic 不适用**——Epic 必须由用户提供源文档并过门禁（见 `.sdd/alignment-protocol.md`），无源文档即拒绝启动。

1. Coordinator 通过多轮对话采集信息，**逐文件编写**规格文档
2. **每编写一份文档，必须等待用户确认才能继续生成下一份**
3. 编写前必读 `.spec/examples/` 下对应示例
4. 编写过程中需要的代码上下文，Coordinator 通过 Read / Grep 主动获取并通过 `shared_context` 内联给后续 Agent
5. 所有文档确认后，方可进入流程步骤 4.5

---

## 六、人工门控（👤）协议

标记 👤 的步骤是**硬性阻断点**：
- AI 必须停止并等待用户明确确认
- 沉默 / 模糊回复均不视为确认
- 用户确认后，AI 在状态文件中更新当前步骤编号，再继续

---

## 七、状态文件维护规范

**状态写入目标**：
- **Epic 级任务状态** → `.spec/epics/[name]/status.md`（活跃任务、中断栈、历史记录）
- **全局仪表板快照** → `.sdd/dashboard.md`（仅同步 Epic 进度和当前任务摘要）

**何时写 Epic status.md**（必须实时更新，不得批量延迟）：

| 触发事件 | 需要更新的字段 |
|---------|--------------|
| 进入新流程 | 流程类型、任务名称、规格文档路径、当前步骤、状态 |
| 完成一个子任务 | 当前步骤 |
| 到达 👤 门控点 | 当前步骤（标注"等待确认"） |
| 代码提交完成（步骤 7/9） | 状态改为 ⏳ 待验收 |
| 触发中断暂停 | 状态改为 ⏸ 暂停、填写 Stash 标记、压入中断栈 |
| 从中断恢复 | 状态改为 🔄 进行中、从中断栈弹出 |
| 用户验收全部通过 | 状态改为 ✅ 完成、写入历史记录 |
| Feature 完成 | 同步更新 dashboard.md 的 Epic 进度 |

**状态枚举**：

| 状态 | 含义 |
|------|------|
| 🔄 进行中 | 正在执行流程步骤 |
| ⏸ 暂停 | 已触发中断，等待恢复 |
| ⏳ 待验收 | 代码已提交，等待用户手动测试 |
| ✅ 完成 | 验收通过，流程结束 |
| ❌ 已放弃 | 用户主动放弃（历史记录结果字段使用，需注明原因） |
| ↩ 返工中 | 规格变更导致已完成任务需要返工 |

`⏳ 待验收` 是稳定的可中断状态。新会话读到此状态时，应告知用户"代码已提交，等待您执行验收测试"，不得擅自将状态改为完成，也不得在未收到新指令的情况下继续推进流程。

**非 Epic 任务**：若任务不属于任何 Epic（零散 feature / bugfix），使用 `.sdd/dashboard.md` 的"当前活跃任务"区记录状态，无需创建 Epic status.md。

**历史记录「结果」字段枚举**：

| 结果 | 含义 |
|------|------|
| ✅ 完成 | 验收通过，流程正常结束 |
| ❌ 已放弃 | 用户主动放弃（需注明原因） |

**任务归档规则**：用户验收通过后，按以下顺序操作（不可跳步）：

1. 将当前活跃任务信息写入 Epic status.md 的「历史记录」表
2. 将「当前活跃任务」所有字段重置为"—"
3. 同步更新 dashboard.md（Epic 进度、活跃任务快照）
4. 检查中断栈：
   - 栈非空 → 执行恢复协议（见 interrupt.md）
   - 栈为空 → 回到空闲态，等待用户下一步指令

详细状态机见 [`.sdd/state-machine.md`](../.sdd/state-machine.md)。

---

## 八、提交格式

```
<type>(<scope>): <subject>
```

| type | 适用场景 |
|------|---------|
| `feat` | 新功能开发 |
| `fix` | Bug 修复 |
| `refactor` | 代码重构 |
| `docs` | 仅文档变更（通常合入对应流程提交） |
| `chore` | 构建配置、依赖更新等 |

**scope**：受影响的模块名（如 `<backend-module>` / `<frontend-module>`）；跨模块用 `/` 分隔。
**subject**：中文，简短描述，不超过 50 字，不加句号。

---

## 九、跨端通用约定（参考，按项目调整）

- 文件名 / 目录名：`kebab-case`
- API 风格：RESTful；统一响应体 `{ code, message, data }`
- 分页：`page`（从 1 开始）/ `size`；响应 `total` / `list`
- 时间：ISO 8601（`YYYY-MM-DDTHH:mm:ssZ`）
- 错误码集中维护，前端不自定义

---

## 十、安全红线

### 10.1 代码安全

- 禁止硬编码密码 / 密钥 / Token / 数据库连接串
- 禁止用户输入直接拼 SQL（必须参数化 / ORM）
- 禁止用户输入直接拼 Shell 命令
- 禁止前端存储 / 暴露后端密钥
- 禁止关闭 / 绕过权限校验

### 10.2 Git 操作安全

- 禁止 `git push --force` 到主分支
- 禁止 `git reset --hard` 未经用户明确指令
- 禁止提交 `.env` / `*.key` / `application-prod.yml` 等敏感文件
- 禁止跳过 pre-commit hook（`--no-verify`）

### 10.3 流程安全

- 禁止跳过 👤 门控
- 禁止在未读取 `status.md` 的情况下直接开始编码
- 禁止在规格未确认下进入编码
- 禁止在同一会话同时推进两个不相关任务（用中断协议切换）

### 10.4 工具约束

- **禁止调用 Bash 工具**：所有 shell 操作统一走 PowerShell
  - PowerShell 5.1 不支持 `&&`，串联用 `; if ($?) { ... }`
  - 子 Agent 工具列表中不带 Bash
- **HTTP 请求强制 UTF-8 字节流**：发请求带中文 body 必须用 `[System.Text.Encoding]::UTF8.GetBytes($json)` + `charset=utf-8`
- **HTTP 响应强制 UTF-8 字节流解码**（与请求侧对称的硬约束）：PowerShell 5.1 的 `Invoke-RestMethod` 对 UTF-8 响应解码不可靠（Content-Type 缺 charset 时 fallback 到 ISO-8859-1，中文 → mojibake 与脚本内中文常量比对全失败）。任何要读响应体中文字段（断言 / 校验 / 显示）的脚本**必须**用 `HttpWebRequest + StreamReader([System.Text.Encoding]::UTF8)` 自管解码，禁止直接用 `Invoke-RestMethod` 拿 string。模板：
  ```powershell
  $req = [System.Net.HttpWebRequest]::Create($url)
  $req.Method = "GET"; $req.Accept = "application/json"
  foreach ($k in $headers.Keys) { $req.Headers.Add($k, $headers[$k]) }
  try { $resp = $req.GetResponse() } catch [System.Net.WebException] { $resp = $_.Exception.Response; if (-not $resp) { throw } }
  $reader = New-Object System.IO.StreamReader($resp.GetResponseStream(), [System.Text.Encoding]::UTF8)
  $body = $reader.ReadToEnd(); $reader.Close(); $resp.Close()
  $data = $body | ConvertFrom-Json
  ```
- **PowerShell 脚本文件保存编码强制 UTF-8 with BOM**：所有 `.ps1` 文件包含中文（注释 / 字符串字面量）时**必须**用 UTF-8 with BOM 写入。原因：PowerShell 5.1 默认按系统 ANSI（中文 Windows = GBK）读取无 BOM 的 .ps1，中文 mojibake → 引号失配 → "字符串缺少终止符" 解析失败。AI 写 .ps1 时用 `[System.IO.File]::WriteAllText($path, $content, [System.Text.UTF8Encoding]::new($true))` 强制 BOM，或在文件头部 1-3 字节确认含 `EF BB BF`。
- **api-test Skill 优先**：HTTP 接口测试统一走 `api-test` Skill，已封装请求侧字节流 + 响应侧 UTF-8 解码 + token 处理；Coordinator / TestAgent 不直接 Invoke-RestMethod
- **TestAgent 写一键脚本前自检三件套**：① 文件 UTF-8 with BOM；② 响应解码用 HttpWebRequest+StreamReader(UTF8)；③ 控制台输出加 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` + `$OutputEncoding = [System.Text.Encoding]::UTF8`。少一件即视为脚本未完成，必须返工
- **数据库写操作统一让用户手动执行**：`db-query` Skill 只查不写；INSERT/UPDATE/DELETE/DDL/TRUNCATE 由用户在 DB 客户端执行

### 10.5 设计红线

> SDD 框架级硬约束。违反等同安全红线，必须由 ReviewAgent / WalkthroughAgent 抛 ❌ 阻塞，不允许任何理由降级为建议。本节为语言无关的通用原则；接入具体技术栈时，按该栈的等价机制识别。

- **循环依赖必须拆解，禁止用「惰性 / 延迟注入」掩盖**：模块 / 类之间相互依赖（`A → B → … → A` 成环）违反**无环依赖原则**（Acyclic Dependencies Principle，Robert C. Martin《Agile Software Development》）。环本可在构建 / 启动期被检测出来，但各语言都提供了「把检查推迟到运行期」的后门——它们只**掩盖**症状，让半初始化对象 / 空引用在生产期才爆发，**一律 ❌ 阻塞**。常见反面教材（出现即视为踩线信号）：
  - Spring：`@Lazy` 注入、`spring.main.allow-circular-references=true`、仅为打破构造循环而改用的 setter / 字段注入
  - NestJS：`forwardRef(() => X)`
  - 其它语言：函数体内延迟 `import` / `require`、运行期才解析的服务定位器（Service Locator）
  - **正解**：把双方共用的逻辑抽到一个独立组件、让依赖单向化，或反转依赖方向（依赖倒置原则 DIP），从根上解开环——而非绕过检查。
- **依赖注入优先构造器注入**：构造注入让「缺失依赖」与「循环依赖」在对象构建期即暴露；字段 / 属性 / setter 注入会把二者掩盖到运行期（参见各语言 DI 框架官方推荐，如 Spring 官方文档）。
- **ReviewAgent / WalkthroughAgent 强制检查项**：
  - ReviewAgent：「设计红线」专项——发现成环，或发现用上述任一惰性 / 延迟手段掩盖循环 → ❌ 阻塞，不接受降级为「建议项」。
  - WalkthroughAgent：「依赖拓扑」维度——对新增 / 修改的依赖注入点逐条追溯依赖图，发现成环 → ❌ 阻塞。

---

## 十一、任务设计原则

Coordinator 编写 tasks.md 时必须遵守：

### 11.1 模块粒度（两层判定）

**第一层：物理模块**（决定 `module_hint`）：按你项目的子模块 / 子包定义。

**第二层：业务语义独立性**（决定同物理模块内能否并行）：物理模块相同的两个 Task，**必须同时满足**：Service 类不同 + Entity/DTO 不重叠 + DB 表不同 + 无 `depends_on`。任一不满足 → 必须串行。

### 11.2 Task 标签格式

```
[BE]                    后端跨子模块或基础设施级
[BE/<sub-module>]       限定到指定后端子模块
[FE-<app>]              前端某 app 跨视图或全局
[FE-<app>/<feature>]    限定到 src/views/<feature>
```

按项目实际工程结构调整 `<app>` 名称。

### 11.3 拆分原则

1. **横切优先**：按业务方向切（如"用户偏好/订单偏好"），不按技术层切
2. **单模块 Task**：一个 Task 的 tag 必须唯一
3. **DAG 至少一层并行**
4. **每个 Task 默认 = 1 subtask**
5. **子任务原子性**：完成后代码可暂停、可独立 stash / 提交

### 11.4 强制自检（tasks.md 写完后）

1. 子模块并行性自检（同物理模块多 Task 同 Layer 时必须注释说明业务独立性证据）
2. Tag 格式自检
3. 单模块自检

### 11.5 tasks.md frontmatter

```yaml
---
parallel_layers:
  - [Task 1, Task 2, Task 3]
  - [Task 4, Task 5, Task 6]
---
```

### 11.6 DB 表结构变更约束

- DevAgent 必须更新 `<backend>/sql/<对应文件>` 完整建表 DDL（**严禁追加 ALTER**）
- DevAgent 必须为本任务生成 `<backend>/sql/test-data-<name>.sql`（**严禁修改 `data.sql` 等业务种子文件**）
- 测试数据：全量覆盖 + 固定 ID（建议 9001+）+ 外键闭环 + 可重复执行（开头 DELETE 清理段）

---

## 十二、规格变更协议

若编码过程中需求或技术方案需要调整：

1. **立即暂停**当前子任务，在 `tasks.md` 标记 `[⏸]`
2. **Coordinator 自行修订**对应规格文档
3. Coordinator 对比新旧规格，在 `tasks.md` 标记：`[~]` 待修订 / `[↩]` 需返工
4. 👤 用户确认后，Coordinator 从第一个 `[~]` / `[↩]` 任务继续派发 DevAgent

详见 [`.sdd/spec-change.md`](../.sdd/spec-change.md)。

---

## 十三、Bug 优先级参考

| 级别 | 定义 | 处理策略 |
|------|------|---------|
| P0 | 线上崩溃 / 数据丢失 / 安全漏洞 | 立即中断当前任务，执行暂停协议 |
| P1 | 功能错误但有 workaround | 当前子任务完成后处理 |
| P2 | UI 问题 / 体验问题 / 边缘 case | 当前流程结束后处理 |
