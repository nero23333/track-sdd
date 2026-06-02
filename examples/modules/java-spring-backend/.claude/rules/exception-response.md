> 本文件为本模块编码规范的一部分，按需加载。完整索引见 [`CLAUDE.md`](../CLAUDE.md)。

# 规则：异常处理与错误响应

## 1. 用合适的 HTTP 状态码表达结果

REST 接口应让 **HTTP 状态码**承载语义：成功用 2xx（创建用 `201 Created`），客户端错误用 4xx（参数 `400`、未认证 `401`、无权限 `403`、资源不存在 `404`、冲突 `409`），服务端错误用 5xx。用 `ResponseEntity` 控制状态码与响应体，不要把一切都裹成 HTTP 200。

```java
@PostMapping
public ResponseEntity<UserVO> create(@Valid @RequestBody UserCreateDTO dto) {
    UserVO vo = userService.create(dto);
    return ResponseEntity.status(HttpStatus.CREATED).body(vo); // 201
}
```

## 2. 错误响应推荐 RFC 7807 ProblemDetail（铁律 7）

Spring 6 / Spring Boot 3 内置了 **RFC 7807 `ProblemDetail`**——这是当前 Spring 官方标准的错误响应格式，字段为 `type` / `title` / `status` / `detail` / `instance`，可附加扩展属性。优先用它表达错误，无需自定义错误响应信封。

```java
ProblemDetail pd = ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, "用户不存在");
pd.setTitle("Resource Not Found");
// 需要时附加扩展字段
pd.setProperty("resource", "user");
```

## 3. 业务异常类

业务失败抛自定义运行时异常，交由全局处理器统一翻译为标准错误响应，避免在各处零散 `return`：

```java
public class ResourceNotFoundException extends RuntimeException {
    public ResourceNotFoundException(String message) {
        super(message);
    }
}
```

### ✅ 推荐：业务层抛异常

```java
UserAccount user = userRepository.findById(id)
        .orElseThrow(() -> new ResourceNotFoundException("用户不存在: " + id));
```

> 继承 `RuntimeException`（非受检），避免污染方法签名；它在事务下也能触发 Spring 默认回滚。

### ❌ 不推荐：捕获后静默吞掉

```java
try {
    userService.create(dto);
} catch (Exception e) {
    // ❌ 吞掉异常，调用方误以为成功，问题被掩盖
}
```

## 4. 全局异常处理（@RestControllerAdvice）（铁律 7）

用 `@RestControllerAdvice` 集中把异常翻译成 `ProblemDetail`，并隐藏内部堆栈：

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class); // SLF4J

    // 业务异常 → 404
    @ExceptionHandler(ResourceNotFoundException.class)
    public ProblemDetail handleNotFound(ResourceNotFoundException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, e.getMessage());
    }

    // Bean Validation 失败（@Valid 触发）→ 400
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ProblemDetail handleValidation(MethodArgumentNotValidException e) {
        ProblemDetail pd = ProblemDetail.forStatus(HttpStatus.BAD_REQUEST);
        pd.setTitle("Validation Failed");
        Map<String, String> errors = new LinkedHashMap<>();
        for (FieldError fe : e.getBindingResult().getFieldErrors()) {
            errors.put(fe.getField(), fe.getDefaultMessage());
        }
        pd.setProperty("errors", errors); // 字段级错误作为扩展属性
        return pd;
    }

    // 兜底：未预期异常 → 500，记日志但不向前端暴露细节
    @ExceptionHandler(Exception.class)
    public ProblemDetail handleUnknown(Exception e) {
        log.error("Unhandled exception", e); // 内部记日志，便于排查
        return ProblemDetail.forStatusAndDetail(
                HttpStatus.INTERNAL_SERVER_ERROR, "服务器内部错误");
    }
}
```

- **为什么**：集中处理避免每个接口重复 try-catch；兜底分支防止内部异常 / 堆栈 / SQL 泄露给前端（安全 + 体验）。
- 日志用 **SLF4J**（`LoggerFactory.getLogger`），不要 `System.out.println` / `e.printStackTrace()`。

> 也可让 `@RestControllerAdvice` 继承 `ResponseEntityExceptionHandler`，复用 Spring 对框架内置异常（如 `MethodArgumentNotValidException`）的 `ProblemDetail` 默认处理。

## 5. 参数校验：Bean Validation（铁律 6）

Controller 入参 DTO 加 `@Valid`，字段用 JSR-380 注解，不在 Controller 里手写 `if` 判空：

```java
public class UserCreateDTO {
    @NotBlank(message = "用户名不能为空")
    @Size(max = 32, message = "用户名长度不能超过 32")
    private String username;

    @NotBlank(message = "邮箱不能为空")
    @Email(message = "邮箱格式不正确")
    private String email;
}
```

校验失败抛 `MethodArgumentNotValidException`，由第 4 节统一转成 `400` + `ProblemDetail`。

## Do / Don't

- ✅ 用合适的 HTTP 状态码（2xx/4xx/5xx）表达结果，配合 `ResponseEntity`。
- ✅ 错误响应用 Spring 6 内置 RFC 7807 `ProblemDetail`。
- ✅ 业务失败抛运行时异常，由 `@RestControllerAdvice` 全局兜底。
- ✅ 入参 DTO `@Valid` + Bean Validation 注解；日志用 SLF4J。
- ❌ 把一切都裹成 HTTP 200、靠响应体内字段表达成败。
- ❌ 捕获异常后静默吞掉，或把堆栈 / SQL 暴露给前端。
- ❌ 在 Controller 里手写判空校验。
