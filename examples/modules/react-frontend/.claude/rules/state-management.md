# 状态管理规范

适用全局状态设计。核心理念(社区共识):**区分客户端状态与服务端状态,二者用不同手段管理。** 本文给出通用理念与一组选型示例,**不强制某个库、不设红线**;落地项目按需选型。

## 1. 客户端状态 vs 服务端状态

社区普遍把应用状态分两类,分清归属是状态管理的第一步:

| 类型 | 特征 | 例子 | 常见手段(示例) |
| --- | --- | --- | --- |
| 服务端状态 | 来自后端、可缓存、会过期、需同步 | 用户列表、文章详情、分页数据 | 数据获取库(如 TanStack Query / SWR) |
| 客户端状态 | 本地、即时、无远程源 | 登录态、侧栏开合、主题、表单草稿 | `useState` / Context / 轻量全局库(如 Zustand) |

判定法:**"刷新页面后是否需要从后端重新拉取?" 是 → 服务端状态;否 → 客户端状态。** 这是理念,不是对具体库的强制。

## 2. 服务端状态:推荐用数据获取库管理(示例:TanStack Query)

服务端状态的难点在缓存、去重、过期重取、加载/错误态,手写极易出错;社区推荐交给专门的数据获取库(TanStack Query、SWR 等任选)。

```tsx
// ✅ 远程数据交给数据获取库,组件只声明"我要什么数据"(此处以 TanStack Query 为例)
function UserListPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['users', { page: 1 }],
    queryFn: () => fetchUsers({ page: 1 }), // 来自 src/api/user.ts
  });
  if (isLoading) return <Spinner />;
  if (error) return <ErrorTip error={error} />;
  return <UserTable rows={data!.list} />;
}
```

为什么:这类库自带缓存、去重、过期重取、加载/错误态,把"数据新鲜度"从业务代码里移走。具体用哪个库不强制,理念是一致的。

## 3. 不要把服务端数据长期塞进客户端全局 store

```tsx
// ❌ 反模式:把后端列表手动灌进全局 store,自己维护"新鲜度"
const users = await fetchUsers();
useUserStore.getState().setUsers(users); // 缓存失效/竞态全得自己写
```

```tsx
// ✅ 让数据获取库持有服务端数据;跨组件共享时复用同一 queryKey 即可
const { data } = useQuery({ queryKey: ['users'], queryFn: fetchUsers });
```

为什么:服务端数据进了客户端全局 store 就脱离了获取库的缓存生命周期,易出现数据陈旧、双份真相、竞态难排查。这是社区公认的反模式,与具体库无关。

## 4. 客户端全局态:可选轻量方案(示例:Zustand 切片)

客户端全局态先考虑 `useState` + 适当提升 / Context;跨多处共享且更新频繁时再上轻量全局库。以下用 Zustand 演示按领域切片(也可用 Context + reducer,按项目选)。

```tsx
// ✅ src/store/authStore.ts —— 状态 + 修改动作显式类型(示例)
interface AuthState {
  token: string | null;
  setToken: (token: string | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  setToken: (token) => set({ token }),
  logout: () => set({ token: null }),
}));
```

Don't:不要建一个巨型 store 装下全部状态;按 `authStore` / `uiStore` 等领域分片。Do:只把真正的客户端状态放进来,服务端数据交给数据获取库。

## 5. 精确订阅,减少无谓重渲染

无论用哪种全局方案,都应只订阅用到的字段(Zustand 用 selector,Context 可拆分多个 Provider 或配 `useMemo`)。

```tsx
// ✅ 只订阅需要的字段,值变才重渲染(Zustand selector 示例)
const token = useAuthStore((s) => s.token);
```

```tsx
// ❌ 解构整个 store / 把全部状态塞进单个 Context —— 任意字段变都触发重渲染
const { token } = useAuthStore();
```

为什么:订阅得越细,重渲染范围越小。Don't:不要在 selector 里返回每次新建的对象/数组(引用恒变会持续重渲染),需要时配合浅比较(如 `useShallow`)或 `useMemo`。
