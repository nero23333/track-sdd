# 任务状态机（state-machine.md）

> 本文件以图 + 表的形式完整描述 SDD 流程任务的状态枚举与转换条件，作为各 workflow / interrupt / spec-change / abandon 协议的统一参考。
> 当某次状态转换条件不明确时，**以本文件为权威**；workflow / 协议文件应与本图保持一致。

---

## 一、状态枚举（全局统一）

| 状态 | 含义 | 可恢复 |
|------|------|--------|
| 🔄 进行中 | 正在执行流程步骤 | — |
| ⏸ 暂停 | 已触发中断协议，任务进栈待恢复 | ✅ |
| ⏳ 待验收 | 代码已 commit，等待用户手动测试 | ✅（稳定态）|
| ↩ 返工中 | 规格变更导致已完成或在做的子任务需要重做 | ✅ |
| ✅ 完成 | 验收通过，流程正常结束（终态）| — |
| ❌ 已放弃 | 用户主动放弃（终态）| — |

**Bug 专属状态**（仅用于 `.sdd/bugs.md` 索引中的 Bug 行，**不进入本状态机**）：

| 状态 | 含义 |
|------|------|
| 🔁 复发中 | 历史 Bug 复发，bugfix 流程内复用原编号 + 进行复发分析 |

---

## 二、状态机图

```mermaid
stateDiagram-v2
    [*] --> Idle: 空闲态（dashboard 活跃任务全为 —）

    Idle --> InProgress: 启动 dev/bugfix/refactor/epic/analysis

    InProgress --> Paused: 触发中断（interrupt.md）
    Paused --> InProgress: 子流程完成 + 弹中断栈

    InProgress --> PendingAccept: 步骤 9/N git commit
    PendingAccept --> InProgress: 验收发现非阻塞 Bug + 继续修
    PendingAccept --> Done: 用户验收通过

    InProgress --> Reworking: spec-change 触发（编码中）
    PendingAccept --> Reworking: spec-change 触发（验收中）
    Reworking --> InProgress: 受影响 [~]/[↩] 子任务全部重新完成

    InProgress --> Abandoned: abandon-protocol
    Paused --> Abandoned: abandon-protocol
    PendingAccept --> Abandoned: abandon-protocol
    Reworking --> Abandoned: abandon-protocol

    Done --> Idle: 归档收尾
    Abandoned --> Idle: 归档收尾

    Done --> [*]
    Abandoned --> [*]
```

---

## 三、状态转换条件表

每个状态转换的：触发动作 / 权威协议 / 必更新字段。

| # | 起态 | 终态 | 触发动作 | 权威协议 | 必更新字段 |
|---|------|------|---------|---------|-----------|
| 1 | Idle | InProgress | 用户启动一种主流程 | `workflows/{dev,bugfix,refactor,epic,analysis}.md` 步骤 0 | dashboard 活跃任务全字段；Epic status「当前活跃任务」（若属于 epic）；进入 epic 时 Epic 状态=🔄 |
| 2 | InProgress | Paused | P0 Bug 中断 / 用户主动暂停 / 跨任务切换 | `interrupt.md` 暂停协议 | `tasks.md` 当前子任务标 `[⏸]`；`git stash push -m "WIP:..."`；Epic status 状态=⏸ + Stash 标记 + 压入中断栈 |
| 3 | Paused | InProgress | 子流程完成验收 + 恢复上层 | `interrupt.md` 恢复协议 | `git stash pop`（核对 message）；Epic status 状态=🔄 + 从中断栈弹出 |
| 4 | InProgress | PendingAccept | bugfix 步骤 9 / dev 步骤 9 / refactor 步骤 9 git commit | `workflows/{dev,bugfix,refactor}.md` 步骤 9 | Epic status 状态=⏳；commit 按 8.1 节提交格式；dashboard 同步 |
| 5 | PendingAccept | InProgress | 验收中开出非阻塞 Bug 当场修 | `workflows/dev.md` 步骤 10「测试中遇到 Bug」分支 | Epic status「关联 Bug」区追加临时编号；不切回 🔄 状态，**保持 ⏳ 标注"修复中"**（实际状态机上视为 PendingAccept 内子循环，不算真正回到 InProgress） |
| 6 | PendingAccept | Done | 用户验收全部通过；**且（仅属 epic 的 feature）`impl_align` 无 `待处置` 漂移**（对齐硬阻断，见 `alignment-protocol.md` §6.4） | `workflows/{dev,bugfix,refactor}.md` 步骤 10 + `alignment-protocol.md` | Epic status 状态=✅ + 历史记录追加；dashboard Epic 进度同步 + 待处置漂移数；关联 Bug 全部登记到 `bugs.md`；`regression.md` 沉淀；`tasks.md` 末尾追加「基础设施变更最终状态」 |
| 7 | InProgress | Reworking | 编码中规格变更 | `spec-change.md` | 受影响子任务标 `[~]` 待修订 / `[↩]` 需返工；Epic status 状态=↩；**不入中断栈**、**不 git stash** |
| 8 | PendingAccept | Reworking | 验收中触发规格变更（用户改 spec）| `spec-change.md` | 同 #7 |
| 9 | Reworking | InProgress | 所有 `[~]/[↩]` 子任务重新完成 | `spec-change.md` | tasks.md 标记复位为 `[x]`；Epic status 状态=🔄 |
| 10 | ANY（InProgress / Paused / PendingAccept / Reworking）| Abandoned | abandon-protocol 触发 | `abandon-protocol.md` | spec 文档 frontmatter 加 `abandoned`；Epic status 状态=❌ + 历史记录追加 + 注明原因；中断栈处理（栈顶弹 / 栈中移除）；bugfix 流程额外更新 bugs.md |
| 11 | Done / Abandoned | Idle | 归档收尾完成 | `workflows/dev.md` 步骤 10 收尾 / `abandon-protocol.md` 步骤 10 | Epic status「当前活跃任务」全字段重置为 —；dashboard「当前活跃任务（快照）」全字段重置；检查中断栈：非空 → 执行恢复协议（回到 #3）；空 → 真正 Idle |

