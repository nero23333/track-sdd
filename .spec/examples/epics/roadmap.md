# Epic：api-foundation — Feature 推进路线图

> **说明**：本文件是 `.spec/examples/epics/` 下的格式示例，AI 即兴生成 Epic roadmap.md 时必须参照此格式。
> 实际使用时删除本说明块。

> epic: api-foundation
> 创建日期：2026-05-12

---

## Feature 推进序列

> 总览表。状态枚举：⏸ 待启动 / 🔄 进行中 / ⏳ 待验收 / ✅ 完成 / ❌ 已放弃

| # | Feature | 状态 | 一句话目标 | 关键产出 | 依赖 | 优先级 |
|---|---------|------|-----------|---------|------|--------|
| 1 | core-common | ⏸ 待启动 | 建立跨模块共享的异常体系、统一响应、通用工具与自定义注解 | AppException / InnerException / ExceptionEnum / GlobalExceptionHandler / R / 自定义注解 | — | P0 |
| 2 | data-layer | ⏸ 待启动 | 打通数据库与缓存连接，建立 ORM 基础设施 | MyBatis Flex 配置 / 雪花 ID / 通用字段填充 / 乐观锁 / Redis 配置 | 1 | P0 |
| 3 | auth-skeleton | ⏸ 待启动 | 搭建认证与权限校验骨架，实现最小登录链路 | Sa-Token 集成 / 认证拦截器 / 登录登出接口 / Sa-Token→Redis | 1, 2 | P0 |
| 4 | crud-framework | ⏸ 待启动 | 构建 B 端通用 CRUD 基类与自动权限校验机制 | BaseController / IService / @PermissionPrefix 自动权限 / DataMaskAspect / LogAspect | 1, 2, 3 | P0 |

---

## 各 Feature 详细说明

> 每个 Feature 一节。说明目标、代码落点、关键产出。不写技术实现细节（那是 technical.md 的职责）。

### Feature 1：core-common — 核心通用基础设施

**目标**：建立所有模块共享的底层能力。此阶段产出的代码为纯 Java，不依赖数据库，不依赖 Spring 容器启动。

**代码落点**：`<common-module>`

**关键产出：**

| 类别 | 产出物 | 说明 |
|------|--------|------|
| 异常体系 | AppException | C 端业务异常，携带错误码（ExceptionEnum） |
| | InnerException | B 端/内部异常，直接携带中文消息 |
| | ExceptionEnum | 错误码枚举，按模块分段（系统 1000~ / 参数 2000~ / 用户 3000~ / 认证 4000~ / 数据 5000~） |
| | GlobalExceptionHandler | @RestControllerAdvice，统一捕获并转为 R 响应 |
| 统一响应 | R | `{ code, msg, data }` 标准响应封装 |
| | PageResult | `{ total, list }` 分页结构 |
| 自定义注解 | @PermissionPrefix | 类级别，声明 Controller 的权限前缀 |
| | @ColumnMask | 字段级别，标记需要脱敏的 Entity 字段 |
| | @IgnoreDataMask | 方法级别，标注后跳过脱敏 |
| | @Log | 方法级别，标记需要记录操作日志的接口 |
| 通用工具 | BeanFieldsUtils | 通用字段填充（create_by / create_time / modify_by / modify_time） |

---

### Feature 2：data-layer — 数据层基础设施

**目标**：让项目能连接 PostgreSQL 和 Redis，MyBatis Flex ORM 可用，雪花 ID / 通用字段 / 乐观锁三大机制就绪。

**代码落点**：`<common-module>`（配置类、ID 生成器）+ `<admin-module>`（application.yml）+ `sql/`（DDL）

**关键产出：**

| 类别 | 产出物 | 说明 |
|------|--------|------|
| ORM 配置 | MyBatisFlexConfig | Mapper 扫描路径、APT 处理器配置、分页插件注册 |
| 主键策略 | KeyGenerators | 雪花 ID 生成器，全局统一 |
| 乐观锁 | MyBatis Flex 内置 | `@Column(version = true)` 配置 |
| 数据库 | application.yml | PostgreSQL 17 + HikariCP 连接池配置 |
| 缓存 | RedisConfig | Lettuce 连接池 + JSON 序列化 |
| DDL | sql/system.sql | sys_user 最小表结构 |

---

### Feature 3：auth-skeleton — 认证与权限骨架

**目标**：Sa-Token 集成到位，登录/登出链路跑通，认证拦截器生效，Token 持久化到 Redis。

**代码落点**：`<common-module>`（Sa-Token 配置）+ `<system-module>`（AuthController、最小 SysUser 查询）

**关键产出：**

| 类别 | 产出物 | 说明 |
|------|--------|------|
| Sa-Token 配置 | SaTokenConfig | Token 有效期、Token 风格等基础配置 |
| 拦截器 | WebMvcConfig | 路由拦截器 + 白名单放行 |
| Token 持久化 | sa-token-redis | Token 存储到 Redis |
| 登录接口 | AuthController | POST /auth/sys/login |
| 登出接口 | AuthController | POST /auth/sys/logout |
| 权限加载 | StpInterfaceImpl | 实现 Sa-Token 的 StpInterface |

---

### Feature 4：crud-framework — B 端通用 CRUD 框架

**目标**：构建 BaseController 泛型基类，继承即获得标准 CRUD 六端点 + 自动权限校验。

**代码落点**：`<common-module>`（BaseController / IService / 切面）

**关键产出：**

| 类别 | 产出物 | 说明 |
|------|--------|------|
| CRUD 基类 | BaseController<S, T> | 泛型基类，内置六个标准端点 |
| 权限校验 | PermissionCheckUtil | 读取 @PermissionPrefix，拼接权限标识并校验 |
| Service 基类 | IService<T> | 通用数据访问方法签名 |
| 脱敏切面 | DataMaskAspect | 对 @ColumnMask 字段执行脱敏 |
| 日志切面 | LogAspect | 拦截 @Log 方法，记录操作日志 |

---

## 推进顺序

```
Feature 1 (core-common)
    ↓
Feature 2 (data-layer)
    ↓
Feature 3 (auth-skeleton)
    ↓
Feature 4 (crud-framework)
```

**严格线性依赖**，不可并行。理由：
- Feature 2 需要 Feature 1 的异常体系和 R 响应
- Feature 3 需要 Feature 2 的 Redis 配置和数据库连接（登录查库）
- Feature 4 需要 Feature 3 的 Sa-Token API（BaseController 权限校验调用 StpUtil）
