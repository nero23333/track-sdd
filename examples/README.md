# examples/ —— 各技术栈「子模块 `.claude` 规则集」示例

这里是**给人参考**的样板：接入本 SDD 框架后，你项目里每个子模块都应该有自己的 `.claude/CLAUDE.md`（精简版铁律 + 规则索引）和 `.claude/rules/*.md`（按需加载的细则）。本目录给出 5 种常见技术栈的写法示例，照着改成你自己模块的规范即可。

> 这与 `.spec/examples/` 不同：
> - **`.spec/examples/`** = 规格文档（vision/product/technical/tasks…）的格式示例，Coordinator 运行时会读它来对齐结构。
> - **`examples/modules/`（本目录）** = 子模块编码规范的示例，给人在接入新项目时照着写。**框架运行不依赖本目录**，接入后可删除。

## 目录

| 模块示例 | 角色 | 技术栈要点 | 任务标签 |
|---------|------|-----------|---------|
| [`java-spring-backend`](modules/java-spring-backend/) | 后端 | Spring Boot 3 + JPA/Hibernate（或 MyBatis） | `[BE]` / `[BE/<sub>]` |
| [`nodejs-backend`](modules/nodejs-backend/) | 后端 | NestJS + TypeScript + Prisma | `[BE]` / `[BE/<sub>]` |
| [`vue-frontend`](modules/vue-frontend/) | 前端 | Vue 3 + `<script setup>` + Pinia | `[FE-<app>]` |
| [`react-frontend`](modules/react-frontend/) | 前端 | React 18 + Zustand + TanStack Query | `[FE-<app>]` |
| [`flutter-client`](modules/flutter-client/) | 移动/桌面客户端 | Flutter 3 + Dart + Riverpod | `[APP]` / `[APP/<feature>]` |

## 每个示例的共同结构

```
<stack>/.claude/
├── CLAUDE.md          # 顶部「自动加载」声明 + 技术栈 + 项目结构 + 铁律表 + 规则索引
└── rules/*.md         # 各按需加载的主题规则，含 ✅/❌ 代码对照 + 「为什么」 + Do/Don't
```

它们都贯彻**框架级**约定：**编码与运行时验证分离**、**按需加载规则**、统一的任务标签。而各模块内的具体**编码铁律取自对应语言的官方风格指南 / 社区约定俗成实践**（如 Vue Style Guide、React Rules of Hooks、Effective Dart、Spring / NestJS 官方推荐），不是某个团队的私有规范——接入你自己的项目时，按你团队的实际规范替换即可。

## 关于纯客户端（Flutter）的裁剪点

本框架部分能力是后端 / Web 导向的。`flutter-client` 示例在其 `CLAUDE.md` 顶部专门用「适配说明」块标注了对纯客户端**不适用 / 需替换**的部分（后端 Skill、DDL/SQL 约束、`api-test`），以及**仍然适用**的部分（规格先行、人工门控、编码与运行时验证分离、源文档对齐等）。接入任何不直连数据库的客户端模块时可参考这种裁剪方式。

## 想用别的技术栈？

Go / Python / .NET 等后端与 `nodejs-backend` / `java-spring-backend` 同构（后端角色：分层、DTO 校验、迁移、统一响应、编码与验证分离），照着改技术栈与规则即可。欢迎 PR 补充新示例（见根目录 [CONTRIBUTING.md](../CONTRIBUTING.md)）。
