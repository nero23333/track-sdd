# 文档同步协议（sync-protocol.md）

> 在执行涉及"框架文件结构"变更的任务时，Coordinator **必须**按本协议同步相关引用。
> 不依赖人记得。增减规则、教训分类、Agent、workflow 等都属于此范围。
> 这是 Coordinator 的维护职责，不需要专用 Agent。

---

## 触发时机

- 用户明确说"我想增加一个规则文件 / 删除某个 Agent / 调整 lessons 分类" → Coordinator 主动按本协议执行同步
- 用户编辑了框架文件后让 Coordinator 检查 → Coordinator 用本协议作为 checklist 比对扫描
- Coordinator 在会话启动时**不主动扫描**（避免增加启动成本）；只在变更动作之后同步

---

## 同步清单

### 场景 1：新增 / 删除 `<backend>/.claude/rules/*.md`

需要同步：

| 目标 | 同步内容 |
|------|---------|
| `<backend>/.claude/CLAUDE.md` 第四节 | 规则文件索引表增减行；维持顺序与命名一致 |
| `<backend>/.claude/CLAUDE.md` 第三节 | 如果新规则承接某条铁律，更新"详见"列指向新文件 |
| `.claude/agents/dev-agent.md` | "第 1 步：加载相关编码规范"的按需加载映射表增减行 |
| `.claude/agents/review-agent.md` | "第 2 步：加载评审标准"的按需读取规则列表增减项 |

### 场景 2：新增 / 删除 `.sdd/lessons/<category>.md`

需要同步：

| 目标 | 同步内容 |
|------|---------|
| **新分类文件本身** | **必须含完整 frontmatter triggers**（`category` / `display_name` / `triggers.keywords` / `triggers.file_paths` / `triggers.module_hints` / `triggers.task_types`；测试场景类追加 `testing_context: true`）。**缺失视为同步未完成，Coordinator 必须补齐才能继续**。 |
| `.sdd/lessons/index.md` 分类目录表 | 增减行 + 调整条目数 + 填 `Triggers 摘要` 列（≤80 字，挑最有辨识度的 keywords + module_hints） |
| `.sdd/lessons/index.md` 推荐起步分类 | 新分类首次创建时同步追加描述（便于其他项目移植参考） |
| `.claude/agents/dev-agent.md` | 第 1.5 节"经验教训"段落仅描述 triggers 加载机制，新增分类**不需要**改 Agent 文件（由 index.md 表驱动） |
| `.claude/agents/review-agent.md` | 第 2 步"通用必读" lessons 段落同上：仅描述机制，分类增减不需改 Agent |

> 仅追加新教训到现有分类**不触发**本场景；只有增减分类文件才触发。
>
> **frontmatter triggers 字段说明**：
> - `keywords`：高辨识度术语数组（建议 10-20 个），用于子任务文本匹配
> - `file_paths`：glob 模式数组（可为空 `[]` 表示不靠路径触发）
> - `module_hints`：模块名数组（可为空 `[]` 表示不限模块）
> - `task_types`：`dev` / `bugfix` / `refactor` / `analysis` / `epic` 中的若干
> - `testing_context`（可选 boolean）：true 表示测试/调试场景无差别必读

### 场景 3：新增 / 删除 `.claude/agents/*.md`

需要同步：

| 目标 | 同步内容 |
|------|---------|
| 根 `.claude/CLAUDE.md` 第 3.5 节 | 子 Agent 表增减行 + 标题改为"N 个子 Agent" |
| 根 `.claude/CLAUDE.md` 第 4.5 节 | "子 Agent 定义文件"清单增减行 |
| 受影响的 `.sdd/workflows/*.md` | 如果新 Agent 改变了某流程的派发逻辑，更新对应步骤的派发示例 |
| `.sdd/sync-protocol.md` | 如果新 Agent 引入新的同步场景，本文件追加场景 |

