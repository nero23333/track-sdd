# 组件规范(component)

> 适用:`src/views/**`、`src/components/**` 下的 `.vue` 文件。配合根 `CLAUDE.md` 铁律 1/2/3/4/8 使用。规则均源自 Vue 官方 Style Guide 与官方推荐。

## 1. 组件名多词 + PascalCase(Style Guide Essential)

✅ 正确(至少两个单词,PascalCase 文件名与注册名):

```text
src/components/UserCard.vue
src/views/article/ArticleList.vue
```

```vue
<template>
  <UserCard :user="user" />
</template>
```

❌ 错误(单词组件名,易与现有 / 未来 HTML 元素冲突):

```text
src/components/Card.vue   <!-- Item / Header / Table 同理 -->
```

**为什么**:所有 HTML 元素名都是单词。组件名用多词可保证永远不会和当前或未来的标准 HTML 标签撞名(根组件 `App` 与 Vue 内置组件除外)。

## 2. 统一 `<script setup lang="ts">`(Vue 官方当前推荐)

✅ 正确:

```vue
<script setup lang="ts">
import { ref, computed } from 'vue'

const count = ref(0)
const doubled = computed(() => count.value * 2)
</script>
```

❌ 错误(Options API / 无 `lang="ts"`):

```vue
<script>
export default { data() { return { count: 0 } } }
</script>
```

**为什么**:`<script setup>` 是 Vue 官方推荐的默认写法,编译期推导类型、零样板;混用 Options API 会割裂心智模型,也削弱类型推导。

## 3. props / emits 必须显式声明并类型化(Style Guide)

✅ 正确(基于类型的 props 声明 + 默认值;emits 显式声明,事件名 kebab-case):

```vue
<script setup lang="ts">
interface Props {
  userId: string
  size?: 'small' | 'default' | 'large'
}
const props = withDefaults(defineProps<Props>(), { size: 'default' })

const emit = defineEmits<{
  (e: 'update', id: string): void
  (e: 'delete', id: string): void
}>()

function onSave(): void {
  emit('update', props.userId)   // 模板里监听用 @update / @delete(kebab-case)
}
</script>
```

❌ 错误(运行时数组,丢失类型;emits 未声明):

```vue
<script setup lang="ts">
const props = defineProps(['userId', 'size'])      // any,无约束
// 直接 $emit('update') 而不 defineEmits —— 事件契约不可见
</script>
```

**为什么**:Style Guide 要求 props 尽量详细定义、组件显式声明触发的事件。泛型声明让父组件传参、事件回调都获得编译期检查;显式 `emits` 让组件对外事件契约一目了然。模板中监听自定义事件统一用 kebab-case(`@some-event`)。

## 4. `v-for` 必须配 key,且不与 `v-if` 同元素(Style Guide Essential)

✅ 正确(key 取稳定业务 id;过滤逻辑放 computed):

```vue
<script setup lang="ts">
import { computed } from 'vue'
const activeUsers = computed(() => users.value.filter((u) => u.active))
</script>
<template>
  <ul>
    <li v-for="user in activeUsers" :key="user.id">{{ user.name }}</li>
  </ul>
</template>
```

❌ 错误(`v-if` 与 `v-for` 用在同一元素;用 index 作 key):

```vue
<template>
  <li v-for="(user, index) in users" v-if="user.active" :key="index">
    {{ user.name }}
  </li>
</template>
```

**为什么**:`v-for` 优先级高于 `v-if`,同元素混用会在每次渲染对全部元素逐个判断,逻辑晦涩且低效——官方明确禁止。正解是在 `computed` 里先过滤再渲染。key 必须取业务唯一 id:列表增删 / 排序时,`index` 作 key 会让 Vue 复用错节点,导致表单输入错位。

- don't:用 `Math.random()` 当 key(每次渲染都变,等于禁用 diff)。

## 5. 拆分粒度:展示与容器分离

- **容器组件**(放 `views/`):持有状态、调用 store / `api`、处理事件。
- **展示组件**(放 `components/`):仅靠 props 渲染、通过 emits 上抛,**无副作用、不直接调 api**。
- do:单个组件超过约 200 行或出现两套互不相关的状态,拆子组件。
- don't:把请求、全局状态、路由跳转一股脑塞进叶子展示组件,导致无法复用。

## 6. 模板里避免复杂表达式,SFC 元素顺序统一(Style Guide)

✅ 正确(复杂逻辑抽 computed;顺序 `<script>` → `<template>` → `<style>`):

```vue
<script setup lang="ts">
const fullName = computed(() => `${user.value.firstName} ${user.value.lastName}`)
</script>
<template>
  <span>{{ fullName }}</span>
</template>
<style scoped></style>
```

❌ 错误(模板内联拼接 / 过滤,每次渲染重算):

```vue
<template>
  <span>{{ user.firstName + ' ' + user.lastName }}</span>
  <span>{{ users.filter((u) => u.active).length }}</span>
</template>
```

**为什么**:Style Guide 建议模板只放简单表达式,复杂逻辑移入 `computed`——有缓存、可测、可复用,模板保持声明式易读。SFC 内元素顺序在全项目保持一致,降低阅读切换成本。
