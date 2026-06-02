# 经验教训索引

> 按主题分类的经验教训。AI 加载时**按 frontmatter triggers 命中决定**，不再凭主观判断"相关性"。
> 每个流程完成后，Coordinator 列出候选教训，用户选择后追加到对应分类文件。
> 累积超过 50 条时考虑按主题归档到子文件。
> 新增分类必须在 frontmatter 填写 triggers，详见 [`.sdd/sync-protocol.md`](../sync-protocol.md) 场景 2。

---

## 分类目录

| 分类 | 文件 | 条目数 | Triggers 摘要 |
|------|------|--------|---------------|
| 编码 & 平台 | [encoding-platform.md](encoding-platform.md) | 4 | UTF-8/GBK/PowerShell/Invoke-RestMethod 请求侧+响应侧/.ps1 文件 UTF-8 BOM/禁用 Bash；**任何测试/调试场景必读**（testing_context:true） |

> 已归档分类：`_archive/` 目录下（已失效或不再适用的教训）。
> 完整 triggers（keywords / file_paths / module_hints / task_types）见各分类文件 frontmatter；本表是快速命中索引，覆盖不全时以 frontmatter 为准。

---

## Agent 加载逻辑（按 triggers 命中）

DevAgent / ReviewAgent 加载 lessons 时按以下规则执行：

1. Read `.sdd/lessons/index.md`（即本文件）拿到"Triggers 摘要"
2. 对每个分类逐项判定，**命中任一维度即 Read 该分类完整文件**：
   - `subtask_content` / `spec_refs` 文本含 `keywords` 任一关键词
   - 当前任务涉及的文件路径匹配 `file_paths` 任一 glob 模式
   - `module_hint` 匹配 `module_hints` 任一项（`module_hints: []` 视为不限模块）
   - 当前 `flow_type` 在 `task_types` 列表中
3. **特殊规则**：frontmatter 含 `testing_context: true` 的分类（如 `encoding-platform`），**任何模块的测试/调试场景**（DevAgent 第 4 步 / ReviewAgent 评审涉及测试相关代码）均必读
4. 若摘要表不足判定，Read 对应分类文件 frontmatter 拿到完整 triggers 再决策
5. **判定结果必须在输出中列出**："已加载 lessons: [分类列表]；未加载 lessons: [分类列表]（命中条件不满足）"，便于审计

---

## 记录格式

```markdown
## YYYY-MM-DD [流程类型 / 任务名]
- **状态**：✅ 有效 (默认) / ⚠️ 待复核 / 🗑️ 已失效（含失效原因 + 失效日期）
- **现象**：发生了什么，造成了什么影响
- **教训**：本质原因，下次需要警惕的信号
- **下次怎么做**：具体可执行的预防措施
```

> 历史条目无 `状态` 字段时默认视为 ✅ 有效。新条目应明确标注。

---

## 触发时机

### 写入触发

每个流程完成（dev 步骤 10 / bugfix 步骤 10 / refactor 步骤 10 / epic 完结 / analysis 步骤 7）后，
Coordinator 主动列出本次流程中值得记录的经验教训候选项，用户选择需要记录的条目（可全部跳过）。

**放弃流程**（abandon-protocol）触发时也提示沉淀教训，且**反向教训特别有价值**。

### 复核触发（生命周期管理）

以下时机 Coordinator 主动询问用户复核：

| 触发时机 | 复核范围 |
|---------|---------|
| Epic 完结时 | 本 epic 涉及模块的相关教训 |
| 大型 refactor 完结时 | 重构涉及模块的相关教训（重构很可能让旧教训失效） |
| 用户手动触发 `/lessons review` | 全部教训或指定分类 |
| 单分类条目数超 15 | 提示用户考虑归档或拆分子主题 |

**复核问题模板**：

```
以下 [N] 条教训涉及本次任务范围，请逐条标记状态：

[条目摘要]
- ✅ 仍有效，保留
- ⚠️ 待复核（暂存，下次再决定）
- 🗑️ 已失效（请说明失效原因，如"AesUtils 已创建，原教训不再适用"）
```

### 失效条目处理

用户标记 🗑️ 已失效的条目：

1. **不直接删除**（保留作为反思参考）
2. 修改条目状态字段为 `🗑️ 已失效（YYYY-MM-DD 原因：xxx）`
3. 累积失效条目 ≥ 5 条时，Coordinator 提议批量归档到 `lessons/_archive/<category>-YYYY.md`
4. 归档时 `index.md` 该分类条目数不计已失效项

---

## 生命周期状态枚举

| 状态 | 含义 | 加载行为 |
|------|------|---------|
| ✅ 有效 | 当前仍适用 | DevAgent / ReviewAgent 正常加载 |
| ⚠️ 待复核 | 不确定是否仍适用 | 加载并提示"此教训需复核" |
| 🗑️ 已失效 | 已不适用 | **不加载到 Agent 上下文**，但保留文件内容 |

---

## 推荐起步分类（新项目时）

- `db-patterns.md` — 数据库 schema 设计、预置 SQL、外键关联
- `llm-integration.md` — LLM 接入、结构化输出、模型选型（若涉及 LLM）
- `async-threading.md` — 异步、线程池、并发计数、afterCommit
- `encoding-platform.md` — 编码（UTF-8/GBK）、平台差异（Windows curl 等）。**强烈建议第一个建立**，模板已附 PowerShell UTF-8 请求侧+响应侧 + .ps1 BOM + 禁用 Bash 四条核心条目
- `api-design.md` — REST API 设计、参数选择
- `architecture.md` — 跨模块依赖、自定义注解、SSE 端点
- `frontend-component.md` — 前端组件复用陷阱（若有前端模块）
- `frontend-i18n.md` — 前端多语言同步、key 命名（若涉及多语言）
- `cross-stack.md` — **前后端契约对齐踩坑**（混合开发项目强烈建议）：
  - DTO/VO 字段命名漂移（后端改字段忘了通知前端）
  - Long ID 精度丢失（后端漏加 `@JsonFormat(shape = STRING)`）
  - 错误码新增未同步 i18n 文案
  - 权限码不一致（后端 `@SaCheckPermission` ↔ 前端 `v-permission`）
  - CORS / Token header / Cookie 跨端配置
  - 后端响应包装结构变更未通知前端 Axios 拦截器

按项目实际遇到的痛点新建分类，**不必预先创建所有分类文件**。

每个分类文件 frontmatter 模板：

```yaml
---
category: <category-name>
display_name: <显示名>
triggers:
  keywords: [关键词1, 关键词2, ...]
  file_paths: ["**/<pattern>", ...]
  module_hints: [<module-name>, ...]   # 空数组表示不限模块
  task_types: [dev, bugfix, refactor]
  testing_context: false                # 测试/调试相关分类设为 true
---

# <显示名> 经验教训

[条目从这里开始]
```
