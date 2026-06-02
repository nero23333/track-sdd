# track-sdd

> **不跑偏 · 全程留痕**的 SDD 多 Agent 协同开发框架，面向 [Claude Code](https://claude.com/claude-code)。
> SDD = Specification-Driven Development（规格驱动开发）。把本目录内容铺到你的项目根目录、替换占位符即可使用。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Status](https://img.shields.io/badge/status-实战打磨-brightgreen)
![Made for](https://img.shields.io/badge/made%20for-Claude%20Code-8A2BE2)

---

## 一、这是什么

它不是一个库，也不是一个 CLI 工具，而是一套**给 AI 编程助手用的「开发宪法 + 流程剧本 + 分工协议」**。落地后，你与 AI 的协作会从「随便聊聊就开始改代码」升级为一条**可追溯、可中断恢复、有质量门控的流水线**：

```
需求 → 规格文档(人确认) → 拆 Task → 派子 Agent 编码 → 评审/推演 → 用户验收 → 归档
```

主会话（Coordinator）只做**编排、写规格、派发、转发、维护状态**；真正的编码、评审、推演、对齐、测试由**7 个专用子 Agent** 完成，详细产出全部落盘成文件，主会话只转述路径——上下文不爆炸，过程全程留痕。

## 二、实战验证（Battle-tested）

本框架**诞生于「项目 A」**（作者与 1 位伙伴在做的一个 IoT 智能硬件平台，处商业 MVP 阶段，此处匿名）：作者用约 **2 天**搭出框架雏形，实战 1 天后将其移植进 e2o 作为并行的迭代优化场——两个真实项目共同把它打磨至今。框架的每条硬规矩（源文档门禁、设计红线、编码与运行时验证分离…）都对应一次真实开发中的代价，不是凭空设计。

**项目 A —— IoT 智能硬件生态平台（框架诞生地、最重度实战场，2 人主力）**

三周出头、**721** 次提交（`feat` 208 / `fix` 115 / `refactor` 19 …），做出一个**三端全栈软件项目**：后端 Java 21 + Spring Boot 4、React 管理后台、Taro 小程序（整个硬件平台另有设备固件，由独立团队 / 仓库负责，不计入此处的 2 人 3 周）。但真正说明框架价值的不是「量大」，是**在这个速度下架构没塌**——

- **架构没塌**：11 个 Maven 业务模块**依赖无环、严格分层**，统一 `/api/v1` + Sa-Token 权限粒度到 `module:resource:operation`，**75 个 Controller** 仍保持一致的结构与约定。三周高速迭代里，多数团队会写成一个大泥球，这套流程没让它塌。
- **广度是真生态、不是 CRUD demo**：订单全生命周期、IoT 设备管理（MQTT + OTA）、语音多 Agent 编排、生产质检、仓储溯源。
- **过程全程留痕**：**123** 个 Feature 规格 + **58** 个 Bugfix 规格（含根因分析与复发防御），另有 Refactor / Analysis / Epic 规格——缺陷边写边抓、决策有据可查。

> **这正是框架的价值**：它把「两人」放大成了「**两人 + 一套不会忘事的纪律**」——大产出靠纪律放大，而非靠人堆。客观讲，作为「工程能力 + 方法论」的证明这是 A 级；作为产品仍在 MVP 收尾（功能主体已成型，端到端全链路验证仍在进行）。而让 2 人 3 周盖到这个程度的，正是这套框架的纪律，不是手速。

**项目 B —— e2o 企业级智能电商平台（作者 1 人独立开发，历时约 9 个月）**

如果说项目 A 证明「框架能在高速下扛住广度」，e2o 证明的是另一件同样难的事：**一个人，独立扛起一个有真实技术纵深的多端企业平台**——而且这套开发纪律，正是从这个项目里熬出来的。

四端独立工程、Spring Boot 3 多模块后端（auth / system / product / cs / ai / portal / mq / file-storage / mail / codegen … 12 个子模块），纵深绝非 CRUD：

- **Elasticsearch 五语种独立索引**（中/英/德/日/法）全文检索 + suggest 联想，RabbitMQ 异步增量同步 + 每日定时全量重建；
- **WebSocket 双端实时客服**：消息 ACK 确认、离线待投递队列、会话转接、撤回同步、满意度评价闭环；
- **Tauri 2 桌面客服端**：本地 SQLite 主存储 + 服务端兜底审计、多窗口 + 系统托盘 + 托盘通知、腾讯云 COS STS 临时凭证直传；
- **AI Agent + Orchestrator**：意图识别路由到选品推荐 / FAQ 检索 / 规格书 PDF 生成等多 Agent，SSE 流式 + 多轮上下文持久化；多模态 LLM 从规格书图片提取产品信息回填后台。

**这套框架固化的纪律，是在 e2o 上手工打磨出来的。** e2o 的开发跨越约 9 个月（2025 年 9 月起），经历三个阶段：网页 Claude 辅助 → Claude Code + 手写规格文档交付实现 → 接入 SDD 框架。早在框架成形之前，作者就已在手工实践「规格先行、文档在上下文外写好再交付实现」——后来在项目 A 上用约两天把这套手工纪律固化成框架雏形，又移植回 e2o 持续迭代。也就是说：**纪律生于 e2o 的长跑，框架成形于 A 的冲刺，两边互相喂养。** 接入框架后 e2o 沉淀的框架资产为 10 Feature / 4 Bugfix / 1 Epic / 2 Refactor / 1 Analysis（仅接入框架后的增量）。

> **两个项目互为补充的证据**：A 是「2 人 / 3 周 / 框架下的爆发式广度」，e2o 是「1 人 / 9 个月 / 纵深 + 耐力，框架纪律的源头」。一套方法论同时站得住这两种极端——一个团队的高速冲刺，和一个人的长线深耕——才说明它不是为某一种节奏定制的。

**模型组合（实测）**

两个项目都用 **Claude Code** 搭配下列模型**混合**开发，框架对它们的适配实测如下：

| 组合 | 实测效果 |
|------|---------|
| Claude Code + Claude Opus 4.7 / 4.8 | ✅ 非常好 |
| Claude Code + DeepSeek V4 Pro | ✅ 非常好 |
| Claude Code + MiMo | ⚠️ 较差 |
| 其它模型 | 尚未尝试 |

> 上述前两种组合是这两个项目的开发主力，混合使用、效果都很好。

## 三、核心理念

1. **规格先行**：编码前必有确认过的设计文档（product / technical / tasks）
2. **人工门控**：标记 👤 的节点必须等用户明确确认，AI 不得擅自跨越
3. **极简 Coordinator**：主会话只编排，不写代码、不汇总报告、不输出测试引导
4. **子 Agent 输出契约**：详细产出写文件，只回主会话一行摘要 + 路径，主会话只转述路径
5. **阻塞中转**：子 Agent 不直接对话用户，通过 `⏸ BLOCKED` 结构体抛回，主会话原样转述
6. **编码与运行时验证分离**：编码阶段不编译 / 不跑测试 / 不发请求；运行时验证延后到验收阶段由用户手动执行
7. **源文档对齐**：Epic 不允许即兴启动，须由用户提供能形成完整功能闭环的源文档并过门禁；全程保持「源文档 ↔ epic ↔ feature ↔ 实现」对齐，未登记的偏离即「漂移」、必须处置

## 四、角色与协同

```
用户 ←→ Coordinator（主会话）
                ↓ 派发
 ┌──────────┬───────────┬──────────────┬───────────┬──────────┬──────────┐
 ↓          ↓           ↓              ↓           ↓          ↓          ↓
DevAgent ReviewAgent WalkthroughAgent AlignAgent TestAgent IntegAgent AnalysisAgent
                                                    ↓ 调用
                                          ┌─────────┼─────────┐
                                          ↓         ↓         ↓
                                      api-test  db-query  snowflake-id / bcrypt-hash
```

| 角色 | 职责 |
|------|------|
| **Coordinator** | 编排 + 写规格 + 派发 + 转发用户回复 + 维护状态文件 + git 提交 |
| **DevAgent** | Task 级编码 + Task 内自洽推演；DDL / 测试数据脚本同步生成 |
| **ReviewAgent** | 代码评审（新鲜上下文），与 WalkthroughAgent 并行派发 |
| **WalkthroughAgent** | 业务路径推演（golden / 异常 / 边界 / 跨端契约 / 并发 / 依赖拓扑） |
| **AlignAgent** | 源文档门禁（gate_check）+ epic / feature / 实现 三处对齐校验；只读，落盘漂移报告 |
| **TestAgent** | 全部测试阶段：环境/数据检查、测试引导、验收引导、（按需）调 api-test 执行 |
| **IntegAgent** | Epic 集成审查（20%/40%/60%/80%/100% 阈值触发） |
| **AnalysisAgent** | 功能切片 / 关键类深入 / 代码审计（只读，白话叙述 + mermaid 图） |

## 五、它解决什么问题

| 真实痛点 | 框架机制 |
|---------|---------|
| AI 聊着聊着就改代码，过程无迹可循 | 规格先行 + 人工门控 + 状态持久化，任意节点可中断恢复 |
| 长会话上下文爆炸、越聊越糊涂 | 子 Agent 产出落盘，主会话只持有一行摘要 + 路径 |
| AI「代码能跑就提交」，埋下运行期雷 | 编码与运行时验证分离 + ReviewAgent/WalkthroughAgent 双重把关 |
| 大型需求开发着开发着就跑偏、最后整体返工 | 源文档对齐门禁 + 三处对齐校验，把损失单位从「整 epic」降到「单 feature」 |
| 同一个 Bug 改了又犯（A→B→A 回归） | bugfix 流程内置历史 Bug 检索与复发检测 |
| 循环依赖用 `@Lazy` 绕过、运行期才炸 | 依赖循环设计红线，ReviewAgent/WalkthroughAgent 强制阻塞、不许降级 |

## 六、目录结构

```
your-project/
├── .claude/
│   ├── CLAUDE.md                    # 项目级宪法（接入时按项目填充占位符）
│   ├── agents/                      # 7 个子 Agent 定义
│   │   ├── dev-agent.md            review-agent.md      walkthrough-agent.md
│   │   ├── align-agent.md          test-agent.md        integ-agent.md
│   │   └── analysis-agent.md
│   └── skills/                      # 4 个 Skills
│       ├── api-test/  db-query/  snowflake-id/  bcrypt-hash/
├── .sdd/
│   ├── workflows/                   # 5 个流程定义：dev / bugfix / refactor / epic / analysis
│   ├── alignment-protocol.md        # 源文档对齐协议（epic 门禁 / 权威模型 / 漂移处置）
│   ├── state-machine.md             # 任务状态机权威定义
│   ├── interrupt.md  spec-change.md  infra-prereq.md  sync-protocol.md  abandon-protocol.md
│   ├── dashboard.md                 # 全局仪表板（动态文件，提供模板）
│   ├── bugs.md                      # Bug 索引（动态文件）
│   ├── lessons/                     # 经验教训库（按主题分类，按需加载）
│   ├── CHANGELOG.md
│   ├── test-credentials.md          # 测试凭证（gitignore，提供模板）
│   └── db-credentials.md            # DB 连接（gitignore，提供模板）
├── .spec/                           # 规格文档目录（按需创建）
│   ├── epics/<name>/                #   sources/(源文档+对齐表)  align-reports/
│   ├── features/<name>/  bugfix/<name>/  refactor/<name>/  analysis/<name>/
│   └── examples/                    # 规格文档「格式示例」（Coordinator 写规格前必读）
├── examples/
│   └── modules/                     # 各技术栈子模块的 .claude 规则「示例」（给人参考）
│       ├── java-spring-backend/  nodejs-backend/
│       ├── vue-frontend/  react-frontend/  flutter-client/
├── LICENSE  CONTRIBUTING.md  README.md  .gitignore
```

> **两类 examples 别混淆**：
> `.spec/examples/` 是**规格文档的格式示例**（vision / product / technical / tasks…），Coordinator 在写规格前会 Read 它来对齐结构。
> `examples/modules/` 是**各技术栈「子模块 `.claude` 规则集」的示例**，给你接入新项目、为某个子模块编写规范时照着写。

---

## 七、快速开始（项目接入）

### 1. 铺到项目根目录

```powershell
# 在你的项目根目录执行（会覆盖同名文件，先备份）
Copy-Item -Recurse -Force <path-to-sdd-template>/* .
# examples/ 仅作参考，可在接入后删除，不影响框架运行
```

### 2. 填充 `.claude/CLAUDE.md`

搜索替换以下占位符，并补全「项目概览 / 模块结构 / 铁律」三段：

| 占位符 | 替换为 |
|--------|-------|
| `<PROJECT_NAME>` | 项目名 |
| `<DEFAULT_BRANCH>` | 开发分支（`main` / `dev`） |
| `<BACKEND_LANG>` | 后端语言（`Java` / `Node.js` / `Go`…） |
| `<FRONTEND_FRAMEWORK>` | 前端框架（`Vue` / `React`…） |
| `<OTHER_CLIENTS>` | 其他端（桌面 / 移动…） |

### 3. 为每个子模块建立 `.claude` 规则集

参照 [`examples/modules/`](examples/modules/) 里对应技术栈的示例，在你项目的每个子模块下建 `.claude/CLAUDE.md`（精简版铁律 + 规则索引）+ `.claude/rules/*.md`（按需加载的细则）。AI 访问该模块目录时会自动加载其 `CLAUDE.md`。

### 4. 填充凭证模板（不提交）

- `.sdd/test-credentials.md`：本地测试账号 / 端点
- `.sdd/db-credentials.md`：本地 DB 连接

两者已在 `.gitignore`。

### 5. 准备 Skills 运行环境（按需）

```powershell
pip install bcrypt pymysql   # snowflake-id / bcrypt-hash / db-query 用到
```

PowerShell 5.1+ 已自带（Windows）。**纯前端 / 移动端项目可跳过**——这几个 Skill 是后端/Web 导向的。

### 6. 启动新会话验证

```
请读取 .claude/CLAUDE.md 和 .sdd/dashboard.md，告诉我当前任务状态。
```

预期 Coordinator 回应「当前无活跃任务，可启动新流程」。

---

## 八、如何驱动各流程

不需要记命令——用自然语言表达意图，Coordinator 会识别并确认后进入对应流程：

| 你想做的事 | 怎么说（示例） | 进入的流程 |
|-----------|--------------|-----------|
| 开发新功能 | 「我要做一个 XXX 功能」 | `dev`（product → technical → tasks → 编码 → 验收） |
| 修 Bug | 「XXX 报错 / 行为不对，复现路径是…」 | `bugfix`（先查历史 Bug 防复发，再分析修复） |
| 重构 | 「把 XXX 重构成 YYY，保持行为不变」 | `refactor`（行为等价约束） |
| 规划大型需求 | 「我准备做一个跨多模块的大系统」+ 提供源文档 | `epic`（须过 `gate_check` 源文档门禁） |
| 理解 / 审计代码 | 「分析一下 XXX 是怎么实现的」「排查 XXX 的安全/性能」 | `analysis`（只读，出报告） |
| 中断 / 恢复 | 「先暂停，去处理另一件事」 / 新会话续接 | `interrupt` 协议 |

**关键约定**：
- 每个 👤 节点 AI 都会停下来等你确认，沉默或模糊回复不算确认。
- 编码阶段不会真的编译/跑测试/发请求——这些延后到验收阶段，由你手动执行（TestAgent 会给你「手动测试引导」）。
- Epic **不允许「即兴启动」**——这是框架的硬门禁，详见下方专节。

### 源文档门禁：Epic 的硬性前置（无源文档即拒绝启动）

零散的 feature / bugfix / refactor 允许「即兴启动」——没有现成规格时，AI 会边对话边逐份生成规格、你确认后开工。**但 Epic（跨多 feature 的大型需求）是例外，框架对它设了一道硬门禁，这不是建议、而是会真正拦截的规则：**

- **必须先提供一份「权威源文档」**：一份能形成完整功能闭环的需求来源（PRD / 设计方案 / 立项书等），放进 `.spec/epics/<name>/sources/`。
- **`AlignAgent` 的 `gate_check` 会先验收这份源文档**：按「五项证据锚定覆盖矩阵」检查它是否真能支撑一个完整 epic。
- **没有源文档、或缺口未经豁免 → 框架直接拒绝启动**。你试图凭一句话即兴拉起一个 epic 时，Coordinator **不会**进入愿景编写，而是要求你先补齐源文档——它不会让你「先开起来再说」。
- 启动之后，框架全程锁定「**源文档 ↔ epic ↔ feature ↔ 实现**」四层对齐：编码前（`feature_align`）、编码后（`impl_align`）各一道对齐校验；任何未登记裁决的偏离都算「漂移」，必须处置，否则该 feature 不允许标记完成。

> **为什么这么硬**：大型需求最常见的失败模式，是「没有一份权威、能闭环的源文档就开干，规划随开发渐进漂移，最后整体返工甚至回滚」。这道门禁把「事后才发现跑偏」前移到启动前 / 编码前 / 验收前三道闸，把损失单位从「整个 epic」降到「单个 feature」。完整机制见 [`.sdd/alignment-protocol.md`](.sdd/alignment-protocol.md)。

---

## 九、内置 Skills 与环境约束

### 9.1 环境约束（默认面向 Windows + 中文）

- **禁用 Bash 工具**：所有 shell 操作统一走 **PowerShell**（5.1 不支持 `&&`，串联用 `; if ($?) { ... }`）。
- **HTTP 请求/响应强制 UTF-8 字节流**：带中文 body 时必须显式 UTF-8 编码，否则 PowerShell 默认 GBK 序列化会让后端解析乱码。原因与模板见 `.sdd/lessons/encoding-platform.md`，`api-test` Skill 已封装。
- 以上源于 Windows + 中文环境的真实踩坑。**非 Windows / 无中文需求的项目**可在接入后放宽（改回允许 Bash、去掉 UTF-8 字节流强约束）。

### 9.2 内置的 4 个 Skills（示例性，按栈取舍）

Skills 是被 **TestAgent 在验收阶段调用**的小工具。它们**默认偏后端 / Web**，是「一个 Java + MySQL 项目会用到」的示例配置，**不是框架必需**——接入时按你的技术栈保留、替换或删除：

| Skill | 作用 | 谁调用 | 接入建议 |
|-------|------|--------|---------|
| `api-test` | PowerShell HTTP 接口测试（封装登录取 token、UTF-8 中文字节流、报告落盘） | TestAgent | 有 HTTP 后端就保留；纯前端 / 移动端用不到 |
| `db-query` | 只读 SQL 查询（默认 MySQL，写操作拒绝并返回 SQL 给用户手动执行） | TestAgent | 换库改脚本里的驱动（`pymysql`→对应驱动）；无 DB 删除 |
| `snowflake-id` | 生成 64 位雪花 ID（造测试数据用） | TestAgent | 与后端 ID 策略无关，可保留；用不到可删 |
| `bcrypt-hash` | BCrypt 密码 hash / 校验（造测试用户用） | TestAgent | 同上 |

> 纯前端 / 移动端项目：这 4 个基本都用不上，删掉即可，TestAgent 的验收引导改为「真机 / 浏览器手动走查」。

### 9.3 按需改造 TestAgent（示例）

`.claude/agents/test-agent.md` **当前是为 Java + MySQL + HTTP 后端量身定制的**（用 `api-test` 发请求、`db-query` 查库、用 DDL/`test-data` SQL 准备数据）。换栈时按下表改它的「环境准备 / 数据准备 / 接口测试」三段即可，**流程骨架（编码与运行时验证分离、引导写文件、阻塞中转）不动**：

| 你的栈 | 把 TestAgent 里的这些改成 |
|--------|--------------------------|
| **Node.js + PostgreSQL** | 启动命令 `mvn`→`pnpm start`；DDL/`test-data.sql` → ORM `migrate` + `seed.ts`；`db-query` 驱动 `pymysql`→`psycopg`；接口测试仍可用 `api-test`（HTTP 通用） |
| **纯前端（Vue/React）** | 删掉 DB / SQL / `api-test` 段；「接口测试」改为「在浏览器手动走查的用例清单 + 期望结果」；环境准备改为 `pnpm dev` 起本地服务 |
| **Flutter 客户端** | 删后端 Skill 段；测试改为 widget/integration test 的**编写**（编码阶段不跑）+ 验收阶段「真机 / 模拟器手动走查」引导 |

最小改法（以 Node.js 为例）——只动 test-agent.md 的「验收阶段」一节：

```diff
- - **后端服务**：在 PowerShell 启动 Spring Boot（项目根 <backend>/）
- - **数据库准备**：执行 <backend>/sql/<file>.sql 完整建表 DDL → 再执行 test-data-<name>.sql
- - **接口测试**：走 api-test Skill（读 test-credentials → 登录取 token → 发请求）
+ - **后端服务**：在 PowerShell 启动 `pnpm start:dev`（项目根 <backend>/）
+ - **数据库准备**：执行 `pnpm prisma migrate deploy` → 再执行 `pnpm prisma db seed`
+ - **接口测试**：走 api-test Skill（HTTP 通用，仅需改 base URL 与登录端点）
```

> 改完后建议按 `.sdd/sync-protocol.md` 检查一遍：根 `.claude/CLAUDE.md` 的 Skills 表、`dev-agent.md` 的数据准备约定是否需要同步调整——这正是本框架强调的「文档同步」实践。

---

## 十、升级路径

本模板未来更新时：

- **可直接覆盖**：`.claude/agents/`、`.claude/skills/`、`.sdd/workflows/`、`.sdd/*-protocol.md`、`.sdd/state-machine.md` 等框架文件
- **需手工 diff 合并**：`.claude/CLAUDE.md`（含你的项目定制内容）
- **不要覆盖**：`.sdd/dashboard.md` / `bugs.md` / `lessons/` —— 这些是你项目的积累产物

---

## 十一、许可与开源

本项目以 **[MIT 许可证](LICENSE)** 开源，版权归 **tao**（2026）。

**这对使用者意味着什么**：

- ✅ 可自由用于个人 / 商业项目，可修改、可再分发、可闭源使用
- ✅ 把本框架「铺进」你的项目时，**请保留 `LICENSE` 文件**（MIT 唯一的强制要求是在副本中保留版权与许可声明）
- ❌ 不提供任何担保（按「原样」提供）

**为什么选 MIT**：本框架主体是 markdown 流程与提示词（外加少量工具脚本），没有需要专利条款保护的算法面；MIT 单文件、最宽松，最契合「复制进项目即用」的模板属性。若你的发行场景需要显式专利授权 / 商标条款，可平滑替换为 Apache-2.0。

**一个开源仓库通常会有的东西**（本模板已具备 ✅）：

| 文件 | 作用 | 状态 |
|------|------|------|
| `LICENSE` | 许可证正文，法律层面的授权依据 | ✅ MIT |
| `README.md` | 项目说明与使用文档 | ✅ |
| `CONTRIBUTING.md` | 贡献指南 | ✅ |
| `.gitignore` | 排除凭证 / 构建产物 | ✅ |
| `CODE_OF_CONDUCT.md` | 社区行为准则（社区变大后可加） | 可选 |
| `SECURITY.md` | 安全披露渠道 | 可选 |
| `.github/`（Issue/PR 模板） | 规范化协作 | 可选 |

## 十二、贡献

欢迎贡献流程改进、Agent/Skill 增强、各技术栈示例、以及你的真实实战数据（补充到「实战验证」一节）。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。