---

## 四、关键边缘情况

### 4.1 `⏳ 待验收` 是稳定的可中断状态

- 新会话读到此状态：告知用户"代码已提交，等待您执行验收测试"，**不擅自改 ✅**，也不在未收到新指令时继续推进流程
- 用户离开数日后回来仍可从此状态继续验收
- 验收中发现非阻塞 Bug → 不改状态，在「关联 Bug」区登记继续修（转换 #5）；阻塞 Bug → 立即开 bugfix（转换 #2 嵌套中断）

### 4.2 `↩ 返工中` vs `⏸ 暂停`

| 维度 | 返工中 | 暂停 |
|------|--------|------|
| 触发 | 规格变更（同一任务内）| 任务切换（跨任务）|
| 中断栈 | 不入栈 | 入栈 |
| git stash | 不需 | 必需 |
| 受影响子任务 | `[~]`/`[↩]` | `[⏸]` |
| 协议 | spec-change.md | interrupt.md |

### 4.3 多层嵌套中断

`Paused` 可重复嵌套（中断栈深度无限）。恢复时**从栈顶逐层向下，不得跳层**：

```
栈：[F1-dev, BUG-001-bugfix, BUG-002-bugfix]（顶 → 底）
    ↓ BUG-002 完成
栈：[F1-dev, BUG-001-bugfix]
    ↓ BUG-001 完成
栈：[F1-dev]
    ↓ F1 完成 → Done → Idle
```

### 4.4 PendingAccept 内的"子循环"（转换 #5）

转换 #5 标记的"PendingAccept → InProgress"在状态机图中实际是**子循环**：状态字段保持 `⏳ 待验收`，只在「关联 Bug」区登记新发现的 Bug。该子循环不算"真正的"状态回退（避免状态频繁抖动）。

判定标准：
- 当前提交的代码逻辑**没有变化** → 仍是 PendingAccept
- 修 Bug **改了代码** → 进入嵌套 bugfix（转换 #2）→ 当前任务进入 Paused

### 4.5 终态不可逆

`Done` 与 `Abandoned` 都是终态。需要重新做该任务 → 新启动一次流程（生成新的 spec 文档目录 + 新编号），不能"恢复"。

例外：复发 Bug 复用原编号但走**新一轮** bugfix 流程，原 Bug 在 bugs.md 标 🔁 复发中，本质上是新启动而非状态回退。

---

## 五、与其他协议的关系

| 协议 | 管辖的转换 |
|------|-----------|
| `workflows/dev.md` | #1 (启 dev), #4 (commit), #5 (验收子循环), #6 (验收通过)|
| `alignment-protocol.md` | #6 附加前置（仅属 epic 的 feature：`impl_align` 待处置漂移=0 才能进 Done）|
| `workflows/bugfix.md` | #1 (启 bugfix), #4, #6 |
| `workflows/refactor.md` | #1 (启 refactor), #4, #6 |
| `workflows/epic.md` | #1 (启 epic), Epic 状态独立维护 |
| `workflows/analysis.md` | #1 (启 analysis), #6 |
| `interrupt.md` | #2, #3, #11 中的栈恢复判断 |
| `spec-change.md` | #7, #8, #9 |
| `abandon-protocol.md` | #10, #11 中 Abandoned 的归档 |

---

## 六、何时更新本文件

| 触发 | 同步动作 |
|------|---------|
| 新增主流程 workflow | 转换表追加新流程的"启动"行（#1 变体）|
| 新增状态枚举 | 状态枚举表 + 状态机图 + 转换表全面更新 |
| 协议变更影响转换条件 | 对应转换行的"触发动作 / 权威协议 / 必更新字段"列同步更新 |

按 `.sdd/sync-protocol.md` 强约束执行。
