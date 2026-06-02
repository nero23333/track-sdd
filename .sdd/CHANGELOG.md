# SDD Framework CHANGELOG

> 框架本身的版本记录。项目使用的框架版本见根 `.claude/CLAUDE.md` frontmatter 的 `sdd_framework_version` 字段。

---

## v1.2.0 (2026-05-30) — 源文档对齐体系 + 落盘工具修复

要解决的问题：用户在缺少一份"全局的、详细的、能形成完整功能闭环"的源文档时就启动 epic，开发会随推进渐进漂移，最终偏离实际需求、被迫大规模返工甚至整体回滚。本版把"事故后才发现"的偏移，系统性前移到"启动前 / 编码前 / 验收前"三道闸，把损失单位从"整个 epic"降到"单 feature / 单文档"。

### 修复

- **落盘工具配置 bug**：`walkthrough-agent` / `integ-agent` 定义声称"写报告到文件"却缺 `Write` 工具，落盘需占用 Coordinator 上下文代写；`review-agent` 靠 PowerShell 写文件踩中文 BOM 红线。三者 frontmatter `tools` 统一补 `Write`。

### 新增

- **`align-agent`** 子 Agent（第 7 个），承载源文档对齐校验，4 mode：
  - `gate_check`：epic 启动门禁，对源文档做五项证据锚定覆盖矩阵（能力清单/边界非目标/数据模型或接口意图/验收口径/依赖约束），缺口不可被静默吞掉
  - `epic_align`：vision/roadmap ↔ 源文档
  - `feature_align`：feature 文档 ↔ epic ↔ 源文档
  - `impl_align`：实现 ↔ feature ↔ epic ↔ 源文档
- **`.sdd/alignment-protocol.md`**：源文档对齐权威定义——权威模型（已登记裁决 ▶ 源文档 ▶ 未登记表述）、五项门禁 checklist、漂移三态、裁决摩擦分级、收尾硬阻断、源文档演进协议、漂移处置决策树
- **示例**：`.spec/examples/epics/sources-README.md`（对齐层模板）+ `alignment.md`（漂移报告/覆盖矩阵格式）

### 变更

- **`epic.md`**：步骤 0 改为**源文档门禁**（不允许即兴启动，无源文档/缺口未豁免→拒绝）+ 步骤 2.5 epic_align；源文档副本 verbatim 不可改正文
- **`dev.md`**：步骤 3.5 feature_align（编码前）+ 步骤 7.6 impl_align（编码后）+ 步骤 10 收尾硬阻断（`待处置`漂移=0 才能进 ✅ 完成）；仅属 epic 的 feature 触发
- **根 `.claude/CLAUDE.md`**：核心原则 6/7 + 新增原则 14；子 Agent 表 6→7；工作分工 + 硬约束 13 + 可写清单（sources/README）+ §4.1/4.2/4.3/4.5 + §五流程入口/即兴启动同步
- **`dashboard.md`**：「活跃 Epic」表新增「待处置漂移数」列
- **`state-machine.md`**：转换 #6（→ Done）附加对齐硬阻断前置 + 关系表 alignment-protocol 行
- **`sync-protocol.md`**：新增场景 7（对齐机制变更同步清单）

### 顺带补齐（修复模板既有不完整）

- 补回 v1.1.0 起 CHANGELOG 已声明、但模板仓库实际缺失的文件：`.claude/agents/analysis-agent.md` + 全部 `.spec/examples/`（epics / features / bugfix / refactor / analysis 各模板）。此前这些被 CLAUDE.md / workflows 引用却未随模板交付，新项目接入即断链。

### 设计原则

- **人是对齐最终权威，align-agent 是辅助安全网**：让用户自写源文档 = 让用户保留审核能力，而非过度信任 AI；源文档方向错误不属 SDD 责任
- **反告警疲劳**：漂移三态跨轮继承 + 重复漂移升级 + 收尾硬阻断 + 裁决摩擦分级 + dashboard 计数
- **主 Agent 零总结**：align-agent 落盘后 Coordinator 只转述路径，确保用户全程深度参与、对功能保持把控

---

## v1.1.1 (2026-05-18) — analysis 流程触发启发式

修复：v1.1.0 新增 analysis-agent 后，Coordinator 缺少"何时主动建议进入 analysis 流程"的触发规则，导致用户用自然语言（如"分析当前系统是否具备 X 能力"）发起分析时，Coordinator 走入"闲聊 / 需求讨论"分支自行 Glob/Grep 回答，绕过 analysis-agent。

### 变更

- 根 `.claude/CLAUDE.md` 新增 §5.1.1「流程触发启发式」：列出 feature_scan / class_deepdive / audit 三种 mode 的触发模式 + 反面清单 + 与"闲聊例外"的边界
- 根 `.claude/CLAUDE.md` §三·五 Coordinator 硬约束第 9 条扩写：闲聊例外**带 analysis 触发反例外**——命中触发词必须建议派发 analysis-agent，禁止自行 Glob/Grep + 文字回答替代
- 根 `.claude/CLAUDE.md` §三·五 工作分工表追加"功能切片 / 关键类深入 / 代码审计分析 → AnalysisAgent"行
- `.sdd/workflows/analysis.md` 步骤 1 顶部追加触发口令识别引用

---

## v1.1.0 (2026-05-18) — 新增 analysis-agent

### 新增

