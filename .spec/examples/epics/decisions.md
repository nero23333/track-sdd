# Epic：api-foundation — 技术决策记录

> **说明**：本文件是 `.spec/examples/epics/` 下的格式示例，AI 生成 Epic decisions.md 时必须参照此格式。
> 实际使用时删除本说明块。ADR 编号在 Epic 范围内单调递增。
> decisions.md 按需创建，非必需文件。仅在出现影响多个 Feature 的重大技术选型时记录。

> epic: api-foundation
> 创建日期：2026-05-12

---

## ADR-001 ORM 框架选型：MyBatis Flex

- **日期**：2026-05-12
- **状态**：✅ 采纳
- **背景**：项目需要一套 ORM 框架，需支持灵活的动态 SQL、代码生成、分页插件，并与 Spring Boot 深度集成。
- **选项**：
  1. MyBatis Plus — 社区活跃，生态成熟，但 APT 支持较弱
  2. MyBatis Flex — 轻量、APT 原生支持、链式查询 API 简洁
  3. JPA/Hibernate — 自动建表方便，但动态 SQL 灵活度不足
- **决策**：选择 MyBatis Flex
- **理由**：APT 编译期代码生成避免反射开销，链式查询 API 可读性好，与 Spring Boot Starter 集成简洁。团队已有 MyBatis 使用经验，迁移成本低。
- **影响**：所有模块的 Mapper / Entity 遵循 MyBatis Flex 约定；主键策略使用 KeyGenerators；乐观锁使用 @Column(version = true)。

---

## ADR-002 数据库选型：PostgreSQL 替代 MySQL

- **日期**：2026-05-13
- **状态**：✅ 采纳
- **背景**：原计划使用 MySQL，但考虑到后续 AI 模块需要向量检索能力（pgvector），且 PostgreSQL 在 JSON 处理和扩展性上更优。
- **选项**：
  1. MySQL 8.0 — 团队熟悉，社区广泛
  2. PostgreSQL 17 — 扩展性强，JSON/向量检索原生支持
- **决策**：选择 PostgreSQL 17
- **理由**：pgvector 扩展可直接支持未来 AI 模块的语义检索需求，避免引入独立向量数据库。JSON 列存储和查询能力也优于 MySQL。
- **影响**：所有 DDL 按 PostgreSQL 语法编写；连接池使用 HikariCP；Feature 2（data-layer）的 application.yml 配置需适配 PostgreSQL 驱动。
