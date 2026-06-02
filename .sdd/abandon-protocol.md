# 放弃流程协议（abandon-protocol.md）

> 适用场景：用户在 dev / bugfix / refactor / epic / analysis 流程**中途主动放弃**当前任务。
> 与"中断"的区别：中断是**暂停后恢复**；放弃是**永久终止，不再恢复**。

---

## 一、何时触发

| 触发场景 | 示例 |
|---------|------|
| 用户决定不做这个 feature 了 | "F7 这个功能 PM 改主意了，不做了" |
| Bug 复现失败 / 实际是误报 | "这个 Bug 我重新测了下，原来是数据问题不是代码 Bug" |
| 重构方案被否决 | "看了你的 proposal 我觉得收益不够，放弃这次重构" |
| Epic 整体取消 | "这个 epic 优先级降了，先停掉" |
| 分析报告显示不值得做 | "analysis 报告说改造成本太高，那就不做了" |

**不属于放弃的场景**：
- 暂时切换去做更紧急的事 → 走 **中断协议**（[`interrupt.md`](interrupt.md)）
- 规格需要调整但任务继续 → 走 **规格变更协议**（[`spec-change.md`](spec-change.md)）
- 当前子任务失败 → 走对应 workflow 的回退逻辑

---

## 二、放弃流程步骤

### 步骤 1：用户明确表达放弃意图 👤

Coordinator 必须**明确确认**用户的放弃意图：

> "你是要**永久放弃** [任务名]，还是只是**暂停**？
> - 放弃 → 走放弃协议，任务终止不再恢复
> - 暂停 → 走中断协议，可恢复"

用户回复"放弃"或同义表述后才进入步骤 2。

### 步骤 2：采集放弃原因 👤

Coordinator 询问：

> "请简述放弃原因（用于历史记录与 lessons 沉淀）：
> - 需求变更 / 优先级降低
> - 技术方案不可行
> - 成本收益不匹配
> - 已有替代方案
> - 其他（请说明）"

记录到 `abandoned_reason` 字段。

### 步骤 3：处理 WIP 代码

视编码进度处理：

| 情况 | 处理 |
|------|------|
| 还没开始编码（步骤 ≤ 4） | 无 WIP，跳过此步 |
| 编码中（步骤 5-7） | `git stash push -m "abandoned: <task-name>"` 后 `git stash drop` 最近一条；或 `git restore .` 丢弃改动 |
| 已提交但未合入 dev | `git reset --soft HEAD~N` 退到提交前，`git restore --staged .` + `git restore .` 丢弃 |
| 已合入 dev 分支 | **不擅自 revert**，提示用户决定保留 / 手动 revert |

**Coordinator 自己执行 git stash / restore 是安全的**（本地可恢复）；但 `git reset` / `git revert` 涉及历史，**必须 👤 用户确认每一条命令**。

### 步骤 4：更新规格文档状态

在对应 spec 文档顶部追加 frontmatter（或更新已有 frontmatter）：

```yaml
---
status: abandoned
abandoned_at: YYYY-MM-DD
abandoned_reason: <原因>
abandoned_step: <放弃时所处步骤>
---
```

不删除规格文档（留作历史参考）。

### 步骤 5：更新 tasks.md（如已生成）

在 `.spec/<flow>/<name>/tasks.md` 末尾追加：

```markdown
## 放弃记录

- **放弃日期**：YYYY-MM-DD
- **放弃时进度**：步骤 N / 子任务 X/Y 完成
- **原因**：<原因>
- **已完成的子任务标记**：保留 `[x]`，不回退；未完成保持 `[ ]`
```

### 步骤 6：更新 dashboard / Epic status

#### 6.1 若属于 Epic：

在 `.spec/epics/<epic>/status.md`：

1. 当前活跃任务区清空所有字段
2. 历史记录追加一行：
   ```
   | YYYY-MM-DD | <flow> | <task-name> | ❌ 已放弃 | <abandoned_reason 简述> |
   ```
3. 不增加 Feature 进度计数（放弃 ≠ 完成）

#### 6.2 若不属于 Epic：

在 `.sdd/dashboard.md`：

1. 当前活跃任务区清空所有字段（若需要历史区，加到 dashboard 自维护的历史段落）

### 步骤 7：处理关联 Bug（仅 bugfix 流程）

若放弃的是 bugfix 流程：

- 在 `.sdd/bugs.md` 索引该 Bug 行：状态改为 ❌ 已放弃
- 详情区追加段落"## 放弃记录"，写原因和放弃时的状态
- **不删除 Bug 条目**（历史防回归仍需）

若放弃的是 dev / refactor 流程且产生过 Bug：
- 这些 Bug 已经登记到 bugs.md，**保留不动**
- 在 epic status「关联 Bug」区清空临时编号映射（Bug 继续单独存在）

### 步骤 8：中断栈处理

若被放弃的任务在中断栈中（即栈顶 / 栈内任务）：

- 栈顶 → 直接弹栈
- 栈中（非顶）→ 从栈中移除该层，上层保持原位置
- 弹栈后若栈空 → 检查 dashboard 当前活跃任务区是否需要恢复

### 步骤 9：经验教训沉淀（按需）🤖→👤

Coordinator 主动询问：

> "本次放弃是否有值得沉淀的教训？例如：
> - 规格阶段未识别清楚的风险点
> - 技术方案中应该提前评估的不可行性
> - 类似任务下次是否有更轻的处理方式
>
> 建议记录到 `.sdd/lessons/<category>.md`，是否记录？"

用户选择记录的，写入对应分类文件（参考 lessons 记录格式）。

**放弃流程的教训特别有价值**——它揭示"什么任务不该做"，是反向经验。

### 步骤 10：提交收尾

```bash
git add <更新的 spec / tasks / dashboard / bugs / lessons 文件>
git commit -m "chore(<scope>): 放弃 <task-name>（<原因简述>）"
```

提交后流程结束。

---

## 三、不可放弃的场景

以下场景**不允许走放弃协议**：

| 场景 | 原因 |
|------|------|
| 代码已合入 dev 分支并部署到生产 | 已交付，应走"下线 feature"流程而非放弃 |
| Bug 已修复且通过验收 | 已完成，谈不上放弃；如需回滚走 revert 提交 |
| Epic 已部分交付且其他 feature 依赖 | 应走"epic 范围缩减 + roadmap 修订"，由 Coordinator 自行修订 |

遇到这些情况，Coordinator 提示用户走其他路径。

---

## 四、放弃流程与中断协议的区别

| 维度 | 放弃 | 中断 |
|------|------|------|
| 是否可恢复 | ❌ 不可恢复 | ✅ 可恢复 |
| 中断栈 | 移除该任务 | 压入栈顶 |
| WIP 代码 | 丢弃或 revert | git stash 保留 |
| 状态 | ❌ 已放弃 | ⏸ 暂停 |
| 文档 | frontmatter 加 abandoned | tasks.md 加 `[⏸]` 标记 |

---

## 五、关联文件

| 文件 | 说明 |
|------|------|
| `.sdd/interrupt.md` | 中断协议（暂停而非放弃） |
| `.sdd/spec-change.md` | 规格变更协议（任务继续但规格调整） |
| `.sdd/dashboard.md` | 历史记录追加 ❌ 已放弃 |
| `.spec/epics/<name>/status.md` | Epic 内任务放弃记录 |
| `.sdd/bugs.md` | Bug 放弃记录（仅 bugfix 流程） |
| `.sdd/lessons/*.md` | 放弃教训沉淀 |
