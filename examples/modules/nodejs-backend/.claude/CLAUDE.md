> 本文件在 AI 访问本模块目录（`nodejs-backend/`）下任意文件时自动加载；全局 SDD 协议 / 提交规范 / 安全红线见根目录 [`.claude/CLAUDE.md`](../../../../.claude/CLAUDE.md)；详细规范按需从 [`rules/`](./rules/) 加载。

# nodejs-backend 模块编码规范（CLAUDE.md）

> 本文件是「示例子模块」：演示一个 NestJS + TypeScript 后端接入本 SDD 框架时，自己的 `.claude/CLAUDE.md` + `rules/*.md` 该怎么写，供 DevAgent / ReviewAgent 按需加载。
> 规则取自 **NestJS 官方文档 + TypeScript 社区约定俗成**，写成推荐语气；领域对象统一用中性的 `User` / `Article` / `Account`，不绑定任何具体业务。

---

## 一、技术栈

| 类别 | 选型 | 版本 | 说明 |
|------|------|------|------|
| 运行时 | Node.js | 20 LTS | 推荐使用 Active/Maintenance LTS，避免依赖未进 LTS 的实验特性 |
| 语言 | TypeScript | 5.x | 推荐开启 `strict: true`，避免隐式 `any` |
| 框架 | NestJS | 10.x | Module / Controller / Provider 分层 + 依赖注入 |
| ORM | Prisma | 5.x | schema 为单一真源，迁移走 `prisma migrate`（也可换 TypeORM，二选一保持一致） |
| 数据库 | PostgreSQL | 16 | schema 变更通过 ORM migration 管理 |
| 校验 | class-validator / class-transformer | 0.14 / 0.5 | 配合全局 `ValidationPipe` |
| 包管理 | pnpm | 9.x | lockfile 随仓库提交 |
| 测试 | Jest + supertest | 29 / 6 | 验收阶段执行（本框架约定） |

> 本框架硬约束：**编码与运行时验证分离**。编码阶段不执行 `tsc` 编译、不跑 `jest`、不发 HTTP 请求、不连真实数据库；运行时验证（编译 / 测试 / 接口）延后到验收阶段，由用户手动执行或经 `api-test` Skill 执行。

---

## 二、项目结构

```
nodejs-backend/
├─ prisma/
│  ├─ schema.prisma              # 数据模型单一真源（schema-first）
│  ├─ migrations/                # ORM 生成的 migration 文件，schema 变更的版本历史
│  └─ seed.ts                    # 可重复执行的种子脚本
├─ src/
│  ├─ main.ts                    # 启动入口：注册全局 Pipe / Filter / Interceptor
│  ├─ app.module.ts              # 根模块
│  ├─ common/                    # 跨模块共享（不含业务）
│  │  ├─ filters/                # 全局 Exception Filter
│  │  ├─ interceptors/           # 通用拦截器（日志 / 序列化等）
│  │  ├─ pipes/                  # 自定义管道
│  │  ├─ guards/                 # 鉴权 / 权限守卫
│  │  └─ prisma/                 # PrismaService（封装 PrismaClient）
│  └─ modules/
│     ├─ user/
│     │  ├─ user.module.ts       # 装配：声明 providers / controllers / exports
│     │  ├─ user.controller.ts   # 编排：解析入参 → 调 service → 返回
│     │  ├─ user.service.ts      # 业务逻辑归属层
│     │  ├─ user.repository.ts   # 数据访问（封装 Prisma 调用，可选）
│     │  └─ dto/
│     │     ├─ create-user.dto.ts   # 请求 DTO（带 class-validator 装饰器）
│     │     └─ user-response.dto.ts # 响应 DTO（请求/响应类型分离）
│     └─ article/                # 同结构
└─ test/                         # e2e 测试（验收阶段执行）
```

每个业务实体一个 `modules/<entity>/` 目录；Controller 保持轻薄、Service 承载业务，跨模块通过对方 `Module` 导出的 `provider` 协作。

---

## 三、铁律

| # | 铁律 | 详见 |
|---|------|------|
| 1 | 按 Module 组织，Controller / Service / Provider 分层；依赖通过构造函数注入（DI），不在方法体里 `new` 依赖 | [structure-layering](./rules/structure-layering.md) |
| 2 | 所有外部输入（body / query / param）经 DTO + class-validator 校验，并开启全局 `ValidationPipe`；请求与响应类型分离 | [dto-validation](./rules/dto-validation.md) |
| 3 | 异常用 NestJS 内置 `HttpException` 体系 + Exception Filter，遵循标准 HTTP 语义与状态码 | [structure-layering](./rules/structure-layering.md) |
| 4 | 开启 TypeScript `strict` 模式，避免 `any` / `as any`，优先类型推导与泛型 | [dto-validation](./rules/dto-validation.md) |
| 5 | 正确处理异步：统一 async/await，不漏 `await`，不留未处理的 Promise rejection（floating promise） | [db-data](./rules/db-data.md) |
| 6 | 配置走 `@nestjs/config` / 环境变量（12-factor），不硬编码连接串 / 密钥；`.env` 不提交 | [db-data](./rules/db-data.md) |
| 7 | 数据库 schema 通过 ORM migration 管理，不手改库；多写操作放进事务 | [db-data](./rules/db-data.md) |
| 8 | 单一职责：一个 Service 只承担一类业务，可独立测试；依赖通过构造注入以便替换 / mock | [structure-layering](./rules/structure-layering.md) |

> 编码自检（类型一致、引用真实存在、DTO 与接口对齐）属编码阶段静态检查；动态运行验证见 [testing-selfcheck](./rules/testing-selfcheck.md)。

---

## 四、规则文件索引

| 规则文件 | 何时加载 | 覆盖内容 |
|---------|---------|---------|
| [`rules/structure-layering.md`](./rules/structure-layering.md) | 新建 / 调整 module、controller、service、provider 时 | 分层职责、依赖注入、单一职责、跨模块协作、异常体系 |
| [`rules/dto-validation.md`](./rules/dto-validation.md) | 新增 / 修改接口入参出参时 | DTO + class-validator/class-transformer、ValidationPipe、请求/响应分离、避免 any |
| [`rules/db-data.md`](./rules/db-data.md) | 涉及数据库读写、表结构、迁移、事务、测试数据时 | ORM 用法、migration 流程、事务、N+1 规避、异步处理、配置外置、测试数据脚本 |
| [`rules/testing-selfcheck.md`](./rules/testing-selfcheck.md) | 任务收尾自检、验收引导时 | 编码阶段静态自检、验收阶段 HTTP 测试（用户手动 / api-test Skill） |
