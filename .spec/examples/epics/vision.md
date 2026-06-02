# Epic：api-foundation — 后端通用底座搭建

> **说明**：本文件是 `.spec/examples/epics/` 下的格式示例，AI 即兴生成 Epic vision.md 时必须参照此格式。
> 实际使用时删除本说明块。

> epic: api-foundation
> 创建日期：2026-05-12
> 状态：🔄 进行中

---

## 一、核心问题

<backend-root> 后端目前仅有 Maven 多模块骨架（11 个模块的 pom.xml + 空的 src 目录），
尚无任何可运行的基础设施代码。所有业务模块（商品、订单、设备、AI 等）都依赖一套
统一的底层能力（异常体系、响应封装、CRUD 基类、数据库配置、权限骨架等），
这些能力必须先行搭建并验证可用，后续业务开发才能高效启动。

---

## 二、业务流程闭环

> 描述 Epic 完成后，必须能跑通的端到端闭环。用流程图直观展示全链路，证明整套基础设施可用。

```
应用启动（Spring Boot + MyBatis Flex + Sa-Token + Redis 正常初始化）
    ↓
管理员登录（POST /auth/sys/login → 校验账密 → Sa-Token 颁发 Token）
    ↓
携带 Token 访问受保护接口（Header: Authorization）
    ↓
权限校验通过 → 调用 BaseController 内置 CRUD
    ├── 新增（add）→ 雪花 ID 自动生成、通用字段自动填充 → 入库
    ├── 分页查询（page）→ 标准分页响应
    ├── 详情查询（detail）→ 单条返回
    ├── 更新（update）→ 乐观锁生效、通用字段更新
    └── 删除（delete）→ 软删除或物理删除
    ↓
统一响应（R 对象：{ code: 200, msg: "success", data: {...} }）
    ↓
异常场景兜底
    ├── 未登录 → Sa-Token 拦截 → 返回标准错误响应（401）
    ├── 无权限 → @SaCheckPermission 拦截 → 返回标准错误响应（403）
    ├── 参数校验失败 → AppException → 全局异常处理器 → 标准错误响应
    ├── 数据不存在 → InnerException → 全局异常处理器 → 标准错误响应
    └── 未知异常 → 全局异常处理器 → 通用错误响应（500）
    ↓
登出（POST /auth/sys/logout → Token 失效）
```

---

## 三、完成后获得的能力

> 按能力类别分表罗列。每个能力一行，说明栏简明扼要。

### 3.1 异常体系

| 能力 | 说明 |
|------|------|
| AppException | 面向 C 端用户的业务异常，携带错误码 |
| InnerException | 面向后台/开发的内部异常，直接携带中文描述 |
| ExceptionEnum | 错误码枚举，按模块分段管理 |
| GlobalExceptionHandler | 全局异常处理器，统一捕获所有异常并转换为标准 R 响应 |

### 3.2 统一响应

| 能力 | 说明 |
|------|------|
| R 对象 | 所有接口统一返回 `{ code, msg, data }` |
| 分页响应 | 标准分页结构 `{ total, list }` 包装在 R.data 中 |

### 3.3 基础 CRUD 框架

| 能力 | 说明 |
|------|------|
| BaseController<S, T> | 泛型基类，内置 list / page / detail / add / update / delete 六个标准端点 |
| IService<T> 基接口 | 提供通用的数据访问方法签名 |

### 3.4 数据库基础设施

| 能力 | 说明 |
|------|------|
| MyBatis Flex 配置 | Mapper 扫描、APT 代码生成、分页插件 |
| 雪花 ID 生成器 | 全局统一主键策略 |
| 乐观锁 | @Column(version = true) 配置 |

### 3.5 认证与权限骨架

| 能力 | 说明 |
|------|------|
| Sa-Token 集成 | Token 生成、校验、续期、踢人下线 |
| 登录/登出接口 | 最小化实现：账号密码登录 + Token 颁发 + 登出失效 |
| 认证拦截器 | 全局拦截 + 白名单放行 |

---

## 四、明确排除（非目标）

> 列出明确不在本 Epic 范围内的事项，并说明理由。防止范围蔓延。

| 排除项 | 理由 |
|--------|------|
| <system-module> 完整业务（角色/权限/部门/菜单 CRUD） | 属于独立业务模块，后续 Feature 单独推进 |
| MQ 消息框架（RabbitMQ） | 底座验证阶段不需要消息队列 |
| 定时任务框架 | 无底座阶段的使用场景 |
| 前端联调 | 本 Epic 仅后端 |
| 文件上传 / OSS | 属于具体业务需求，非底座 |

---

## 五、阶段规划与 Feature 要点（粗粒度）

> 给出 Feature 分阶段概览。每阶段列出要点，不下沉到技术细节（详见 roadmap.md）。

### 阶段一：核心基础设施（<common-module>）

建立所有模块共享的底层能力，此阶段产出的代码不依赖数据库，不依赖 Spring 容器启动。

**Feature 要点：**
- 异常体系：AppException + InnerException + ExceptionEnum + GlobalExceptionHandler
- 统一响应：R 对象 + 分页结构封装
- 通用工具：BeanFieldsUtils（通用字段填充）
- 自定义注解：@PermissionPrefix、@IgnoreDataMask、@ColumnMask、@Log
- 自定义切面：DataMaskAspect、LogAspect

### 阶段二：数据层基础设施

让项目能连接数据库、执行 ORM 操作。

**Feature 要点：**
- MyBatis Flex 全局配置（Mapper 扫描、APT、分页插件）
- 雪花 ID 生成器（KeyGenerators）
- PostgreSQL + HikariCP 连接池
- Redis 连接 + JSON 序列化配置

### 阶段三：CRUD 框架 + 权限骨架

在数据层之上构建 BaseController 体系和认证拦截。

**Feature 要点：**
- BaseController<S, T> 泛型基类（六个标准端点）
- Sa-Token 集成（配置 + 拦截器 + 白名单）
- 登录/登出最小接口（AuthController）

### 阶段四：端到端验证

用一个真实实体跑通完整闭环。

**Feature 要点：**
- sys_user 表对应的 Entity / Mapper / Service / Controller 最小实现
- 验证闭环：启动 → 登录 → 带 Token CRUD → 异常兜底 → 登出

---

## 六、关键约束

| 约束 | 说明 |
|------|------|
| 技术栈锁定 | Java 21 + Spring Boot 4.0.6 + MyBatis Flex 1.11.6 + Sa-Token 1.45.0 + PostgreSQL 17 + Redis 8.0 |
| 包前缀 | `com.example` |
| 数据库 | PostgreSQL，表前缀 `tb_`，雪花 ID 主键 |
| 代码落点 | 底座代码主要落在 <common-module>，验证用实体落在 <system-module> |

---

## 七、成功标准

> 从端到端可验证的角度列出，每条都应是可执行的验证步骤。

1. 项目能正常启动，Spring Boot + MyBatis Flex + Sa-Token + Redis 全部初始化成功
2. 登录接口可调通：POST 登录 → 返回 Token
3. 携带 Token 访问 BaseController 内置 CRUD 接口，六个端点均可正常工作
4. 权限校验生效：未登录返回 401，无权限返回 403
5. 异常兜底生效：参数错误、数据不存在等场景均返回标准 R 错误响应
6. 雪花 ID 自动生成、通用字段自动填充、乐观锁机制均可验证
