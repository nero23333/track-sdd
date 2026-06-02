> 本文件为本模块编码规范的一部分，按需加载。完整索引见 [`CLAUDE.md`](../CLAUDE.md)。

# 规则：Controller / Service 分层

## 1. 职责边界（铁律 1）

清晰的分层是 Spring 应用的基础约定：

- **Controller**：只做编排——接收参数、触发校验（`@Valid`）、调用 Service、返回结果。不写业务逻辑、不管理事务、不直接访问数据层。
- **Service 接口**：对外业务契约，放在 `service/`；其它层依赖接口而非实现。
- **Service 实现**：放在 `service/impl/`，承载业务逻辑与事务边界。
- **Repository**：只负责数据访问。

### ✅ 推荐：Controller 保持轻薄

```java
@RestController
@RequestMapping("/api/users")
public class UserController {

    private final UserService userService; // 构造注入，依赖接口

    public UserController(UserService userService) {
        this.userService = userService;
    }

    @PostMapping
    public ResponseEntity<UserVO> create(@Valid @RequestBody UserCreateDTO dto) {
        UserVO vo = userService.create(dto); // 业务交给 Service
        return ResponseEntity.status(HttpStatus.CREATED).body(vo);
    }
}
```

### ❌ 不推荐：Controller 里写业务 / 直连数据层

```java
@PostMapping
public UserVO create(@RequestBody UserCreateDTO dto) {       // ❌ 缺 @Valid
    if (userRepository.existsByEmail(dto.getEmail())) { ... } // ❌ Controller 直连 Repository
    User u = new User();                                      // ❌ Controller 拼实体、写业务
    return ...;                                               // ❌ 业务散落、无事务边界
}
```

**为什么**：把业务塞进 Controller 会让逻辑无法复用、难以单测，且绕过 Service 的事务与业务规则边界。

## 2. 依赖注入：优先构造器注入（铁律 2）

Spring 官方文档明确推荐**构造器注入**：依赖可声明为 `final`（不可变）、利于单元测试（直接 new 传入 mock）、且在 Bean 创建期就暴露缺失依赖，而非延迟到运行期。

### ✅ 推荐：构造器注入 final 字段

```java
@Service
public class UserServiceImpl implements UserService {

    private final UserRepository userRepository;
    private final UserConverter userConverter;

    // 单一构造器时可省略 @Autowired，Spring 自动注入
    public UserServiceImpl(UserRepository userRepository, UserConverter userConverter) {
        this.userRepository = userRepository;
        this.userConverter = userConverter;
    }
}
```

### ❌ 不推荐：字段注入

```java
@Service
public class UserServiceImpl implements UserService {
    @Autowired
    private UserRepository userRepository; // ❌ 不可声明 final、隐藏依赖、单测难以注入 mock
}
```

> 当两个 Bean 互相依赖形成循环时，通常是职责划分的信号——优先考虑把共用的逻辑抽到第三个独立组件，让双方单向依赖它，从根上解开循环，而非靠延迟注入掩盖。

## 3. 事务（铁律 3）

- 事务边界放在 **Service 实现层**的写操作方法上：`@Transactional`。
- **常识陷阱：Spring 默认只对 `RuntimeException`（及 `Error`）回滚**，受检异常（checked exception）默认**不会**触发回滚。若业务会抛受检异常且希望回滚，显式声明 `@Transactional(rollbackFor = ...)`。

```java
@Service
public class AccountServiceImpl implements AccountService {

    private final AccountRepository accountRepository;

    public AccountServiceImpl(AccountRepository accountRepository) {
        this.accountRepository = accountRepository;
    }

    @Transactional // 默认对 RuntimeException 回滚；需覆盖受检异常时加 rollbackFor
    public void transfer(Long fromId, Long toId, BigDecimal amount) {
        // ... 读改存，全程在同一事务内
    }
}
```

- **`@Transactional` 自调用失效**：同类内部方法直接调用不经过代理，事务注解不生效——需拆到另一个 Bean，或通过注入的代理调用。

### 事务内避免外部副作用

事务方法内应尽量只做数据库读写。远程调用、发消息、发邮件等**外部副作用**若放在事务中途，一旦事务回滚，副作用已经发生、无法撤销，下游会读到并不存在的数据。通用做法是把这类副作用安排在**事务成功提交之后**再触发（例如 Spring 的 `@TransactionalEventListener(phase = AFTER_COMMIT)`）。

```java
// ✅ 提交后再发布通知，避免回滚后副作用已外泄
@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
public void onUserRegistered(UserRegisteredEvent event) {
    notificationService.sendWelcome(event.userId());
}
```

## Do / Don't

- ✅ Controller 只接参 + 校验 + 调 Service + 返回结果。
- ✅ 依赖接口，构造器注入 `final` 字段。
- ✅ 写操作在 Service 层加 `@Transactional`；按需 `rollbackFor` 覆盖受检异常。
- ✅ 外部副作用安排在事务提交后触发。
- ❌ Controller 直连 Repository / 拼装 Entity / 写业务逻辑。
- ❌ 用字段注入代替构造器注入。
- ❌ 误以为受检异常会自动回滚而漏写 `rollbackFor`。
- ❌ 在事务中途发消息 / 远程调用。
