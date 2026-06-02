# 修复任务清单：客服端切换会话后消息列表未清空

> **说明**：本文件是 `.spec/examples/` 下的格式示例，AI 生成修复 tasks.md 时必须参照此格式。
> 实际使用时删除本说明块。
>
> **标记说明**：
> - `[ ]` 未开始
> - `[x]` 已完成
> - `[⏸]` 暂停（含暂停原因）

---

## 关联文档

- Bug 编号：BUG-003
- 根因分析：`.spec/bugfix/session-message-race/analysis.md`

---

## 任务 1：为 loadMessages 增加请求版本号校验

**影响文件**：
- `views/Reception.vue`

**完成标准**：
- 切换会话时，前一个会话的消息请求响应被丢弃，不写入 messageList
- 快速连续切换 10 次以上，messageList 始终对应最后选中的会话
- 不影响 WebSocket 实时消息接收逻辑

- [ ] 在 Reception.vue 中声明 `requestVersion` 变量
- [ ] 在 `loadMessages` 函数内发起请求前递增版本号
- [ ] 响应返回后校验版本号，不一致则 return

---

## 任务 2：切换会话时立即清空消息列表

**影响文件**：
- `views/Reception.vue`

**完成标准**：
- 切换会话瞬间 messageList 被清空，消除残留消息的视觉闪烁
- 清空后显示 loading 状态，直到新会话消息加载完成

- [ ] 在会话切换处理函数中，赋值 `messageList.value = []` 置于异步请求之前
- [ ] 切换时设置 loading 状态，加载完成后关闭
