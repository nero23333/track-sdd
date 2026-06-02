> 本文件在 AI 访问本模块目录下任意文件时自动加载;全局 SDD 协议/提交规范/安全红线见根目录 `.claude/CLAUDE.md`;详细规范按需从 `rules/` 加载。

本模块是 SDD 多 Agent 框架下的**前端子模块示例**(`vue-frontend`),向使用者展示一个 Vue 3 前端应用如何编写自己的 `.claude` 规则集。本规则集的约定一律遵循 **Vue 官方风格指南(Vue Style Guide)与官方当前推荐**,不掺入任何团队私有习惯。任务标签统一使用 `[FE-<app>]` / `[FE-<app>/<feature>]`,例如 `[FE-portal]`(整个 portal 应用)、`[FE-portal/user]`(portal 的 user 功能)。

> **编码与运行时验证分离(铁律)**:编码阶段**只写代码**——不执行 `npm run dev` / `vite build`,不启动 dev server,不发任何真实请求,不连接后端。所有运行时验证(页面渲染、接口联调、构建产物)一律**延后到验收阶段由用户手动执行**。AI 在编码阶段对正确性的保证来自类型系统与本规则集,而非运行结果。

## 一、技术栈

| 类别 | 选型 | 代表版本 |
| --- | --- | --- |
| 框架 | Vue 3(Composition API + `<script setup>`) | `^3.4` |
| 语言 | TypeScript | `^5.4` |
| 构建 | Vite | `^5.2` |
| 状态管理 | Pinia(Vue 官方推荐) | `^2.1` |
| 路由 | Vue Router | `^4.3` |
| HTTP | axios | `^1.6` |
| 国际化 | vue-i18n | `^9.13` |
| 校验 | vue-tsc(类型检查,验收期执行) | `^2.0` |

> 选型依据:Composition API + `<script setup>` + TypeScript、Pinia 均为 Vue 官方文档当前明确推荐的默认方案。

## 二、项目结构

```text
src/
├── views/              # 路由级页面组件(按 app/feature 组织)
│   ├── user/           # [FE-portal/user]
│   └── article/        # [FE-portal/article]
├── components/         # 可复用展示组件(无业务副作用)
│   └── common/         # 跨 feature 通用组件
├── stores/             # Pinia store(setup store 风格)
│   ├── user.ts
│   └── article.ts
├── api/                # 后端请求封装层(唯一允许碰 axios 的地方)
│   ├── client.ts       # axios 实例 + 拦截器
│   ├── types.ts        # 分页等通用请求/响应类型
│   └── user.ts         # 按领域拆分的请求函数
├── router/             # 路由表(懒加载)
│   └── index.ts
├── composables/        # 组合式函数(useXxx,逻辑复用)
├── locales/            # i18n 文案
│   ├── index.ts
│   ├── zh-CN.ts
│   └── en-US.ts
├── assets/             # 静态资源 / 全局样式 / 设计变量
│   └── styles/
│       └── variables.scss
├── types/              # 跨模块共享 TS 类型(领域模型)
└── main.ts             # 应用入口(挂载 Pinia / Router / i18n)
```

## 三、铁律(均出自 Vue 官方 Style Guide / 官方推荐)

| # | 规则 | 说明 |
| --- | --- | --- |
| 1 | 组件名**多词** + PascalCase | 组件名至少两个单词(根组件 `App` 等内置名除外),避免与现有/未来 HTML 元素冲突;SFC 文件名用 PascalCase。(Style Guide Essential) |
| 2 | 统一 `<script setup lang="ts">` + Composition API | Vue 官方当前推荐方案;不使用 Options API,不使用无 `lang="ts"` 的 setup。 |
| 3 | props **详细定义并带类型** | 用 `defineProps<T>()` 泛型声明,至少标注类型;`emits` **必须显式声明**,事件名用 kebab-case。(Style Guide Essential/Strongly Recommended) |
| 4 | `v-for` 必须配 `key`;`v-if` 与 `v-for` 不同元素 | 列表绑定稳定唯一 `key`;**禁止把 `v-if` 与 `v-for` 写在同一元素上**。(Style Guide Essential) |
| 5 | 状态管理走 **Pinia** | 跨组件共享状态进 store(setup store 风格);禁止用模块级全局变量 / `window` 挂载充当状态。(Vue 官方推荐) |
| 6 | 所有后端请求走 `api/` 封装层 | 组件 / store 只调用 `api/` 导出的函数;严禁在组件里直接 `fetch` / `axios`。 |
| 7 | 组件样式用 **`scoped`**(或 CSS Modules) | 避免全局污染;全局样式只允许在 `assets/styles` 集中声明。(Style Guide) |
| 8 | 模板避免复杂表达式 | 复杂逻辑抽 `computed` / 方法;SFC 元素顺序统一为 `<script>` → `<template>` → `<style>`;文案走 i18n,禁止硬编码字面量。(Style Guide) |

## 四、规则文件索引

| 规则文件 | 何时加载 | 覆盖内容 |
| --- | --- | --- |
| `rules/component.md` | 编写 / 修改 `.vue` 组件时 | 组件名多词、`<script setup>` 规范、props/emits 类型化与显式声明、组件拆分、`v-for` key 与 `v-if`/`v-for` 分离、computed 替代模板逻辑 |
| `rules/store-pinia.md` | 编写 / 修改 `stores/*.ts` 时 | setup store 定义、state/getter/action 职责、共享边界、临时 UI 状态不入全局 |
| `rules/api-layer.md` | 编写 / 修改 `api/*.ts` 或涉及请求时 | axios 实例 + 拦截器 + 统一错误处理、token 注入、请求/响应类型、组件只调 api 函数 |
| `rules/style-i18n.md` | 编写样式或文案时 | scoped 样式、设计变量与命名、i18n key 组织、占位符与复数 |
