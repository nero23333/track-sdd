# API 封装层规范

适用 `src/api/`。核心(社区通用做法):**组件不直接发请求;所有 HTTP 经统一实例 + 拦截/错误处理 + token 注入,请求函数带请求/响应 TS 类型。** 用 axios 还是封装 `fetch` 由项目选,本文以 axios 演示。

## 1. 统一请求实例 + 拦截器

```ts
// ✅ src/api/http.ts —— 单实例,统一 baseURL / token / 错误处理
import axios, { AxiosError } from 'axios';
import { useAuthStore } from '@/store/authStore';

export const http = axios.create({ baseURL: '/api', timeout: 10_000 });

// 请求拦截:注入 token
http.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// 响应拦截:归一化错误。如何从响应体取业务数据,取决于后端约定,在此集中处理
http.interceptors.response.use(
  (res) => res.data,
  (err: AxiosError) => Promise.reject(ApiError.from(err)),
);
```

为什么:token 注入、错误归一化、与后端响应结构对接集中在一处,业务层只关心数据;改鉴权或对接结构变化时只动这一个文件。后端用何种响应结构属于各项目自身约定,封装层吸收差异即可,本规范不规定具体字段。

## 2. 统一错误类型

```ts
// ✅ src/api/http.ts —— 自定义错误,业务层 catch 时拿到结构化信息
export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
  static from(err: AxiosError): ApiError {
    return new ApiError(err.response?.status ?? -1, err.message);
  }
}
```

为什么:把网络错误、超时、后端错误归一成同一种错误类型,组件/数据获取库只需处理一种异常形态。

## 3. 请求函数带请求/响应 TS 类型

```ts
// ✅ src/api/user.ts —— 每个资源一个文件,函数 + 类型同处
export interface User {
  id: string;
  name: string;
  email: string;
}
export interface FetchUsersParams {
  page: number;
  keyword?: string;
}
export interface PageResult<T> {
  list: T[];
  total: number;
}

// 显式标注返回类型,调用方在编码期获得类型保护
export function fetchUsers(params: FetchUsersParams): Promise<PageResult<User>> {
  return http.get('/users', { params });
}

export function fetchUser(id: string): Promise<User> {
  return http.get(`/users/${id}`);
}
```

Do:请求参数与响应数据都标 TS 类型;按资源分文件(user / article …)。Don't:不要返回 `any`,让类型断层蔓延到组件。

## 4. 组件不直接发请求

```tsx
// ❌ 页面里裸调 axios/fetch:无 token、无错误归一、无类型、无法复用
const res = await axios.get('/api/users'); // 禁止
```

```tsx
// ✅ 组件经数据获取库调用 api 层封装函数(服务端状态见 state-management.md)
const { data } = useQuery({ queryKey: ['users', params], queryFn: () => fetchUsers(params) });
```

为什么:裸请求绕过拦截器,token、错误归一、类型全失,且无法被缓存与复用。所有请求收口到 `src/api/`。

## 5. token 与鉴权失效

Do:token 由 `authStore` 单一持有,请求拦截器统一读取注入;`401` 等鉴权失效在响应拦截里统一处理(如触发 `logout()` 并跳登录)。Don't:不要在各组件里手拼 `Authorization` 头,不要把 token 散落多处。

> 编码阶段只定义请求函数与类型、不发任何真实请求;联调延后到验收阶段由用户手动执行。
