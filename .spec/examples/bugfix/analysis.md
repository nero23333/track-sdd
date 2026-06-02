# 根因分析 + 修复方案：客服端切换会话后消息列表未清空

> **说明**：本文件是 `.spec/examples/` 下的格式示例，AI 生成 analysis.md 时必须参照此格式。
> 实际使用时删除本说明块。

---

## 一、Bug 信息

| 字段 | 值 |
|------|----|
| Bug 编号 | BUG-003 |
| 来源 | 用户验收（步骤 5） |
| 优先级 | P1 |

---

## 二、现象描述

客服在接待页面从客户 A 的会话切换到客户 B 的会话时，聊天区域短暂显示客户 A 的消息记录，约 500ms 后才刷新为客户 B 的消息。如果快速连续切换多个会话，偶尔出现消息列表最终停留在错误的客户会话中。

**复现路径**：

1. 客服登录客服端，进入接待页面
2. 同时接待客户 A 和客户 B
3. 点击客户 A 的会话，等待消息加载完成
4. 立即点击客户 B 的会话
5. 观察聊天区域：短暂显示客户 A 的消息，随后刷新为客户 B

**出现频率**：切换时必现短暂残留；快速连续切换时约 3/10 次出现消息错乱

**环境信息**：客服端 v0.1.0，Windows 11

---

## 三、复现路径确认（代码层面）

切换会话时的调用链：

```
Reception.vue: 点击会话列表项
  → 更新 currentSessionUserId（同步）
  → 调用 loadMessages(userId)（异步）
    → messageApi.getHistory(userId)
    → 响应返回后赋值 messageList.value = res.data
```

关键问题发生在 `loadMessages` 是异步操作：
- 点击客户 B 时，客户 A 的请求可能尚未返回
- 客户 A 的响应晚于客户 B 的响应到达时，会覆盖 `messageList`

---

## 四、根因分析

**根本原因**：会话切换时未取消前一个会话的消息加载请求，存在竞态条件。

具体问题点：

1. **`Reception.vue` 约第 87 行**：`loadMessages` 函数没有取消机制。切换会话时直接发起新请求，旧请求的回调仍会执行并覆盖 `messageList`
2. **`messageList` 未与 `currentSessionUserId` 绑定校验**：响应返回时没有校验"此响应是否仍属于当前选中的会话"

---

## 五、影响范围

| 影响项 | 说明 |
|--------|------|
| 消息显示 | 快速切换时消息可能属于错误的客户 |
| 数据安全 | 客服可能看到非当前客户的消息（虽然都是该客服有权限的会话，但体验上属于信息错位） |
| 其他功能 | 消息发送不受影响（发送时使用的是 `currentSessionUserId`，不依赖 `messageList`） |

---

## 六、修复方案

### 方案描述

在 `loadMessages` 中引入请求版本号机制，确保只有最新一次请求的响应会被应用。

### 修改点

| 文件 | 修改内容 |
|------|---------|
| `views/Reception.vue` | `loadMessages` 函数增加版本号校验 |

### 修复逻辑

```
维护一个递增的 requestVersion 变量

loadMessages(userId):
  version = ++requestVersion        // 发起请求前记录当前版本
  response = await messageApi.getHistory(userId)
  if version !== requestVersion:    // 响应返回时校验版本
    return                          // 版本不一致说明已切换，丢弃本次响应
  messageList.value = response.data // 版本一致，正常赋值
```

### 风险评估

| 风险 | 评估 |
|------|------|
| 是否引入新问题 | 低风险。仅增加版本号判断，不改变现有数据流 |
| 是否影响其他路径 | 不影响。消息发送、WebSocket 接收等路径不经过 `loadMessages` |
| 边界情况 | 快速切换后回到原会话：版本号机制确保最终显示正确会话的消息，无副作用 |
