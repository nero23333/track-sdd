# 基础设施前置依赖协议（infra-prereq.md）

> 适用范围：dev / bugfix / refactor 流程中，凡涉及代码之外的基础设施变更（数据库 DDL、配置、MQ 资源、第三方凭证、依赖包等），统一遵循本协议。
> 解决问题：避免出现"AI 已写完依赖某新表的 APT 常量的代码 → 编译失败 → 才发现表没建"这类反复返工。

---

## 一、为什么需要这个协议

代码之外的基础设施变更**通常由用户在外部系统手动执行**（数据库管理工具、配置中心、MQ 管理后台、运维平台等）。AI 无法代为完成，但 AI 编写或运行的代码可能强依赖这些变更已就位：

| 典型踩坑场景 | 失败时机 |
|------|---------|
| MyBatis Flex APT 依赖表存在才能生成字段常量 | 编译期 |
| Spring 启动时连接未创建的 MQ Exchange | 启动期 |
| 代码读取未配置的环境变量 / Nacos key | 启动期 |
| 调用未授权的第三方 API（缺凭证） | 运行期/验收期 |
| 引用本地仓库未安装的私服 SDK | 编译期 |
| 多语言 key 缺失导致 i18n 兜底 | 验收期 |

本协议在每个流程中**设置 3 个强制暂停点**，让 AI 在跨越各阶段前主动核对，避免无声越界。

---

## 二、依赖分类与就位时机

### 类别枚举

**后端类**：

| 类别 | 适用场景 |
|------|---------|
| `db-schema` | 数据库 DDL：建表、加字段、改字段类型、加索引等 |
| `db-data` | 基础数据：字典表、初始化数据、配置参数等 |
| `config` | 配置中心 key、环境变量、application.yaml 新增项 |
| `mq` | MQ Exchange / Queue / Topic / 死信队列声明 |
| `cache` | 缓存键命名空间、Redis 配置（仅限需运维介入的项） |
| `third-party` | 第三方服务凭证、域名、回调地址、白名单 |
| `dependency` | 私服 SDK、本地仓库 jar、Node 私有包等 |
| `i18n-backend` | 后端多语言文案翻译（`messages_*.properties` 各语言文件） |

**前端类**：

| 类别 | 适用场景 |
|------|---------|
| `frontend-env` | 前端环境变量（`.env` / `.env.development` / `VITE_*` 等） |
| `frontend-mock` | 后端 API mock 数据、第三方 SDK mock（开发期未联调时） |
| `frontend-deps` | 前端依赖：npm install、第三方 SDK 凭证（Airwallex / COS / Stripe 等） |
| `frontend-asset` | 字体文件、图标包、设计稿切图、视频/图片素材 |
| `frontend-i18n` | 前端多语言文件（`locales/zh.json` 等 5 种语言同步） |

**桌面端类**（Tauri 项目）：

| 类别 | 适用场景 |
|------|---------|
| `desktop-cert` | Tauri 签名证书（生产构建必需）、Apple Developer ID、Windows code signing |
| `desktop-capability` | `capabilities/*.json` 权限声明（fs / shell / notification 等） |
| `desktop-icon` | 应用图标多尺寸（`icons/*.png/.ico/.icns`） |

**跨端类**（前后端混合开发专用）：

| 类别 | 适用场景 |
|------|---------|
| `cross-stack-api` | 前端任务依赖的后端 API 已部署到本地 dev 环境（编译通过 + 服务启动 + 接口可访问） |
| `cross-stack-token` | 跨端身份认证配置：CORS 白名单 / Token header 名一致 / Cookie domain 配置 |
| `cross-stack-mock` | 后端 API 暂未就绪时，前端开发期需要的 mock 数据或 mock 服务地址 |
| `cross-stack-contract` | 前后端共享的接口契约文档（如有：OpenAPI / Swagger 文档）已更新 |

**其他**：

| 类别 | 适用场景 |
|------|---------|
| `other` | 不属于上述任何一类，但需要用户手动操作的项 |

### 阶段枚举

| 阶段 | 定义 | 强制暂停点 |
|------|------|-----------|
| `before-coding` | 缺失会导致编码无法进行（如 APT 失败） | 编码开始前 |
| `before-self-check` | 编码可完成但自检/启动会失败 | 自检命令执行前 |
| `before-acceptance` | 编码与自检均可完成，但用户验收会失败 | 验收指引输出前 |

判断阶段的简单规则：

```
该依赖项若不就位，代码会在什么时候失败？
├── 编译失败 / IDE 报错 → before-coding
├── 服务启动失败 / 单元测试失败 → before-self-check
└── 用户操作时报错 / 业务路径走不通 → before-acceptance
```

### 跨端依赖的特殊判断规则

`cross-stack-*` 类别**不适用**于上述"编译失败 / 启动失败 / 用户操作失败"三段式 —— 前端 `type-check` 与 `build` 都不连后端，跨端 API 缺失不会在编译期或构建期暴露。按以下规则判断默认阶段：

