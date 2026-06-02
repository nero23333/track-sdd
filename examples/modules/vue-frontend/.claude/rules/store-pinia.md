# 状态管理规范(store-pinia)

> 适用:`src/stores/**`。配合根 `CLAUDE.md` 铁律 5 使用。Pinia 是 Vue 官方推荐的状态管理库,本项目统一采用 **setup store** 风格。

## 1. setup store 定义

✅ 正确(`ref` = state、`computed` = getter、函数 = action):

```ts
// src/stores/user.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { fetchCurrentUser } from '@/api/user'
import type { User } from '@/types/user'

export const useUserStore = defineStore('user', () => {
  // state
  const current = ref<User | null>(null)

  // getter
  const isLoggedIn = computed(() => current.value !== null)
  const displayName = computed(() => current.value?.name ?? '')

  // action
  async function loadCurrent(): Promise<void> {
    current.value = await fetchCurrentUser()
  }
  function reset(): void {
    current.value = null
  }

  return { current, isLoggedIn, displayName, loadCurrent, reset }
})
```

❌ 错误(action 里直接写 axios,绕过 api 层):

```ts
async function loadCurrent() {
  const res = await axios.get('/user/me')   // 违反铁律 6
  current.value = res.data
}
```

**为什么**:store 负责「状态怎么存、怎么算、怎么改」,不负责「请求怎么发」。请求细节(baseURL、拦截器、错误处理)归 `api/` 层,见 `rules/api-layer.md`。setup store 用组合式 API 表达三类成员,类型推导自然、与组件写法一致。

> 命名约定:store 定义函数统一以 `useXxxStore` 命名,`defineStore` 的 id 唯一。

## 2. 三类成员职责

| 成员 | 用途 | 约束 |
| --- | --- | --- |
| state(`ref`) | 共享数据源 | 只在本 store 的 action 内变更 |
| getter(`computed`) | 派生只读数据 | 纯函数、无副作用、不发请求 |
| action(`function`) | 改 state / 调 api | 异步统一 `async`,错误向上抛或在此兜底 |

- do:组件通过 getter 读、调 action 写。
- don't:在组件里直接 `store.current = xxx` 修改(可改但破坏「变更收口」,难追踪)。

## 3. 跨组件共享与持久化

- 真正跨页面、跨组件的状态(当前用户、权限、主题)才进 store。
- 需要刷新后保留的(token、语言偏好)用持久化插件或显式读写 `localStorage`,在 action 内封装:

```ts
function setLocale(lang: string): void {
  locale.value = lang
  localStorage.setItem('locale', lang)
}
```

## 4. 不要把临时 UI 状态塞进全局 store

✅ 正确(对话框开关用组件内 `ref`):

```vue
<script setup lang="ts">
const dialogVisible = ref(false)   // 局部、随组件销毁
</script>
```

❌ 错误(把弹窗开关、hover、输入草稿放进全局 store):

```ts
const userDialogVisible = ref(false)   // 仅一个组件用,却放进 useUserStore
```

**为什么**:全局 store 是「应用级共享状态」。把局部 UI 状态塞进去会造成命名爆炸、组件间隐式耦合、内存常驻。判据:**该状态是否需要被另一个组件读取?** 否,则留在组件内。