- **`analysis-agent`** 子 Agent（第 6 个），承接原 `analysis.md` 流程的全部分析产出工作（此前由 Explore + general-purpose 临时编排）
- 三种 mode：
  - `feature_scan`：用户一段自然语言功能描述 → 输出 8 维度功能切片报告（含 mermaid 强制图）
    1. 功能是否具备（✅/🟡/❌/📦 已归档遗存四态）
    2. 业务流程（mermaid sequence/flowchart）
    3. 关键类清单
    4. 关键类协作流程
    5. 详细调用链（含跨模块跳点、事务/异步/MQ 标注）
    6. 模块依赖关系（mermaid graph）
    7. 预留拓展点
    8. 风险点（含历史 Bug 复发关联）
  - `class_deepdive`：用户显式指定一个关键类 FQCN → 按 4-8 维度重组装 + Public API 全表 + 入口反查表
  - `audit`：沿用旧 findings 形态（debt / security / performance）
- 新增模板：
  - `.spec/examples/analysis/report.md`（feature_scan 模板）
  - `.spec/examples/analysis/class-deepdive.md`（class_deepdive 模板）

### 变更

- `.sdd/workflows/analysis.md` 重写：从"Explore + general-purpose 编排清单"改为"派发 `analysis-agent` 的编排清单"
- 根 `.claude/CLAUDE.md` 3.5 / 4.5 节：子 Agent 表从 5 个扩展为 6 个

### 设计原则

- **spec_index 由 Coordinator 预生成内联**：含 active + archived 的 features/bugfix/refactor/epics 全树索引，避免 agent 自己 Glob 整树（与 SDD 11 条原则"上下文复用"对齐）
- **Coordinator 严禁读报告内容**：仅转述路径给用户，二轮 class_deepdive 必须由用户显式发起（Coordinator 不主动建议）
- **mermaid 强制**：所有流程图 / 类图 / 依赖图必须 mermaid，不降级 ASCII
- **每条事实附 file:line 证据**，不允许无证据下结论；信息不足时标注 ⚠ 而非编造

---

## v1.0.0 (2026-05-18) — 初始发布

SDD（Specification-Driven Development）框架首发版本。核心特性：

### 角色模型

- **Coordinator（主会话）**：极简瘦身。只做① 初始上下文加载；② 与用户对话采集需求 + 写 spec 文档；③ 派发子 Agent；④ 转发用户回复给阻塞中的子 Agent；⑤ 维护状态文件（dashboard / status / bugs 索引）；⑥ git 提交。不写代码、不读 rules、不汇总报告、不输出引导。
- **5 个子 Agent**：
  - DevAgent：Task 级编码 + Task 内自洽推演
  - ReviewAgent：代码评审（新鲜上下文）
  - WalkthroughAgent：业务路径推演（与 ReviewAgent 并行派发）
  - TestAgent：覆盖 feature / bugfix / refactor / epic 全部测试阶段——环境检查、数据准备、测试引导、验收引导、（按需）通过 api-test Skill 执行接口测试
  - IntegAgent：Epic 集成审查（20% / 40% / 60% / 80% / 100% 阈值触发）
- **4 个 Skills**：
  - api-test：PowerShell HTTP 接口测试（封装中文 UTF-8 字节流处理）
  - db-query：MySQL 只读查询（写操作输出 SQL 让用户执行）
  - snowflake-id：64 位雪花 ID 生成
  - bcrypt-hash：BCrypt 密码 hash / 校验

### 编码与运行时验证分离

- 编码阶段：DevAgent 仅写代码 + Task 内自洽推演；**不编译、不写单元测试、不发 HTTP 请求**
- 运行时验证延后至验收阶段，由 TestAgent 输出引导文件，**用户在自己的环境手动执行**
- 验收阶段如需 AI 协助某接口验证 → TestAgent 调 api-test Skill 完成

### 子 Agent 输出契约

- 详细产出统一**写入文件**：dev-reports / review-reports / walkthrough.md / test-guide.md / acceptance-guide.md / test-reports / integ-reports
- 返回 Coordinator 仅一行摘要 + 路径
- Coordinator **不二次汇总**，只把路径转述给用户；用户需要详情自行打开文件

### 阻塞中转协议

- 子 Agent 不直接与用户对话
- 所有暂停求助以 `⏸ BLOCKED` 结构体返回（含 `reason` / `need_from_user` / `resume_with` / `detail_file`）
- Coordinator 原样转述 `need_from_user` + `resume_with` → 用户回复后用 `resume_payload` 重派同一 Agent

### 测试数据约束

- DDL 变更：DevAgent 必须更新 `sql/<对应文件>` 的完整建表语句（**严禁追加 ALTER**）
- 测试数据：DevAgent 为每个 feature / bugfix 单独生成 `sql/test-data-<name>.sql`（**严禁修改 `data.sql`**）
- 测试数据要求：全量覆盖 + 固定 ID 9001+ + 外键闭环 + 可重复执行（开头 DELETE 清理段）

### 工具约束

- **全框架禁用 Bash**：所有 shell 操作走 PowerShell；PowerShell 5.1 不支持 `&&`，串联用 `; if ($?) { ... }`
- **HTTP 请求强制 UTF-8 字节流**：发请求带中文 body 时必须用 `[System.Text.Encoding]::UTF8.GetBytes($json)` + `charset=utf-8`
- HTTP 接口测试统一走 `api-test` Skill；DB 查询走 `db-query` Skill

### 任务设计

- 横切优先（按业务方向，不按技术层）
- 单模块 Task（不允许跨 Maven 子模块 / 跨端混合）
- DAG 至少一层并行
- 每个 Task 默认 = 1 subtask
- tasks.md frontmatter 仅声明 `parallel_layers`
