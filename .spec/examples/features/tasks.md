# 任务清单：快捷短语管理

> **说明**：本文件是 `.spec/examples/` 下的格式示例，AI 生成 tasks.md 时必须参照此格式。
> 实际使用时删除本说明块。
>
> **标记说明**：
> - `[ ]` 未开始
> - `[x]` 已完成
> - `[⏸]` 暂停（含暂停原因）
> - `[~]` 待修订（规格变更影响，未开始）
> - `[↩]` 需返工（规格变更影响，已完成）
>
> **混合开发标签**（前后端混合 feature 必加）：在子任务前加模块标签，便于 DevAgent 加载对应规则、Coordinator 在步骤 8 集成测试时按模块组合分流：
> - `[BE]` 后端任务（<backend-root>）
> - `[FE-portal]` 门户前端（<web-app>）
> - `[FE-admin]` 管理后台前端（<admin-app>）
> - `[FE-desktop]` 客服桌面端（<desktop-app>）
>
> **依赖标记**（跨模块子任务必须）：用 `(depends_on: X.Y, X.Z)` 标注前置子任务编号。Coordinator 派发 DevAgent 前会检查所有 depends_on 中的前置子任务是否已 `[x]`，否则警告。

---

## 任务 1：后端 — 数据库表与实体类

**影响文件**：
- `sql/cs_phrase.sql`（新增）
- `entity/CsPhrase.java`（新增）
- `entity/CsPhraseGroup.java`（新增）
- `mapper/CsPhraseMapper.java`（新增）
- `mapper/CsPhraseGroupMapper.java`（新增）

**完成标准**：
- 建表 SQL 可执行，包含索引
- 实体类字段与表结构一一对应
- Mapper 接口定义基础 CRUD 方法

- [x] 1.1 [BE] 创建 `cs_phrase_group` 表及实体类
- [x] 1.2 [BE] 创建 `cs_phrase` 表及实体类
- [x] 1.3 [BE] 创建对应 Mapper 接口

---

## 任务 2：后端 — 个人短语 CRUD 接口

**影响文件**：
- `controller/CsPhraseController.java`（新增）
- `service/CsPhraseService.java`（新增）
- `service/impl/CsPhraseServiceImpl.java`（新增）
- `dto/PhraseCreateDTO.java`（新增）
- `dto/PhraseUpdateDTO.java`（新增）
- `vo/PhraseGroupVO.java`（新增）

**完成标准**：
- `GET /cs/phrase/my` 返回分组嵌套结构
- `POST/PUT/DELETE /cs/phrase` 正常工作
- 接口根据当前登录客服 ID 过滤，无法操作他人短语
- 新增时校验数量上限（200 条/人）

- [x] 2.1 [BE] 实现 PhraseGroupVO 嵌套结构
- [x] 2.2 [BE] 实现个人短语查询接口
- [ ] 2.3 [BE] 实现个人短语新增接口（含数量校验）
- [ ] 2.4 [BE] 实现个人短语编辑接口
- [ ] 2.5 [BE] 实现个人短语删除接口

---

## 任务 3：后端 — 个人分组 CRUD 接口

**影响文件**：
- `controller/CsPhraseController.java`（追加）
- `service/CsPhraseGroupService.java`（新增）
- `service/impl/CsPhraseGroupServiceImpl.java`（新增）

**完成标准**：
- 分组 CRUD 接口正常工作
- 删除分组时，组内短语 `group_id` 更新为 0
- 批量排序接口按传入顺序更新 `sort_order`

- [ ] 实现分组查询、新增、编辑接口
- [ ] 实现分组删除接口（含短语迁移逻辑）
- [ ] 实现分组批量排序接口

---

## 任务 4：后端 — 公共短语接口

**影响文件**：
- `controller/CsPhraseController.java`（追加）
- `service/CsPhraseService.java`（追加）
- `service/CsPhraseGroupService.java`（追加）

**完成标准**：
- 公共短语分页查询、CRUD 接口正常工作
- 公共分组 CRUD 接口正常工作
- 全量查询接口 `GET /cs/phrase/public/all` 返回分组嵌套结构
- 所有公共短语接口校验 `cs:phrase:manage` 权限码
- 新增时校验数量上限（500 条）

- [ ] 实现公共短语分页查询接口
- [ ] 实现公共短语新增、编辑、删除接口
- [ ] 实现公共分组 CRUD 接口
- [ ] 实现公共短语全量查询接口（客服端调用）

---

## 任务 5：<admin-app> — 公共短语管理页

**影响文件**：
- `views/cs/PublicPhrases.vue`（新增）
- `api/cs/phraseApi.ts`（新增）
- `router/` 中追加路由配置

**完成标准**：
- 使用 UniversalTable 实现公共短语列表（含分组筛选）
- 编辑弹窗支持内容、分组、排序权重
- "管理分组"弹窗支持分组 CRUD
- 权限控制：`cs:phrase:manage`

- [ ] 5.1 [FE-admin] 创建 phraseApi.ts 接口文件 (depends_on: 4.1, 4.2, 4.3, 4.4)
- [ ] 5.2 [FE-admin] 实现公共短语列表页（UniversalTable + ColumnsConfig） (depends_on: 5.1)
- [ ] 5.3 [FE-admin] 实现公共分组管理弹窗 (depends_on: 5.1)
- [ ] 5.4 [FE-admin] 配置路由和菜单入口 (depends_on: 5.2, 5.3)

---

## 任务 6：<desktop-app> — 个人短语设置页

**影响文件**：
- `views/settingsTabPage/standardPhrases/StandardPhrases.vue`（改造）
- `api/standardPhrasesApi.ts`（追加）
- `store/phraseStore.ts`（新增）

**完成标准**：
- 左侧分组列表可拖拽排序
- 右侧短语列表支持新增、编辑、删除
- 分组管理支持新增、重命名、删除
- 删除分组后短语正确移至"未分组"

- [ ] 6.1 [FE-desktop] 补充 standardPhrasesApi.ts 个人短语接口 (depends_on: 2.3, 2.4, 2.5, 3.1, 3.2, 3.3)
- [ ] 6.2 [FE-desktop] 创建 phraseStore.ts 管理短语数据 (depends_on: 6.1)
- [ ] 6.3 [FE-desktop] 实现分组列表（含拖拽排序） (depends_on: 6.2)
- [ ] 6.4 [FE-desktop] 实现短语列表 CRUD 交互 (depends_on: 6.2)

---

## 任务 7：<desktop-app> — 聊天短语面板

**影响文件**：
- `components/chat/PhrasePanel.vue`（新增）
- `views/Reception.vue`（追加短语入口图标）

**完成标准**：
- 点击图标弹出短语面板
- Tab 切换个人/公共短语
- 搜索框实时过滤（300ms 内响应）
- 点击短语将内容插入输入框光标位置，不覆盖已有内容

- [ ] 7.1 [FE-desktop] 实现 PhrasePanel.vue 组件（Tab + 搜索 + 列表） (depends_on: 6.2)
- [ ] 7.2 [FE-desktop] 在 Reception.vue 中接入短语面板入口 (depends_on: 7.1)
- [ ] 7.3 [FE-desktop] 实现短语插入输入框逻辑 (depends_on: 7.1)
- [ ] 7.4 [FE-desktop] 应用启动时拉取公共短语到 phraseStore (depends_on: 4.4, 6.2)
