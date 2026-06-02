# 请求封装规范(api-layer)

> 适用:`src/api/**`。配合根 `CLAUDE.md` 铁律 6 使用。`api/` 是**唯一允许出现 `axios` 的目录**。

## 1. 封装单一 axios 实例

把 baseURL、超时、默认头集中在一个实例上,全应用共用;不在各处 `axios.create` 或裸用全局 `axios`。

```ts
// src/api/client.ts
import axios, { type AxiosInstance } from 'axios'

export const client: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE ?? '/api',
  timeout: 10_000,
})
```

```ts
// src/api/types.ts —— 项目通用的请求/响应类型(按后端契约定义)
export interface Page<T> {
  list: T[]
  total: number
}
```

> 后端返回结构以你项目的实际 API 契约为准,在 `types.ts` 用 TS 类型刻画即可——本规则不规定任何特定响应字段约定。

## 2. 拦截器:统一 token 注入与错误处理

```ts
// src/api/client.ts(续)
// 请求拦截:注入鉴权 token
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 响应拦截:统一错误处理(网络错误 / 鉴权失效 / 服务端错误归一为异常)
client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // 鉴权失效:清理本地凭证,交由上层引导重新登录
      localStorage.removeItem('token')
    }
    return Promise.reject(error)
  },
)
```

**为什么**:token 注入、鉴权失效处理、错误归一只写一次,集中演进。具体如何从响应体取业务数据,由各 api 函数按后端契约处理,不在此处假定任何统一字段名。

- don't:在拦截器里写 UI 弹窗(`alert` / 组件库 message 等);拦截器只做技术性归一,提示交给调用方。

## 3. 请求 / 响应 TS 类型化的 api 函数

✅ 正确(入参、出参都带类型;组件按函数名表达「要什么数据」):

```ts
// src/api/user.ts
import { client } from './client'
import type { User } from '@/types/user'
import type { Page } from './types'

export interface UserQuery {
  keyword?: string
  page: number
  size: number
}

export async function fetchCurrentUser(): Promise<User> {
  const res = await client.get<User>('/user/me')
  return res.data
}

export async function fetchUserPage(query: UserQuery): Promise<Page<User>> {
  const res = await client.get<Page<User>>('/user', { params: query })
  return res.data
}
```

`client.get<User>` 的泛型标注期望的数据类型,调用方拿到的是带类型的领域对象,而非裸 `any`。

## 4. 组件 / store 只调 api 函数

✅ 正确:

```ts
import { fetchUserPage } from '@/api/user'
const page = await fetchUserPage({ page: 1, size: 20 })
```

❌ 错误(组件里直连 axios):

```vue
<script setup lang="ts">
import axios from 'axios'
const res = await axios.get('/api/user')    // 违反铁律 6:绕过拦截器、无类型、无统一错误处理
</script>
```

**为什么**:把请求收口到 `api/`,baseURL / token / 错误处理可统一演进;组件只表达「我要什么数据」,不关心「怎么取」。

- do:新增接口 → 在 `src/api/<domain>.ts` 加一个带类型的函数。
- don't:在组件、composable、store 里 `import axios`。
- don't:在 api 函数里写 UI 弹窗;错误向上 `reject`,由调用方决定如何提示。

## 5. 编码期不发请求

编码阶段**只写 api 函数与类型,不实际调用、不联调**。接口能否通、响应结构是否吻合,留到验收阶段由用户手动验证(铁律:编码与运行时验证分离)。
