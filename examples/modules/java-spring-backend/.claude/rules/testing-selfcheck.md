> 本文件为本模块编码规范的一部分，按需加载。完整索引见 [`CLAUDE.md`](../CLAUDE.md)。

# 规则：编码阶段静态自检 / 验收阶段验证

本框架**严格区分编码与运行时验证**：

> 编码阶段**不编译、不启动应用、不跑测试、不发请求**。AI 在编码阶段只做**静态自检**（读代码、Grep 核对），所有需要运行的验证一律延后到**验收阶段由用户手动执行**。

**为什么**：编码环境往往没有完整的数据库 / 中间件 / 配置；盲目编译跑测易产生误导性失败，也拖慢节奏。把「写得对不对」（静态可查）与「跑起来对不对」（需环境）分开，让 AI 专注前者，由用户在真实环境做后者。

## 1. 编码阶段静态自检清单（每完成一段编码、提交前逐项过）

- [ ] **引用真实存在**：调用的类 / 方法 / 字段确实存在且签名匹配——用 Grep 在仓库中核实，不要凭记忆假设有某个方法。
- [ ] **import 完整且正确**：用到的类都已 import；Spring Boot 3 用 `jakarta.*`（如 `jakarta.validation`、`jakarta.persistence`），**不是** `javax.*`。
- [ ] **字段与 DDL 一致**：新增/改动的实体字段，与 `db/migration` 的 DDL（列名、类型、可空、长度）逐一对齐。
- [ ] **分层合规**：Controller 未直连 Repository / Entity；业务逻辑在 Service；依赖为构造器注入 `final` 字段；接口出入参用 DTO/VO 而非 Entity。
- [ ] **校验与异常合规**：入参 DTO 已 `@Valid` 且配齐 Bean Validation 注解；异常由 `@RestControllerAdvice` 全局处理并返回合适 HTTP 状态码 / `ProblemDetail`；未静默吞异常。
- [ ] **事务正确**：写操作在 Service 实现层且标 `@Transactional`；若需对受检异常回滚已加 `rollbackFor`；事务内无外部副作用（消息 / 远程调用放提交后）。
- [ ] **乐观锁**：可并发更新的实体已加 `@Version` 并按「查-改-存」处理冲突。
- [ ] **通用 Java 实践**：日志用 SLF4J（无 `System.out`）；集合不返回 `null`；魔法值用枚举 / 常量替代；命名遵循 Java 官方约定。

### 用 Grep 做静态验证的示例

```text
# 确认被调用的 Service 方法真实存在
Grep  pattern="UserVO getById\(" path=service/UserService.java

# 确认引用的常量 / 枚举已定义，避免引用不存在的成员
Grep  pattern="UserStatus\.ACTIVE"  path=constant/UserStatus.java
```

## 2. 不写单元测试

- 本框架约定**编码阶段不编写、不运行单元测试 / 集成测试**。不要新增 `src/test` 下的测试类，也不要执行 `mvn test`。
- 业务正确性由验收阶段的 HTTP 联调与用户评审保证；静态正确性由上方自检清单保证。

## 3. 验收阶段（由用户 / 专门 Agent 执行，AI 编码阶段不触发）

- **编译 / 启动**：用户在本地或 CI 执行 `mvn compile` / 启动应用，验证可编译可运行。
- **HTTP 接口测试**：走 `api-test` Skill（PowerShell HTTP 测试助手，自动处理登录取 token、UTF-8 中文请求、并产出结构化报告）。AI 在编码阶段**不主动发请求**。
- **数据核对**：如需查库验证，走只读的 `db-query` Skill（仅 SELECT/SHOW/DESCRIBE；写操作会被拒绝并返回 SQL 脚本给用户手动执行）。

## Do / Don't

- ✅ 编码阶段只做静态自检：Grep 核对引用、对齐 DDL、检查注解与分层。
- ✅ 把编译、跑测、HTTP 联调延后到验收阶段，由用户 / 对应 Skill 执行。
- ❌ 编码阶段编译、启动应用、跑测试、发 HTTP 请求。
- ❌ 新增单元测试 / 集成测试类。
- ❌ 凭记忆假设某方法 / 常量存在却不 Grep 核实。
