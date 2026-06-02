# 重构方案：客服端 Axios 请求层统一化

> **说明**：本文件是 `.spec/examples/` 下的格式示例，AI 生成 proposal.md 时必须参照此格式。
> 实际使用时删除本说明块。

---

## 一、重构目标

| 字段 | 值 |
|------|----|
| 为什么重构 | 当前 `utils/request.ts` 中错误处理逻辑与业务代码耦合（直接引用 userStore 和 appStore），且各 API 文件的错误提示方式不统一（部分用 `Swal.fire`，部分用 `console.error`，部分静默忽略） |
| 期望效果 | 请求层职责单一（只负责请求/响应拦截），错误提示统一收口，业务代码中的 try-catch 模式一致 |
| 验收标准 | 所有原有功能路径测试通过，且所有 API 调用的错误处理遵循统一模式 |

---

## 二、现状分析

### 2.1 现有问题清单

| 编号 | 文件 | 问题 | 影响 |
|------|------|------|------|
| P-1 | `utils/request.ts` | 响应拦截器中直接调用 `useUserStore().logout()` 和 `useAppStore().switchToLoginWindow()`，请求层与业务逻辑耦合 | 请求层无法独立测试；修改登出逻辑需同时改动请求层 |
| P-2 | `store/userStore.ts` | `getUserInfo` 中直接使用 `Swal.fire` 提示错误 | Store 层承担了 UI 提示职责，职责混乱 |
| P-3 | 各 API 调用处 | 错误处理不统一：有的 catch 后 Swal 提示，有的 console.error，有的不 catch | 用户体验不一致，部分错误静默丢失 |

### 2.2 技术债务评估

- **涉及模块**：`utils/request.ts`、`store/userStore.ts`、6 个 API 文件、约 15 处 API 调用点
- **对开发效率的影响**：新增 API 调用时需要自行决定错误处理方式，缺乏统一指导
- **对稳定性的影响**：静默忽略的错误可能导致用户操作失败但无提示

---

## 三、重构方案

### 3.1 重构范围

**将改动的文件**：
- `utils/request.ts` — 重构拦截器，移除业务逻辑耦合
- `store/userStore.ts` — 移除 Swal 提示，仅保留数据操作
- `views/` 和 `store/` 中约 15 处 API 调用点 — 统一 catch 模式

**明确不在本次范围内**：
- API 文件本身的函数签名和接口路径不变
- WebSocket 相关的错误处理（独立通道，不经过 Axios）

### 3.2 改动点

#### 改动 1：请求层拦截器解耦

**现状**：拦截器直接调用 `useUserStore().logout()` + `useAppStore().switchToLoginWindow()`

**目标**：拦截器通过事件总线发出 `auth:expired` 事件，由 `main.ts` 中的监听器统一处理登出和窗口切换

```
拦截器检测到 code === 4000
  → emit('auth:expired')      // 只发事件，不直接操作 Store
  → reject(error)             // 照常抛出错误

main.ts 中：
  on('auth:expired', async () => {
    await userStore.logout()
    await appStore.switchToLoginWindow()
  })
```

#### 改动 2：统一错误提示工具函数

新增 `utils/toast.ts`，封装 `Swal.fire` 的常用调用：

```typescript
export const toast = {
  error: (msg: string) => Swal.fire({ text: msg, icon: 'error', ... }),
  success: (msg: string) => Swal.fire({ text: msg, icon: 'success', ... }),
}
```

所有业务代码中的 `Swal.fire` 调用替换为 `toast.error()` / `toast.success()`。

#### 改动 3：统一 API 调用的 catch 模式

```typescript
// 统一模式
try {
  await xxxApi.doSomething(data)
  toast.success('操作成功')
} catch (e: any) {
  toast.error(e.message || '操作失败')
}
```

### 3.3 风险点

| 风险 | 说明 | 缓解措施 |
|------|------|---------|
| 事件监听器未初始化时收到 4000 | 若 `main.ts` 中监听器注册晚于首个请求 | 在 `createApp` 之前注册监听器 |
| 遗漏 catch 改造点 | 约 15 处调用点，可能有遗漏 | 全局搜索 `Swal.fire` 和裸 `await xxxApi` 确认覆盖 |
| toast 工具函数参数不兼容 | 个别调用点使用了 Swal 的特殊配置（如 timer、自定义按钮） | 逐一检查，保留必要的自定义配置 |

---

## 四、技术决策记录

| 决策 | 选择 | 理由 |
|------|------|------|
| 拦截器解耦方式 | 事件总线（mitt） | 项目已引入 mitt，无需新增依赖；事件模式天然解耦 |
| 错误提示封装 | 独立 toast 工具函数 | 收口所有提示调用，便于后续统一替换提示库或调整样式 |
| 是否引入全局错误处理 | 否 | 全局 catch 会导致业务代码中"成功后续操作"难以控制，保持显式 try-catch 更清晰 |