| 类别 | 默认阶段 | 判断依据 |
|------|---------|---------|
| `cross-stack-api` | `before-self-check` | 前端 light test 跑 type-check + build 不需要后端可达，但 light test 含 DevTools Network 验证清单时必须后端 API 已部署。保守归入 self-check。 |
| `cross-stack-token` | `before-acceptance` | 编译 / 构建 / 类型检查均不感知，用户登录态实际测试时才暴露（CORS 拒绝 / token 解析失败等） |
| `cross-stack-mock` | `before-coding` | 前端开发期就需可调用的 mock 数据或 mock 服务地址；缺失会阻塞编码 |
| `cross-stack-contract` | `before-coding` | 前后端字段对齐基准（如 OpenAPI 文档）缺失会同时阻塞双端编码 |

**Coordinator 编写 tasks.md 时若遇到 cross-stack-* 类别，必须按上表填充阶段字段，不得套用上方三段式默认推断。**

---

## 三、清单格式

每份 tasks.md **顶部必须包含**「## 基础设施前置依赖」段落（AI 在生成 tasks.md 时一并产出）。

### 模板

```markdown
## 基础设施前置依赖

> 在跨越对应阶段前，AI 须暂停并逐项与用户核对。
> 若本任务确无任何基础设施依赖，明确写：「本次任务无基础设施前置依赖」。

| # | 类别 | 阶段 | 描述 | 阻塞子任务 | 核验方式 |
|---|------|------|------|-----------|---------|
| 1 | db-schema | before-coding | 新增 tb_agent_session 表（DDL 见 technical.md §3.2） | 任务 2.1 | DESCRIBE tb_agent_session 返回字段列表 |
| 2 | mq | before-self-check | 创建 agent.event.exchange + agent.session.queue（及 DLX） | 任务 4.1 | RabbitMQ 管理后台可见对应资源 |
| 3 | config | before-acceptance | 配置 AGENT_LLM_API_KEY 环境变量 | — | 启动时不报 missing key |
| 4 | third-party | before-acceptance | 在 OpenAI 控制台开通 chat-completions 调用配额 | — | 测试请求返回 200 |
```

### 字段说明

- **类别**：见类别枚举
- **阶段**：见阶段枚举
- **描述**：具体动作 + 关键参数指向（DDL 详情指向 technical.md 段落，不在表格内复制冗长内容）
- **阻塞子任务**：缺失时哪个子任务会失败，便于用户判断优先级（无具体阻塞填 `—`）
- **核验方式**：AI 用于事后再次确认时的判断依据（一条命令或一句可观察现象）

---

## 四、强制暂停点

### 暂停点 1：跨越到「编码实现」阶段前

**触发位置**：dev 步骤 3 开始前 / bugfix 步骤 5 开始前 / refactor 步骤 5 开始前

**AI 行为**：

1. 从 tasks.md 抽取所有 `before-coding` 类项
2. 若清单为空，输出"本任务无编码前必须就位的基础设施项，直接进入编码"，跳过本暂停点
3. 否则逐项询问：

   ```markdown
   ## 编码前基础设施核对

   以下项必须先就位，否则编码完成后会编译失败：

   - [ ] #1 db-schema: 新增 tb_agent_session 表
         核验方式：DESCRIBE tb_agent_session 返回字段列表

   请确认每项状态：
   - 全部已完成 → 回复「全部就绪，开始编码」
   - 部分未完成 → 列出未完成编号，我会等待
   - 主动跳过某项（承担风险）→ 列出跳过编号 + 理由
   ```

4. 用户回复"全部就绪"前，AI **不得开始任何编码**
5. 若用户主动跳过某项，AI 输出警告（明确指出会失败的子任务），并要求用户书面确认"我知道 X 任务将无法编译/运行"

### 暂停点 2：跨越到「自检」阶段前

**触发位置**：dev 步骤 6（测试）开始前 / bugfix 步骤 8 开始前 / refactor 步骤 8 开始前

**AI 行为**：与暂停点 1 同构，处理 `before-self-check` 类项。

### 暂停点 3：跨越到「用户验收」阶段前

**触发位置**：dev 步骤 8 验收指引输出前 / bugfix 步骤 10 / refactor 步骤 10

**AI 行为**：与暂停点 1 同构，处理 `before-acceptance` 类项。

未就位项即便用户决定跳过，也必须在验收指引「已知限制」段落中明示。

---

## 五、若 tasks.md 未生成清单段落

例外情况兜底：

- 任务拆分阶段 AI 漏写清单 → 在第一次暂停点触发时补齐
- AI 中途发现新增依赖项 → 立即在 tasks.md 末尾「## 基础设施前置依赖（中途追加）」追加，并按当前阶段是否已通过决定补暂停

**AI 不得在用户未知情的情况下，绕过任何阶段的核对继续推进。**

---

## 六、清单的生命周期

- tasks.md 中的清单**永久保留**——任务完成归档后仍然可查
- 验收通过后，AI 在 tasks.md 末尾追加「## 基础设施变更最终状态」记录每项的最终状态（已完成 / 跳过 / 部分完成），便于回溯

---

## 七、禁止事项

- 禁止 AI 在用户未确认 `before-coding` 项就位的情况下开始编码
- 禁止 AI 用"为了节省时间"为由跳过暂停点
- 禁止 AI 自行假设某项已就位（即便看似显然，如 application.yaml 已含某配置）——核对的依据必须来自用户的明确回复
- 禁止把 i18n 翻译以"待补充"的占位形式塞进代码——若 i18n 列入 `before-acceptance`，验收前必须完成翻译
