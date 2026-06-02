# 组件与 Hooks 规范

适用 `[FE-web]` / `[FE-web/<feature>]` 下所有组件代码。核心:函数组件、Rules of Hooks、稳定 key、不可变更新、适度优化。规则全部对齐 React 官方文档(react.dev)。

## 1. 函数组件 + 显式 props 类型

```tsx
// ✅ 函数组件 + interface Props
interface UserCardProps {
  userId: string;
  name: string;
  onSelect?: (id: string) => void; // 可选事件回调,显式类型
}

export function UserCard({ userId, name, onSelect }: UserCardProps) {
  return <button onClick={() => onSelect?.(userId)}>{name}</button>;
}
```

```tsx
// ❌ 类组件 + 隐式 any props —— 新代码不写类组件
class UserCard extends React.Component<any> { /* ... */ }
```

为什么:函数组件 + Hooks 是 React 官方默认范式;显式 props 类型让调用方在编码期(而非运行期)发现错用。

## 2. Rules of Hooks:只在顶层、只在 React 函数中调用

```tsx
// ✅ 所有 Hook 在组件顶层、无条件调用
function ArticlePanel({ open }: { open: boolean }) {
  const [count, setCount] = useState(0);
  useEffect(() => { /* ... */ }, [count]);
  if (!open) return null; // 早返回放在所有 Hook 之后
  return <div>{count}</div>;
}
```

```tsx
// ❌ 条件中调用 Hook —— 破坏每次渲染的 Hook 调用顺序
function ArticlePanel({ open }: { open: boolean }) {
  if (!open) return null;
  const [count, setCount] = useState(0); // 渲染间调用顺序不一致 → 崩溃
}
```

Don't:不在 `if`/`for`/回调/`try` 中调用 Hook;不在普通函数里调用 Hook。Do:先调用全部 Hook,再做条件渲染与早返回;Hook 只在组件或自定义 Hook(`use` 前缀)内调用。这是 React 官方的硬规则,由 `eslint-plugin-react-hooks` 强制。

## 3. 依赖数组完整正确

```tsx
// ✅ 依赖如实声明;函数依赖用 useCallback 稳定
const fetchPage = useCallback(() => load(keyword), [keyword]);
useEffect(() => { fetchPage(); }, [fetchPage]);
```

```tsx
// ❌ 漏依赖 —— 闭包捕获旧 keyword,行为陈旧
useEffect(() => { load(keyword); }, []); // 缺 keyword
```

为什么:依赖数组决定 Effect/记忆值何时刷新,漏写会读到过期值,多写会无谓重跑。以官方 `react-hooks/exhaustive-deps` 规则为准,编码阶段静态判断,不靠运行验证。

## 4. state 不可变更新

```tsx
// ✅ 返回新对象/新数组,不改旧引用
setUser((prev) => ({ ...prev, name }));         // 更新对象字段
setList((prev) => [...prev, item]);             // 追加
setList((prev) => prev.filter((u) => u.id !== id)); // 删除
```

```tsx
// ❌ 直接 mutate state —— React 检测不到变化,可能不重渲染
user.name = name; setUser(user);   // 同一引用
list.push(item); setList(list);    // 同一引用
```

为什么:React 用 `Object.is` 比较引用决定是否重渲染;原地修改不换引用,可能漏渲染且破坏并发特性。官方要求把 state 当作不可变数据。

## 5. 自定义 Hook 抽取重复逻辑

跨组件复用的有状态逻辑抽到 `src/hooks/`,以 `use` 前缀命名,返回稳定结构。

```tsx
// ✅ src/hooks/useDebouncedValue.ts
export function useDebouncedValue<T>(value: T, delay = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(id); // 清理副作用
  }, [value, delay]);
  return debounced;
}
```

Do:自定义 Hook 内部仍遵守 Rules of Hooks,清理定时器/订阅。Don't:不要把不含 Hook 调用的纯函数硬包成 Hook(纯计算用普通函数即可)。

## 6. 列表 key 与受控组件

```tsx
// ✅ 稳定唯一 id 作 key;受控输入 value+onChange 配对
{users.map((u) => <UserCard key={u.id} userId={u.id} name={u.name} />)}
<input value={keyword} onChange={(e) => setKeyword(e.target.value)} />
```

```tsx
// ❌ index 当 key(增删/重排错位);受控组件缺 onChange(锁死只读)
{users.map((u, i) => <UserCard key={i} {...u} />)}
<input value={keyword} />
```

为什么:官方明确 key 应取自数据稳定身份,用下标会在插入/删除/重排时把状态错配到错误元素。

## 7. 性能优化:先测量,适度记忆

```tsx
// ✅ 仅在「传给 memo 子组件」或「计算昂贵」时稳定引用/缓存结果
const handleSelect = useCallback((id: string) => setActive(id), []);
const sorted = useMemo(() => heavySort(list), [list]);
```

为什么:render 中新建的函数/对象每次引用都变,会击穿 `React.memo` 子组件;但官方态度是先用 React DevTools Profiler 测量再优化。Don't:不要给每个变量都套 `useMemo`/`useCallback`,过度记忆只增噪声与心智负担,默认不加,有证据再加。
