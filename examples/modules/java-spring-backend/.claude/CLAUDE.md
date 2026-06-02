> 本文件在 AI 访问本模块目录下任意文件时自动加载；全局 SDD 协议 / 提交规范 / 安全红线见根目录 `.claude/CLAUDE.md`；详细规范按需从 `rules/` 加载。

# Java Spring 后端模块规范

本模块为「规格驱动开发（SDD）」框架下的一个 Java Spring 后端子模块示例。任务标签统一使用 `[BE]` 或 `[BE/<sub-module>]`。

> **编码与运行时验证分离**：编码阶段**不编译、不启动应用、不跑测试、不发请求**；所有运行时验证（编译、单元/集成测试、HTTP 联调）一律延后到**验收阶段由用户手动执行**。编码阶段只做静态自检，详见 [`rules/testing-selfcheck.md`](rules/testing-selfcheck.md)。

## 一、技术栈

| 维度 | 选型 | 代表版本 | 说明 |
| --- | --- | --- | --- |
| 语言 | Java | 17 (LTS) | 启用 record / sealed / switch 模式匹配 |
| 框架 | Spring Boot | 3.2.x | Jakarta EE 9+ 命名空间（`jakarta.*` 而非 `javax.*`） |
| Web | Spring MVC | 随 Boot | 同步 REST |
| ORM | Spring Data JPA + Hibernate | 6.x | 本示例采用 JPA；MyBatis 为可选替代方案，二选一，**全模块只用一种** |
| 数据库 | MySQL | 8.0 | InnoDB / utf8mb4 |
| 连接池 | HikariCP | 随 Boot | Boot 默认连接池 |
| 校验 | Jakarta Bean Validation | 3.0 | `jakarta.validation.*` + Hibernate Validator（JSR-380） |
| 构建 | Maven | 3.9.x | 单一 `pom.xml`，依赖版本由 Boot BOM 统一管理 |
| 工具库 | Lombok / MapStruct | 1.18.x / 1.6.x | Lombok 减少样板；MapStruct 做 Entity↔DTO 映射 |
| JSON | Jackson | 随 Boot | Boot 默认 JSON 序列化 |
| 日志 | SLF4J | 随 Boot | 统一日志门面，禁用 `System.out` |

> ORM 选型说明：本示例统一使用 **Spring Data JPA**（`Repository` 接口 + 实体注解映射）。若你的模块选择 MyBatis，请将下文 `repository` 包替换为 `mapper`（接口 + XML），其余分层约定不变。

## 二、项目结构

```text
src/main/java/com/example/<module>/
├── controller/         # 控制器：只接参数、触发校验、调 Service、返回结果
├── service/            # 业务接口（对外契约）
│   └── impl/           # 业务实现（@Service + @Transactional）
├── repository/         # 数据访问（JPA Repository 接口；MyBatis 模块为 mapper/）
├── entity/             # 持久化实体（与表一一对应）
├── dto/                # 入参对象（Request DTO，带 Bean Validation 注解）
├── vo/                 # 出参对象（Response VO，对外暴露的视图）
├── convert/            # MapStruct 转换器（Entity ↔ DTO/VO）
├── config/             # 配置类（@Configuration，如 Web、Jackson、JPA Auditing）
├── exception/          # 业务异常类 + 全局异常处理器
├── constant/           # 常量、枚举定义
└── util/               # 无状态工具类（静态方法）

src/main/resources/
├── application.yml     # 主配置
└── db/migration/       # 数据库迁移脚本（如 Flyway），DDL 以此为准
```

> **分层取向**：`controller` 依赖 `service` 接口并收发 `dto`/`vo`，业务逻辑集中在 `service.impl`，数据访问集中在 `repository`。把 Entity 直接作为 Controller 出入参会泄露持久化内部字段并耦合 API 契约，应转 DTO/VO（社区共识，详见 [`entity-persistence`](rules/entity-persistence.md)）。

## 三、铁律

以下为本模块编码遵循的核心约定，均为 Java/Spring 官方文档与社区公认的最佳实践。

| # | 铁律 | 详见 |
| --- | --- | --- |
| 1 | **分层职责清晰**：Controller 只编排（接参 / 校验 / 调用 / 返回），业务逻辑在 Service，数据访问在 Repository。 | [controller-service](rules/controller-service.md) |
| 2 | **依赖注入优先用构造器注入**：用 `final` 字段构造注入——利于单测、保证依赖不可变、启动期即暴露缺失依赖（Spring 官方推荐）。 | [controller-service](rules/controller-service.md) |
| 3 | **事务边界放在 Service 层**：写操作方法标 `@Transactional`；留意「Spring 默认只对 `RuntimeException` 回滚」这一常识陷阱，需要时显式 `rollbackFor`。 | [controller-service](rules/controller-service.md) |
| 4 | **DTO/VO 与 Entity 分离**：不把 JPA 实体直接作为 Controller 出入参，用转换器在边界转换。 | [entity-persistence](rules/entity-persistence.md) |
| 5 | **实体映射与 DDL 一致**：实体字段、类型、可空性、长度与迁移脚本 DDL 对齐；改字段先改迁移脚本。 | [entity-persistence](rules/entity-persistence.md) |
| 6 | **入参用 Bean Validation 校验**：Controller 入参 DTO 加 `@Valid` + JSR-380 注解（`@NotBlank`/`@Email`/`@Size` 等），不信任前端传值。 | [exception-response](rules/exception-response.md) |
| 7 | **全局异常处理 + 标准错误响应**：用 `@RestControllerAdvice` 集中处理，错误响应推荐 Spring 6 内置的 RFC 7807 `ProblemDetail`（或 `ResponseEntity` + 合适 HTTP 状态码）；不吞异常、不暴露堆栈。 | [exception-response](rules/exception-response.md) |
| 8 | **乐观锁防并发覆盖**：可并发更新的实体加 `@Version`，更新走「查-改-存」并处理冲突，不无脑全字段覆盖。 | [entity-persistence](rules/entity-persistence.md) |

> 通用 Java 实践（贯穿各层）：日志用 **SLF4J**（不用 `System.out`）；善用 `Optional`，集合不返回 `null`；用枚举 / 常量替代魔法值；遵循 Java 官方命名约定；不捕获异常后静默吞掉。

## 四、规则文件索引

| 文件 | 内容 | 何时加载 |
| --- | --- | --- |
| [`rules/controller-service.md`](rules/controller-service.md) | Controller/Service 分层职责、构造器注入、`@Transactional` 与回滚常识、事务内避免外部副作用 | 编写或修改 controller / service 时 |
| [`rules/entity-persistence.md`](rules/entity-persistence.md) | 实体映射、主键策略、JPA Auditing 审计字段、`@Version` 乐观锁、DTO/VO 与 Entity 分离 | 编写或修改 entity / repository / dto / vo 时 |
| [`rules/exception-response.md`](rules/exception-response.md) | `@RestControllerAdvice` 全局处理、RFC 7807 ProblemDetail / ResponseEntity、Bean Validation 失败处理、HTTP 状态码 | 设计接口返回 / 异常 / 校验失败处理时 |
| [`rules/testing-selfcheck.md`](rules/testing-selfcheck.md) | 编码阶段静态自检清单；运行时验证延后到验收阶段 | 完成一段编码、提交前自检时 |