### 场景 4：新增 / 删除 `.sdd/workflows/*.md`

需要同步：

| 目标 | 同步内容 |
|------|---------|
| 根 `.claude/CLAUDE.md` 第五节 | "流程入口"段落增减分支 |
| 根 `.claude/CLAUDE.md` 第 4.1 节 | "流程控制文件"表增减行 |

### 场景 5：修改任何 Agent 的输入字段约定

需要同步：

| 目标 | 同步内容 |
|------|---------|
| 引用该 Agent 的 `.sdd/workflows/*.md` | 派发示例 prompt 中的字段（保持与 Agent 定义一致） |
| 与该 Agent 协作的其他 Agent | 输出格式（如果存在依赖，例如 DevAgent 的产出会被 ReviewAgent 评审） |
| Coordinator 派发逻辑 | `shared_context` 字段定义变化时同步所有 workflow 的派发示例 |

### 场景 6：修改根 `.claude/CLAUDE.md` 的 Agent 派发协议（3.5 节）

需要同步：

| 目标 | 同步内容 |
|------|---------|
| 所有 `.sdd/workflows/*.md` | 顶部"本文件是 Coordinator 编排清单"声明 + 派发示例 |
| 所有 `.claude/agents/*.md` | 如果协议变更影响 Agent 行为，对应调整系统提示 |

### 场景 7：修改源文档对齐机制（`alignment-protocol.md` / `align-agent` / 门禁 / 漂移处置）

需要同步：

| 目标 | 同步内容 |
|------|---------|
| `.sdd/alignment-protocol.md` | 权威定义本体（权威模型 / 五项 checklist / 三态 / 收尾硬阻断 / 决策树）；其余文件与之冲突以其为准 |
| `.claude/agents/align-agent.md` | 4 mode 行为（gate_check / epic_align / feature_align / impl_align）+ 报告契约 |
| `.sdd/workflows/epic.md` | 步骤 0 门禁、步骤 2.5 epic_align、规格变更段源文档不可改约束 |
| `.sdd/workflows/dev.md` | 步骤 3.5 feature_align、步骤 7.6 impl_align、步骤 10 收尾硬阻断 |
| 根 `.claude/CLAUDE.md` | §三 原则 6/7/14、§三·五 子 Agent 表 + 工作分工 + 硬约束 13 + 可写清单、§4.1/4.2/4.3/4.5、§五 流程入口 + 即兴启动 |
| `.sdd/dashboard.md` | 「活跃 Epic」表「待处置漂移数」列 |
| `.sdd/state-machine.md` | 转换 #6（→ Done）附加对齐硬阻断前置 + 关系表 alignment-protocol 行 |
| `.spec/examples/epics/` | `sources-README.md` / `alignment.md` 示例 + `README.md` 索引 |

---

## 执行步骤

Coordinator 在触发场景成立时：

1. **扫描** 受影响的目标文件列表（按本协议表格）
2. **比对** 当前状态与变更目标之间的 diff
3. **逐项 Edit** 同步内容
4. **复述** 给用户："已同步以下 N 个文件：[列表]，请确认"
5. 👤 用户确认后才算同步完成

## 失败兜底

- 同步过程中发现某个引用文件已经被手工修改过且与本次扫描结果不一致 → **停下来询问**用户哪份是权威，不擅自覆盖
- 同步过程中发现表/列表的结构超出协议描述（如出现协议里没列的字段）→ **询问用户**是否要更新本协议本身

---

## 关联文件

| 文件 | 说明 |
|------|------|
| 根 `.claude/CLAUDE.md` | 顶层协议、文件位置总表 |
| `<backend>/.claude/CLAUDE.md` | 后端铁律 + 规则索引 |
| `.claude/agents/*.md` | 子 Agent 系统提示词 |
| `.sdd/workflows/*.md` | 各流程派发清单 |
| `.sdd/lessons/index.md` | 经验教训分类索引 |
