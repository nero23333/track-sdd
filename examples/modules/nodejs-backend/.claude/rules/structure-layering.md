# 规则：分层与依赖注入（structure-layering）

> 加载时机：新建 / 调整 module、controller、service、provider 时。
> 依据：NestJS 官方文档对 Module / Provider / DI 的组织约定。

## 一、模块化组织与分层职责

NestJS 以 `Module` 为组织单元，推荐 Controller 负责 HTTP 编排、Service 承载业务、Provider 经 DI 装配。

| 层 | 职责 | 不建议 |
|----|------|------|
| Controller | 解析入参、调用 Service、返回结果 | 写业务分支 / 直接访问数据库 |
| Service | 业务逻辑、编排、事务边界 | 与 HTTP 传输细节耦合 / 手拼 SQL |
| Repository（可选） | 封装 ORM 数据访问 | 含业务规则 |

### Controller 保持轻薄

```typescript
// ✅ 推荐：Controller 只做编排，业务下沉到 Service
@Controller('users')
export class UserController {
  constructor(private readonly userService: UserService) {}

  @Post()
  async create(@Body() dto: CreateUserDto): Promise<UserResponseDto> {
    return this.userService.create(dto);
  }
}
```

```typescript
// ❌ 不推荐：业务逻辑漏进 Controller
@Post()
async create(@Body() dto: CreateUserDto) {
  const exists = await this.prisma.user.findUnique({ where: { email: dto.email } });
  if (exists) throw new ConflictException('Email already exists');
  return this.prisma.user.create({ data: { ...dto, status: 'ACTIVE' } });
}
```

**为什么**：Controller 绑定 HTTP 语义。业务留在 Controller 则无法被其他入口（定时任务 / 消息消费者）复用，也难以脱离 HTTP 上下文单测。

## 二、依赖注入：构造注入

NestJS 的核心是 IoC 容器，推荐通过构造函数注入依赖，声明为 `private readonly`。

```typescript
// ✅ 推荐：构造函数注入，依赖由 Nest 容器管理，便于替换 / mock
@Injectable()
export class ArticleService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly userService: UserService, // 跨模块拿对方导出的 provider
  ) {}
}
```

```typescript
// ❌ 不推荐：手动 new，绕过容器，单例失效、无法注入测试替身
@Injectable()
export class ArticleService {
  private userService = new UserService(new PrismaService());
}
```

**Do**：依赖一律进构造函数；测试时通过 `Test.createTestingModule` 覆盖 provider 即可隔离。
**Don't**：在方法体里 `new` 一个 Service / Repository。

## 三、跨模块协作：通过导出的 provider

模块间协作时，被依赖方在自己的 `Module` 里 `exports` 对应 provider，依赖方 `imports` 该 Module 后注入。

```typescript
// user.module.ts —— 对外导出 UserService，Repository 留作模块私有实现
@Module({
  providers: [UserService, UserRepository],
  controllers: [UserController],
  exports: [UserService],
})
export class UserModule {}
```

```typescript
// ✅ 推荐：article 模块需要用户信息，调用 UserService
const author = await this.userService.findById(article.authorId);
```

**为什么**：通过对方暴露的 provider 协作，可保留其内部业务规则（软删除过滤、权限校验等），避免越过模块边界直接依赖其私有实现造成隐性耦合。

## 四、单一职责与可测试性

- 一个 Service 只承担一类业务核心，方法职责清晰，便于独立单测。
- 当两个 Service 互相依赖（循环依赖）时，通常是职责未分清的信号：把双方共用的逻辑抽到一个独立组件，让它们单向依赖它，从根上解开循环，而不是用 `forwardRef` 等延迟手段掩盖症状。
- 依赖通过构造注入，单测时用 mock/stub 替换协作者，不依赖真实 DB / 网络。

## 五、异常处理：内置 HttpException 体系 + Exception Filter

推荐使用 NestJS 内置异常类（`NotFoundException` / `ConflictException` / `BadRequestException` 等），并遵循标准 HTTP 状态码语义；跨切面的统一异常处理交给 Exception Filter。

```typescript
// ✅ 推荐：用语义化的内置异常，状态码符合 HTTP 规范
async findById(id: string): Promise<UserResponseDto> {
  const user = await this.userRepository.findById(id);
  if (!user) {
    throw new NotFoundException(`User ${id} not found`); // → 404
  }
  return this.toResponse(user);
}
```

```typescript
// ✅ 推荐：用 Exception Filter 统一处理跨切面的异常（如日志、错误体格式）
@Catch()
export class AllExceptionsFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost) {
    const ctx = host.switchToHttp();
    const response = ctx.getResponse();
    const status =
      exception instanceof HttpException
        ? exception.getStatus()
        : HttpStatus.INTERNAL_SERVER_ERROR;
    response.status(status).json(/* 标准错误体，遵循 HTTP 语义 */);
  }
}
```

```typescript
// ❌ 不推荐：吞掉异常 / 一律返回 200，把错误语义藏进 body
async findById(id: string) {
  const user = await this.userRepository.findById(id);
  if (!user) return { ok: false }; // 客户端无法靠状态码区分成败
}
```

**Do**：用内置异常表达失败语义，依赖框架将其映射为正确的 HTTP 状态码；统一行为放进 Exception Filter。
**Don't**：用 200 + 自定义标志位掩盖错误，或在每个 Controller 里重复手写 try/catch 拼错误体。
