> 本文件在 AI 访问本模块目录下任意文件时自动加载;全局 SDD 协议/提交规范/安全红线见根目录 `.claude/CLAUDE.md`;详细规范按需从 `rules/` 加载。

> **适配说明（Flutter 纯客户端裁剪点）**
> 本框架部分能力是后端 / Web 导向的,对 Flutter 客户端**不适用或需替换**,务必注意:
> - **不适用**:后端 Skill(`db-query` / `snowflake-id` / `bcrypt-hash`）、DDL / 种子数据 / `test-data` SQL 等约束——纯客户端**不直连数据库、不建表、不写 SQL**,所有数据经后端 HTTP 接口获取。
> - **替换**:`api-test` Skill 面向 HTTP 后端服务;客户端的「接口联通」验证**不在编码阶段发请求**,改由用户在真机 / 模拟器上手动走查。
> - **替换**:测试体系走 Flutter 自己的 **widget test / integration test**,而非后端单测 + SQL 断言;但仍遵循「编码阶段不跑、验收阶段由用户手动执行」。
> - **仍然适用(不可裁剪)**:规格先行、人工门控、多 Agent 协同、**编码与运行时验证分离**、源文档对齐、提交规范、按业务方向横切拆 Task。
>
> 客户端任务统一打标签:`[APP]`(整体)/ `[APP/<feature>]`(按业务方向,如 `[APP/user]`、`[APP/article]`)。

---

## 编码与运行时验证分离(本模块第一原则）

- 编码阶段:**不** `flutter run`、**不**编译、**不**发任何网络请求、**不**连真机 / 模拟器。
- 只产出可静态自检的代码(import 正确、引用真实存在、模型字段与接口契约一致)。
- 运行时验证(启动 App、点界面、看接口、跑 widget / integration test)一律延后到**验收阶段,由用户手动执行**。

---

## 一、技术栈

| 类别 | 选型 | 说明 |
| --- | --- | --- |
| SDK / 语言 | Flutter / Dart | 跟随当前稳定版 |
| Lint | **`flutter_lints`**(Flutter 官方推荐 lint set) | `analysis_options.yaml` 中 `include: package:flutter_lints/flutter.yaml` |
| 状态管理 | **选型示例**:Riverpod 或 Bloc,二选一,全模块统一 | 见 `rules/state-management.md`;**作为示例,非唯一正确** |
| HTTP | Dio + 拦截器 | 见 `rules/api-data.md` |
| 路由 | go_router(或同类声明式路由) | — |
| 不可变模型 | freezed + json_serializable | 见 `rules/api-data.md` |
| 代码生成 | build_runner | 改注解后由用户跑 |
| 国际化 | flutter_localizations + intl(`flutter gen-l10n`) | 用户可见文案一律走 l10n |

> **状态管理说明**:Riverpod / Bloc / Provider 都是社区主流方案,本模块只要求「**选定一种并全模块保持一致**」,不把某一种钉成铁律。下文规则文件以一种方案给出示例,实际接入按团队选型替换。

---

## 二、项目结构(按 feature 横切的常见组织)

```
lib/
├── main.dart                 # 入口,装配状态管理根 + App
├── app.dart                  # MaterialApp.router + 主题 + l10n 装配
├── router/
│   └── app_router.dart       # 声明式路由表
├── features/                 # 按业务方向横切(对应 [APP/<feature>])
│   ├── user/
│   │   ├── presentation/     # 页面 + 该 feature 私有 widget
│   │   ├── state/            # 该 feature 的状态层(notifier / bloc / controller)
│   │   ├── data/             # repository + 该 feature 的 data source
│   │   └── models/           # freezed 模型
│   └── article/
│       └── ...               # 同上结构
├── widgets/                  # 跨 feature 复用的通用展示组件(无业务)
├── services/                 # 全局基础设施:Dio 封装、拦截器、token 存储
│   └── api/
│       └── dio_client.dart
├── models/                   # 跨 feature 共享模型(如分页包装)
└── l10n/                     # arb 文件 + 生成的本地化代码
```

约定:`features/<feature>/` 内部自治;跨 feature 复用才上提到 `widgets/` / `models/` / `services/`。

---

## 三、铁律(Effective Dart + Flutter 官方 lint)

| # | 铁律 | 要点 |
| --- | --- | --- |
| 1 | 启用官方 lint set | `analysis_options.yaml` 引入 **`flutter_lints`**;CI / 提交前以 `dart analyze` 零告警为准 |
| 2 | 优先 `const` 构造器 | 常量子树用 `const`(官方 `prefer_const_constructors`),减少重建 |
| 3 | 优先 `StatelessWidget` | 无本地状态用无状态组件;仅本地 UI 态(动画 / controller / 焦点)才 `StatefulWidget` |
| 4 | 释放资源 | `dispose()` 中释放 controller / stream / animation(官方);状态库内资源用其生命周期钩子清理 |
| 5 | `BuildContext` 跨 async 安全 | 跨 async gap 用 `context` 前检查 `if (!context.mounted) return;`(官方 `use_build_context_synchronously`) |
| 6 | 命名遵循 Effective Dart | 类型 `UpperCamelCase`、成员 / 变量 `lowerCamelCase`、文件 `snake_case` |
| 7 | 优先不可变 | 字段尽量 `final` / `const`;数据模型用 freezed;避免超长 `build`,及时拆组件 |
| 8 | 文案走国际化 | 用户可见文案一律经 intl / `AppLocalizations`,禁止硬编码字符串 |

---

## 四、规则文件索引

| 规则文件 | 何时加载 | 覆盖内容 |
| --- | --- | --- |
| `rules/widget-structure.md` | 写 / 改 Widget、页面、布局时 | Stateless/Stateful 选择、抽组件而非 `_buildXxx`、const、避免深嵌套、BuildContext 跨 async 安全 |
| `rules/state-management.md` | 写 / 改 状态层时 | 所选方案(示例)的组织、UI 与业务分离、资源释放 |
| `rules/api-data.md` | 写 / 改 接口、模型、数据层时 | Dio 封装(拦截器 / 错误 / token)、freezed + json_serializable 反序列化、Repository 模式、UI 不直接调 Dio |
| `rules/platform-testing.md` | 涉及测试、验证、提交前自检时 | **裁剪点重申**、widget/integration test、静态自检清单 |
