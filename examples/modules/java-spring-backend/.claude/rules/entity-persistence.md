> 本文件为本模块编码规范的一部分，按需加载。完整索引见 [`CLAUDE.md`](../CLAUDE.md)。

# 规则：Entity 映射与持久化

## 1. 实体映射基本约定（铁律 5）

- 一个实体对应一张表；实体放在 `entity/`，不直接作为接口出入参返回前端（转 VO，见第 5 节）。
- 字段、类型、可空、长度须与 `db/migration` 的 DDL 严格一致。改字段先改迁移脚本，再改实体，否则运行时报列不存在 / 类型不匹配。
- 表名 / 列名用下划线（`user_account`），实体属性用驼峰（`userAccount`），由 Hibernate 命名策略映射，避免手写大量 `@Column(name=...)`，仅在确有差异时标注。

```java
@Entity
@Table(name = "user_account")
public class UserAccount extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY) // 交给 DB 自增主键
    private Long id;

    @Column(nullable = false, length = 32)
    private String username;

    @Column(nullable = false, length = 128)
    private String email;
}
```

## 2. 主键策略（铁律 5）

采用 JPA/数据库的**标准**主键生成策略，按场景择一：

- **数据库自增**：`@GeneratedValue(strategy = GenerationType.IDENTITY)`，对应 MySQL `AUTO_INCREMENT`，最常用、最简单。
- **UUID**：需要全局唯一、跨库不冲突、或希望在插库前就拿到 ID 时，可用 `UUID`（`@GeneratedValue(strategy = GenerationType.UUID)`，Hibernate 6 内置支持），代价是占用更多存储、索引局部性较差。

> 选型取舍：自增主键简单、紧凑、索引友好，但强依赖单库；UUID 全局唯一、便于分布式生成，但更长。按业务实际权衡，无需引入额外的应用层 ID 生成机制。

## 3. 审计公共字段（JPA Auditing）

用可继承的 `BaseEntity`（`@MappedSuperclass`）统一承载审计字段，配合 JPA Auditing 自动填充（需在配置类启用 `@EnableJpaAuditing`）：

```java
@MappedSuperclass
@EntityListeners(AuditingEntityListener.class)
public abstract class BaseEntity {

    @CreatedBy
    @Column(name = "create_by", updatable = false)
    private Long createBy;

    @CreatedDate
    @Column(name = "create_time", updatable = false)
    private LocalDateTime createTime;

    @LastModifiedBy
    @Column(name = "update_by")
    private Long updateBy;

    @LastModifiedDate
    @Column(name = "update_time")
    private LocalDateTime updateTime;
}
```

- 时间统一用 `LocalDateTime`（对应 DB `DATETIME`），不用过时的 `java.util.Date`。
- `createBy` / `createTime` 标 `updatable = false`，防止更新时被覆盖。

## 4. 乐观锁（铁律 8）

可并发更新的实体加 `@Version`，更新走「查 → 改 → 存」，让 JPA 自动校验版本：

```java
@Version
@Column(name = "version")
private Integer version;
```

- **为什么**：两个请求同时读到同一行再各自保存，会发生「后写覆盖先写」（lost update）。`@Version` 在 UPDATE 时带上 `WHERE version = ?`，版本不符抛 `OptimisticLockException`，业务层捕获后提示重试。
- ❌ 不要「先 `findById` 再无脑 `save` 全字段」却完全不做版本控制。

## 5. DTO / VO 与 Entity 分离（铁律 4）

| 类型 | 位置 | 用途 | 约束 |
| --- | --- | --- | --- |
| Entity | `entity/` | 持久化 | 不直接作为接口出入参 |
| DTO | `dto/` | 接口入参 | 带 Bean Validation 注解 |
| VO | `vo/` | 接口出参 | 只暴露前端需要的字段 |

```java
// ✅ 入参用 DTO，只接收业务允许客户端提供的字段
public class UserCreateDTO {
    @NotBlank private String username;
    @Email @NotBlank private String email;
}

// ❌ 直接拿 Entity 当入参：客户端可篡改 id / 审计字段 / version，且泄露内部结构
public UserVO create(@RequestBody UserAccount entity) { ... }
```

- Entity ↔ DTO/VO 用 MapStruct 转换器（`convert/`），不手写大量 getter/setter 搬运，也不让一个类同时充当三种角色。
- **为什么分离**：Entity 直接出入会泄露内部字段（如 `password`、`version`）、让入参可篡改任意字段、并使持久化模型与 API 契约强耦合，后续改表即破坏接口。

## Do / Don't

- ✅ 字段与 DDL 一致，改字段先改迁移脚本。
- ✅ 主键用 DB 自增或 UUID 等标准策略。
- ✅ 审计字段走 `BaseEntity` + JPA Auditing；时间用 `LocalDateTime`。
- ✅ 并发更新实体加 `@Version`。
- ✅ 接口出入参用 DTO/VO，经转换器与 Entity 互转。
- ❌ Entity 直接作为接口出参 / 入参。
- ❌ 无版本控制地全字段覆盖保存。
- ❌ 用过时的 `java.util.Date` 承载时间字段。
