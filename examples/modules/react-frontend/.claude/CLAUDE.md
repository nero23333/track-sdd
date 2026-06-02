> 本文件在 AI 访问本模块目录下任意文件时自动加载;全局 SDD 协议/提交规范/安全红线见根目录 `.claude/CLAUDE.md`;详细规范按需从 `rules/` 加载。

本模块是一个 React 前端子模块示例(`web` 应用),演示一个前端子模块如何编写自己的 `.claude/CLAUDE.md` + `rules/*.md`。任务标签使用 `[FE-web]`(整应用级)或 `[FE-web/<feature>]`(特性级,如 `[FE-web/article]`)。

本模块的铁律全部对齐 **React 官方文档(react.dev,含 Rules of Hooks)+ 社区约定俗成**,不掺入任何项目私有约定;选型类内容(状态库、样式方案、HTTP 库)一律以**示例**呈现,落地项目可自行替换。

## 一、技术栈

> 下表为本示例的一组**演示选型**,非强制清单;真正的硬约束只有"函数组件 + Hooks + TypeScript"。落地项目可替换状态库、样式方案、UI 库、HTTP 库等。

| 类别 | 本示例选型 | 说明 |
| --- | --- | --- |
| 语言 | TypeScript | `strict` 全开,组件 props 显式类型,避免隐式 `any` |
| 框架 | React 18 | 仅函数组件 + Hooks(官方;新代码不写类组件) |
| 构建 | Vite | 开发/构建工具,编码阶段不启动 dev server |
| 服务端状态 | TanStack Query(示例) | 远程数据获取/缓存的一种主流选型,见 `state-management.md` |
| 客户端状态 | Zustand / Context(示例) | 客户端全局态的可选方案,非强制,见 `state-management.md` |
| 路由 | React Router(示例) | 数据路由 |
| HTTP | axios 或 fetch(任选) | 统一封装在 `src/api/`,组件不直接调用 |
| 样式 | CSS Modules / Tailwind / styled(任选其一) | 见 `style-testing.md`,本示例以 CSS Modules 演示 |
| 测试 | Vitest + Testing Library(示例) | 编码阶段只写不跑,见 `style-testing.md` |

## 二、项目结构

```text
src/
  pages/            # 路由级页面组件(UserListPage、ArticleDetailPage…)
  components/       # 可复用展示组件(无业务请求)
  hooks/            # 自定义 Hooks(useXxx,可跨页面复用)
  store/            # 客户端全局状态(示例用 Zustand 切片;也可用 Context)
  api/              # HTTP 封装:请求实例 + 各资源请求函数 + 请求/响应类型
    http.ts         # 请求实例、拦截器、错误归一化、token 注入
    user.ts         # 用户资源请求函数 + 类型
    article.ts
  router/           # 路由表与守卫
  types/            # 跨层共享的领域类型
  styles/           # 全局样式、主题变量
  App.tsx
  main.tsx          # 应用入口
```

## 三、铁律

> 以下规则均来自 React 官方文档与社区共识,任何 React 开发者都应认同。

| # | 规则 | 说明 |
| --- | --- | --- |
| 1 | 新代码只用函数组件 + Hooks,不写类组件 | 官方默认范式;生命周期用 `useEffect` 等表达 |
| 2 | 遵守 Rules of Hooks | 只在顶层调用 Hook(不在条件/循环/嵌套函数中);只在 React 函数组件或自定义 Hook 中调用 |
| 3 | `useEffect`/`useMemo`/`useCallback` 依赖数组完整正确 | 如实声明所有外部依赖,配 `eslint-plugin-react-hooks` 强制 |
| 4 | state 不可变更新,不直接 mutate | 用 `setState(next)` 返回新对象/数组,不改旧引用 |
| 5 | 列表渲染必须用稳定唯一的 `key` | 用数据自身 id;禁止用数组下标当 key |
| 6 | 所有 props 显式 TS 类型 | 用 `interface XxxProps`;事件/children 类型取自 `react` |
| 7 | 受控组件 `value`+`onChange` 配对,状态适当提升 | 共享状态提升到最近公共父组件;受控输入不可缺 `onChange` |
| 8 | 重复逻辑抽自定义 Hook;性能优化先测量 | `use` 前缀复用有状态逻辑;`useMemo`/`useCallback` 适度用,不滥用 |

> 编码与运行时验证分离:编码阶段不编译、不启动 dev server、不发任何真实请求、不跑测试。运行时验证(`npm run dev` / `vitest`)延后到验收阶段由用户手动执行。

## 四、规则文件索引

| 规则文件 | 何时加载 |
| --- | --- |
| `rules/component-hooks.md` | 编写/重构组件、自定义 Hook、处理依赖数组、列表与重渲染时 |
| `rules/state-management.md` | 设计状态、区分服务端/客户端状态、选型全局状态方案时 |
| `rules/api-layer.md` | 新增/修改请求、定义请求/响应类型、处理 token 与错误时 |
| `rules/style-testing.md` | 写样式、做静态自检、规划测试时 |
