# 规则：数据库与数据（db-data）

> 加载时机：涉及数据库读写、表结构、迁移、事务、测试数据时。
> 依据：Prisma / TypeORM 的标准做法（schema 由 migration 管理）+ 12-factor 配置外置。本示例以 Prisma 为准；若选 TypeORM，规则等价，二选一保持一致。

## 一、ORM schema 是单一真源

```prisma
// prisma/schema.prisma —— 改表结构先改这里，再生成 migration
model User {
  id           String    @id @default(cuid())
  email        String    @unique
  username     String
  passwordHash String
  articles     Article[]
  createdAt    DateTime  @default(now())
}

model Article {
  id        String   @id @default(cuid())
  title     String
  authorId  String
  author    User     @relation(fields: [authorId], references: [id])
  createdAt DateTime @default(now())

  @@index([authorId]) // 外键列建索引，规避后续 N+1 / 全表扫
}
```

## 二、表结构变更：通过 migration 管理

ORM 的 migration 文件是表结构的版本历史，团队据此重建一致的库；推荐每次结构变更都生成对应 migration。

```bash
# ✅ 推荐：改 schema 后生成 migration（命令在验收阶段执行，编码阶段只产出文件）
prisma migrate dev --name add_article_index
# TypeORM 等价：typeorm migration:generate / migration:run
```

```sql
-- ❌ 不推荐：直接在数据库客户端手敲 DDL，迁移历史与库结构脱节
ALTER TABLE "Article" ADD COLUMN "summary" TEXT;  -- 他人 pull 后库结构对不上
```

**Do**：每次结构变更 = 改 schema + 新增一个 migration 文件。
**Don't**：手改库、手改已提交的历史 migration、或追加裸 `ALTER` 脚本绕过迁移链。

## 三、事务：多写操作放进一个事务

```typescript
// ✅ 推荐：注册用户 + 建默认账户，原子提交
await this.prisma.$transaction(async (tx) => {
  const user = await tx.user.create({ data: { email, username, passwordHash } });
  await tx.account.create({ data: { userId: user.id, balance: 0 } });
  return user;
});
```

```typescript
// ❌ 不推荐：两条独立写，中途失败留下半截脏数据
const user = await this.prisma.user.create({ ... });
await this.prisma.account.create({ data: { userId: user.id } }); // 这步失败，user 已落库
```

## 四、异步：统一 async/await，不留 floating promise

```typescript
// ❌ 不推荐：悬空 Promise，异常被吞、顺序不可控
this.prisma.user.update({ where: { id }, data: { lastLogin: new Date() } });
return dto; // update 尚未完成就返回

// ✅ 推荐：await 等待完成（如确为 fire-and-forget，需显式 .catch 处理 rejection）
await this.prisma.user.update({ where: { id }, data: { lastLogin: new Date() } });
return dto;
```

**为什么**：未处理的 Promise rejection 会逃逸出当前调用栈，难以定位且可能导致进程级告警；统一 `await` 让控制流与异常路径都可追踪。

## 五、规避 N+1

```typescript
// ❌ 不推荐：先查列表，再循环逐条查作者 —— 1 + N 次查询
const articles = await this.prisma.article.findMany();
for (const a of articles) {
  a.author = await this.prisma.user.findUnique({ where: { id: a.authorId } });
}

// ✅ 推荐：用 include 一次性带出关联（TypeORM 用 relations / leftJoinAndSelect）
const articles = await this.prisma.article.findMany({
  include: { author: { select: { id: true, username: true } } },
});
```

**为什么**：循环内查询会随数据量线性放大查询次数；关联预取 / 批量 `in` 一次取回。

## 六、配置走环境变量（12-factor）

```typescript
// ✅ 推荐：连接串 / 密钥从环境变量经 @nestjs/config 的 ConfigService 读取
const url = this.configService.getOrThrow<string>('DATABASE_URL');
```

```typescript
// ❌ 不推荐：硬编码连接串 / 密钥
const url = 'postgresql://app:P@ssw0rd@10.0.0.5:5432/prod';
```

`.env` 不提交到仓库；提供 `.env.example` 占位说明所需变量。

## 七、测试数据脚本：独立、固定 ID、可重复执行

```typescript
// prisma/seed.ts —— 开头先清理，保证可重复跑；ID 固定便于断言
async function main() {
  await prisma.article.deleteMany({ where: { id: { startsWith: 'seed_' } } });
  await prisma.user.deleteMany({ where: { id: { startsWith: 'seed_' } } });

  await prisma.user.create({
    data: { id: 'seed_user_9001', email: 'alice@example.com', username: 'alice', passwordHash: '<bcrypt>' },
  });
}
```

**Do**：测试数据写独立 seed / `test-data-<name>` 脚本，固定 ID（建议 9001+）、外键闭环、开头带清理段，确保可重复执行。
**Don't**：把测试数据混进业务种子文件，或写成只能跑一次的脚本。
