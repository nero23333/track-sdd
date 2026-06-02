# 重构任务清单：客服端 Axios 请求层统一化

> **说明**：本文件是 `.spec/examples/` 下的格式示例，AI 生成重构 tasks.md 时必须参照此格式。
> 实际使用时删除本说明块。
>
> **标记说明**：
> - `[ ]` 未开始
> - `[x]` 已完成
> - `[⏸]` 暂停（含暂停原因）
>
> 重构任务按批次组织，每批可独立验证后再进行下一批。

---

## 关联文档

- 重构方案：`.spec/refactor/axios-unify/proposal.md`
- 备份 tag：`refactor/axios-unify-before`

---

## 批次 1：基础设施（不改变现有行为）

### 任务 1.1：新增 toast 工具函数

**影响文件**：
- `utils/toast.ts`（新增）

**完成标准**：
- 提供 `toast.error(msg)` 和 `toast.success(msg)` 两个方法
- 内部调用 `Swal.fire`，统一配置 `heightAuto: false`、`showConfirmButton: false`、`timer: 2000`
- 此任务不修改任何现有代码，仅新增文件

- [ ] 创建 `utils/toast.ts`，实现 error / success 方法

### 任务 1.2：新增 auth 事件定义

**影响文件**：
- `utils/authEvent.ts`（新增）

**完成标准**：
- 基于项目已有的 mitt 实例，导出 `emitAuthExpired()` 和 `onAuthExpired(callback)` 函数
- 此任务不修改任何现有代码

- [ ] 创建 `utils/authEvent.ts`，封装 auth:expired 事件

**批次 1 验证**：新增的两个文件可被正常 import，不影响现有功能。

---

## 批次 2：请求层拦截器解耦

### 任务 2.1：重构响应拦截器

**影响文件**：
- `utils/request.ts`

**完成标准**：
- 移除拦截器中对 `useUserStore` 和 `useAppStore` 的直接调用
- code === 4000 时改为调用 `emitAuthExpired()`
- 其他非 200 错误继续抛出 Error（行为不变）

- [ ] 替换拦截器中的 Store 调用为 `emitAuthExpired()`
- [ ] 移除 `request.ts` 中 `useUserStore` 和 `useAppStore` 的 import

### 任务 2.2：在 main.ts 中注册 auth 事件监听

**影响文件**：
- `main.ts`

**完成标准**：
- 在 `createApp` 之前注册 `onAuthExpired` 监听器
- 监听器中执行 `userStore.logout()` + `appStore.switchToLoginWindow()`
- Token 失效时的登出和窗口切换行为与重构前完全一致

- [ ] 在 main.ts 中注册 auth:expired 监听器

**批次 2 验证**：手动使过期 Token 触发 4000 响应，确认自动登出和窗口切换行为正常。

---

## 批次 3：统一业务层错误处理

### 任务 3.1：替换 Store 中的 Swal 调用

**影响文件**：
- `store/userStore.ts`

**完成标准**：
- `getUserInfo` 中的 `Swal.fire` 替换为 `toast.error()`
- Store 层不再直接依赖 Swal

- [ ] 替换 `userStore.ts` 中的 Swal.fire 为 toast.error

### 任务 3.2：统一 views 中的 API 错误处理

**影响文件**：
- `views/` 下涉及 API 调用的组件（需全局搜索确认清单）

**完成标准**：
- 所有 API 调用点统一使用 `try-catch` + `toast.error(e.message || '操作失败')` 模式
- 消除裸 `await`（无 catch）和 `console.error` 静默处理
- 行为等价：原来有提示的仍有提示，原来无提示的补上提示

- [ ] 全局搜索 `Swal.fire`，替换为 toast 调用
- [ ] 全局搜索裸 `await xxxApi`，补充 try-catch
- [ ] 全局搜索 `console.error` 后未提示用户的调用点，补充 toast

**批次 3 验证**：逐一触发各 API 调用的正常路径和错误路径，确认提示行为一致。

---

## 待办

> 重构过程中发现但不属于本次范围的问题，记录在此，流程结束后单独处理。

（暂无）
