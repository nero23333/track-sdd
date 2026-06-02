# 规则：DTO 与校验（dto-validation）

> 加载时机：新增 / 修改接口入参出参时。
> 依据：NestJS 官方对 ValidationPipe + class-validator 的推荐用法，及 TypeScript 社区对类型安全的共识。

## 一、所有外部输入走 DTO + class-validator

```typescript
// ✅ 推荐：用 DTO 声明结构并附 class-validator 装饰器
import { IsEmail, IsString, Length, IsOptional, IsInt, Min } from 'class-validator';

export class CreateUserDto {
  @IsEmail()
  email: string;

  @IsString()
  @Length(2, 32)
  username: string;

  @IsOptional()
  @IsInt()
  @Min(0)
  age?: number;
}
```

```typescript
// ❌ 不推荐：直接读裸对象，无校验、无类型
@Post()
create(@Body() body: any) {        // any 关闭了类型与校验保护
  return this.userService.create(body);
}
```

**为什么**：DTO 是「契约 + 校验」的单一载体。脏数据应在进入 Service 前被拦截，而非在落库时才报数据库约束错。

## 二、全局开启 ValidationPipe

```typescript
// main.ts —— 编码阶段保证这段存在并正确，运行验证延后到验收阶段
app.useGlobalPipes(
  new ValidationPipe({
    whitelist: true,            // 自动剔除 DTO 未声明的字段
    forbidNonWhitelisted: true, // 出现多余字段直接 400
    transform: true,            // 借 class-transformer 按 DTO 类型转换（如 query string → number）
  }),
);
```

**Do**：`whitelist + transform` 同开，让请求体严格对齐 DTO；类型转换交给 class-transformer。
**Don't**：在每个 Controller 里手写 `if (!dto.email) throw ...` 这类重复校验。

## 三、请求 DTO 与响应 DTO 分离

```typescript
// ✅ 推荐：响应类型独立，不把实体 / 含敏感字段的对象直接返回
export class UserResponseDto {
  id: string;
  email: string;
  username: string;
  // 不含 passwordHash 等敏感字段
}

// service 里显式映射，控制对外暴露面
private toResponse(user: User): UserResponseDto {
  return { id: user.id, email: user.email, username: user.username };
}
```

```typescript
// ❌ 不推荐：直接把数据库实体甩给客户端
async findById(id: string): Promise<User> {
  return this.prisma.user.findUniqueOrThrow({ where: { id } }); // 泄露 passwordHash、内部字段
}
```

**为什么**：实体含敏感 / 内部字段，且与表结构耦合；独立的响应 DTO 让对外契约稳定、可控、可演进。可配合 `ClassSerializerInterceptor` + `@Exclude()` 进一步收敛序列化字段。

## 四、避免 any，善用类型推导

```typescript
// ✅ 推荐：用泛型 / 推导，类型可被编译期检查
async list(query: ListUserQueryDto): Promise<PaginatedDto<UserResponseDto>> { ... }
```

```typescript
// ❌ 不推荐：as any 抹掉类型，编译期保护全失
const data = (rawResult as any).list;  // 一旦字段改名，运行时才炸
```

**Do**：入参用请求 DTO、出参用响应 DTO、分页用泛型 `PaginatedDto<T>`；开启 `strict` 让编译器兜底。
**Don't**：用 `any` / `as any` 临时「过编译」，这会把错误推迟到运行时。

## 五、错误语义交给标准 HTTP 状态码

DTO 只描述数据结构，不承载成功 / 失败的外层标志。请求成功 `return data` 本身；失败由内置 `HttpException` 体系映射为标准 HTTP 状态码（校验失败由 `ValidationPipe` 自动抛 400），由 Exception Filter 统一处理（见 [structure-layering](./structure-layering.md) 第五节）。

```typescript
// ✅ Service / Controller 直接返回数据本身；失败抛语义化异常
return this.toResponse(user);
```
