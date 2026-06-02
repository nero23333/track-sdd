# 样式与测试规范

适用 `src/styles/` 与各组件样式、以及测试文件。核心:**样式方案任选其一并保持一致;编码阶段只做静态自检,运行时验证延后到验收手动执行。**

## 1. 样式方案:任选其一(本示例以 CSS Modules 演示)

主流方案各有取舍,项目选定一种并全局一致即可,不强制:

| 方案 | 特点 | 适用 |
| --- | --- | --- |
| CSS Modules | 类名自动局部作用域,贴近原生 CSS | 想用原生 CSS 又要隔离 |
| Tailwind CSS | 原子类,样式写在 JSX,约束设计令牌 | 快速搭建、统一设计系统 |
| styled / CSS-in-JS | 样式与组件同处,可用 props 动态化 | 强动态样式、组件库 |

```tsx
// ✅ 本示例用 CSS Modules:UserCard.module.css + camelCase 引用
import styles from './UserCard.module.css';

export function UserCard({ name }: { name: string }) {
  return <div className={styles.card}>{name}</div>;
}
```

```tsx
// ❌ 大量内联硬编码样式 + 魔法色值 —— 不可复用、无主题、难维护
<div style={{ padding: 12, border: '1px solid #1677ff' }}>{name}</div>
```

为什么:无论选哪种方案,都应避免散落的内联魔法值;主题色走集中的 CSS 变量(`src/styles/`)或设计令牌,改主题不改组件。

## 2. 命名与组织约定

| 对象 | 规则 | 示例 |
| --- | --- | --- |
| 样式文件 | 与组件同目录、同名 | `UserCard.module.css` |
| 类名 | 语义化而非表现化 | `.card` / `.cardActive`(非 `.blueBox`) |
| 主题变量 | 集中于 `styles/`,统一前缀 | `var(--color-primary)` |

Do:文案中文、类名/标识符英文、注释中文;类名写语义不写颜色/尺寸。Don't:同一项目里混用多套样式方案。

## 3. 编码阶段静态自检(不运行)

编码完成后,编码阶段只做**静态**检查,不启动 dev server、不跑测试、不发请求:

- [ ] TypeScript 类型自洽:props / 请求响应 / 状态均有显式类型,无隐式 `any`。
- [ ] Rules of Hooks:顶层调用、依赖数组完整(对照 `component-hooks.md`)。
- [ ] state 不可变更新,无直接 mutate。
- [ ] 状态分层:服务端数据交给数据获取库、客户端态用本地/全局方案(对照 `state-management.md`)。
- [ ] 请求统一走 `src/api/`,组件无裸 `axios`/`fetch`。
- [ ] 列表 key 稳定唯一(非下标)、受控组件 `value`+`onChange` 配对。

> 静态自检靠阅读与类型推断完成,不依赖编译/运行结果。

## 4. 测试:编码阶段只写不跑

测试用 Testing Library(运行器如 Vitest / Jest 由项目选),放在 `*.test.tsx`,与被测组件同目录或 `__tests__/`。

```tsx
// ✅ UserCard.test.tsx —— 测用户可见行为而非实现细节;编码阶段只编写
import { render, screen } from '@testing-library/react';
import { UserCard } from './UserCard';

test('展示用户名', () => {
  render(<UserCard userId="1" name="Ada" />);
  expect(screen.getByText('Ada')).toBeInTheDocument();
});
```

Do:测试用户可见行为(文本、交互),mock `src/api/` 函数而非真实网络。Don't:不要在编码阶段执行测试或 `npm run dev`。

> 运行时验证(`npm run dev`、`vitest run` / `jest`、真实联调)统一延后到验收阶段,由用户手动执行;编码阶段交付"可运行的代码 + 已写好的测试",不交付运行结果。
