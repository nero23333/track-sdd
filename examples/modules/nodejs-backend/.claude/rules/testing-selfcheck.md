# 规则：测试与自检（testing-selfcheck）

> 加载时机：任务收尾自检、验收引导时。
> 本框架硬约束：**编码与运行时验证分离**。编码阶段只做静态自检，不编译、不跑测试、不发请求。

## 一、编码阶段：只做静态自检（不运行任何东西）

DevAgent 完成编码后，**不执行** `tsc` / `jest` / 启动服务，而是逐项静态核对：

| 自检项 | 怎么查（凭阅读，不运行） |
|--------|------------------------|
| 类型一致 | 函数返回类型与 `return` 实际值一致；DTO 字段类型与 ORM 模型一致 |
| 引用真实存在 | `import` 的类 / 方法 / 字段在目标文件里真实存在，无臆造 API |
| DTO ↔ 接口对齐 | Controller `@Body()` 的 DTO 字段，与接口契约 / technical.md 定义逐字段对齐 |
| 异常语义 | 失败路径抛内置 `HttpException`（404/409/400…），状态码符合 HTTP 语义 |
| 无 any / 无悬空 Promise | 全文无 `any` / `as any`；每个 async 调用都被 `await` 或显式 `.catch` |
| 迁移完整 | 改了 ORM schema 则必有对应 migration 文件，无手改库 |

```typescript
// ✅ 静态自检命中：返回类型与实现一致、字段都存在
async findById(id: string): Promise<UserResponseDto> {
  const user = await this.prisma.user.findUniqueOrThrow({ where: { id } });
  return { id: user.id, email: user.email, username: user.username }; // 字段均在 User 模型中
}
```

```typescript
// ❌ 静态自检应抓出：引用了模型不存在的 nickName 字段
return { id: user.id, nickName: user.nickName }; // User 模型里只有 username，运行期才炸
```

**为什么**：编码阶段跑测试 / 发请求依赖真实环境（DB、端口、数据），与「编码 / 运行时验证分离」冲突；静态自检能在不依赖环境的前提下挡掉大部分低级错误。

## 二、不在编码阶段做的事

**Don't（编码阶段一律不做）**：

- 不运行 `tsc --noEmit` / `nest build`（编译验证留到验收）
- 不运行 `jest` / `npm test`（测试留到验收）
- 不 `nest start` 起服务、不发任何 HTTP 请求
- 不连真实数据库执行 `prisma migrate` / 查询（命令只产出文件，由用户执行）

## 三、验收阶段：HTTP 测试由用户手动 / 走 api-test Skill

接口验证发生在**验收阶段**，由 TestAgent 引导、用户手动执行，或经根框架的 `api-test` Skill 执行（已封装请求侧字节流 + 响应侧 UTF-8 解码 + token 处理）。本模块不在编码阶段直接发请求。

```
验收流程（示意，由 TestAgent 编排）：
1. 用户在本地执行 migration / seed，起服务
2. TestAgent 调 api-test Skill：登录取 token → POST /users → 按 HTTP 状态码与响应体断言
3. 中文字段断言走 UTF-8 字节流（见根 .claude 安全红线 10.4）
4. 结果写测试报告文件，返回一行摘要 + 路径
```

**Do**：编码阶段把「可被静态核对的正确性」做扎实；把「需要真实环境的验证」明确移交验收阶段。
**Don't**：为了「确认能跑」而在编码阶段擅自启动服务 / 发请求 / 连库——这违反框架硬约束。

## 四、单元测试代码可以写，但不在编码阶段运行

DevAgent 可以**编写** `*.spec.ts` 单测代码（作为交付的一部分），但**不在编码阶段运行**它们；运行同样延后到验收阶段由用户执行。编写时，借助构造注入用 `Test.createTestingModule` 覆盖 provider 隔离依赖，并保证测试引用的 Service 方法、DTO 字段真实存在（同第一节静态自检）。
