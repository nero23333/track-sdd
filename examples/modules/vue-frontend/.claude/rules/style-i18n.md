# 样式与国际化规范(style-i18n)

> 适用:`.vue` 的 `<style>` 段、`src/assets/styles/**`、`src/locales/**`。配合根 `CLAUDE.md` 铁律 7/8 使用。样式部分遵循 Vue 官方 Style Guide「为组件样式设定作用域」一节。

## 一、样式

### 1. 组件样式用 `scoped`(或 CSS Modules),避免全局污染(Style Guide)

✅ 正确:

```vue
<style scoped lang="scss">
.user-card { padding: 16px; }
</style>
```

也可使用官方提供的 CSS Modules 方案:

```vue
<template>
  <div :class="$style.userCard"></div>
</template>
<style module lang="scss">
.userCard { padding: 16px; }
</style>
```

❌ 错误(无 scoped,`.card` 泄漏到全局,撞名互相覆盖):

```vue
<style>
.card { padding: 16px; }
</style>
```

**为什么**:Style Guide 强烈建议组件样式带作用域。`scoped` 给选择器加唯一属性,样式只作用本组件;CSS Modules 则生成局部类名。全局样式(reset、字体)只允许集中放在 `src/assets/styles`,由 `main.ts` 统一引入。

### 2. 设计变量集中,禁止散落魔法值

✅ 正确(引用 SCSS 变量 / CSS 变量):

```scss
// src/assets/styles/variables.scss
$color-primary: #42b883;
$space-md: 16px;
```

```vue
<style scoped lang="scss">
@use '@/assets/styles/variables.scss' as v;
.btn { color: v.$color-primary; margin: v.$space-md; }
</style>
```

❌ 错误:`color: #42b883; margin: 16px;` 在各组件重复硬编码。

**为什么**:改主题 / 间距时一处生效;魔法值散落会导致风格漂移。

### 3. 命名:kebab-case + 语义化(BEM 风格)

- do:`.user-card__title`、`.user-card--active`(语义 + 状态)。
- don't:`.box1`、`.red`(表象命名,改设计即失效)。

## 二、国际化(vue-i18n)

### 4. 禁止硬编码文案,统一 `t('key')`

✅ 正确:

```vue
<script setup lang="ts">
import { useI18n } from 'vue-i18n'
const { t } = useI18n()
</script>
<template>
  <button>{{ t('user.create') }}</button>
</template>
```

❌ 错误(文案写死在模板 / 脚本):

```vue
<template><button>新建用户</button></template>
```

**为什么**:硬编码无法切换语言、无法集中校对;文案变更需改散落各处的字面量。

### 5. key 组织:按 `<feature>.<语义>` 分层

```ts
// src/locales/zh-CN.ts
export default {
  user: {
    create: '新建用户',
    deleteConfirm: '确定删除「{name}」吗?',
    count: '共 {n} 名用户 | 共 {n} 名用户',
  },
}
```

```ts
// src/locales/en-US.ts
export default {
  user: {
    create: 'New User',
    deleteConfirm: 'Delete "{name}"?',
    count: 'no users | {n} user | {n} users',
  },
}
```

- do:每加一个 key,**同步**补齐所有语言文件,保证 key 集合一致。
- don't:只加 `zh-CN` 漏掉 `en-US`(运行时回退到 key 本身,验收时才暴露)。

### 6. 占位符与复数

```ts
// 占位符:命名参数
t('user.deleteConfirm', { name: row.name })
// 复数:用 | 分隔,t 传数量
t('user.count', users.length, { n: users.length })
```

**为什么**:命名占位符避免拼接(拼接顺序在不同语言里不同);`vue-i18n` 的复数规则按语言自动选择分支,英文 0/1/多 三态比中文多,故 `en-US` 用三段式。
