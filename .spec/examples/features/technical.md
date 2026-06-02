# 技术方案：快捷短语管理

> **说明**：本文件是 `.spec/examples/` 下的格式示例，AI 即兴生成 technical.md 时必须参照此格式。
> 实际使用时删除本说明块。

---

## 一、涉及模块

| 模块 | 职责 |
|------|------|
| <backend-root> | 快捷短语 CRUD 接口、公共短语接口、数据持久化 |
| <admin-app> | 公共短语管理页面（管理员操作） |
| <desktop-app> | 个人短语管理、聊天面板短语检索与插入 |

---

## 二、数据库设计

### 2.1 快捷短语分组表 `cs_phrase_group`

| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| name | varchar(50) | 分组名称 |
| type | tinyint | 0-个人分组 1-公共分组 |
| owner_id | bigint | 所属客服 ID（公共分组为 0） |
| sort_order | int | 排序权重（升序） |
| create_by | bigint | 创建人 |
| create_time | datetime | 创建时间 |
| update_by | bigint | 更新人 |
| update_time | datetime | 更新时间 |
| del_flag | tinyint | 逻辑删除 0-正常 1-删除 |

### 2.2 快捷短语表 `cs_phrase`

| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| group_id | bigint | 所属分组 ID（0 表示未分组） |
| content | varchar(500) | 短语内容（纯文本） |
| type | tinyint | 0-个人短语 1-公共短语 |
| owner_id | bigint | 所属客服 ID（公共短语为 0） |
| sort_order | int | 排序权重（升序） |
| create_by | bigint | 创建人 |
| create_time | datetime | 创建时间 |
| update_by | bigint | 更新人 |
| update_time | datetime | 更新时间 |
| del_flag | tinyint | 逻辑删除 0-正常 1-删除 |

**索引**：
- `idx_owner_type`：`(owner_id, type)` — 按归属查询
- `idx_group`：`(group_id)` — 按分组查询

---

## 三、接口设计

### 3.1 个人短语（客服端调用）

#### 查询个人短语列表（含分组）

```
GET /cs/phrase/my
```

**响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "groups": [
      {
        "id": 1,
        "name": "问候语",
        "sortOrder": 1,
        "phrases": [
          { "id": 101, "content": "您好，请问有什么可以帮您？", "sortOrder": 1 },
          { "id": 102, "content": "感谢您的耐心等待", "sortOrder": 2 }
        ]
      }
    ],
    "ungrouped": [
      { "id": 201, "content": "稍等，我帮您查一下", "sortOrder": 1 }
    ]
  }
}
```

#### 新增个人短语

```
POST /cs/phrase
```

```json
{
  "content": "您好，请问有什么可以帮您？",
  "groupId": 1
}
```

#### 编辑个人短语

```
PUT /cs/phrase/{id}
```

```json
{
  "content": "修改后的内容",
  "groupId": 2
}
```

#### 删除个人短语

```
DELETE /cs/phrase/{id}
```

#### 个人分组 CRUD

```
GET    /cs/phrase/group/my          # 查询个人分组列表
POST   /cs/phrase/group             # 新增分组 { "name": "问候语" }
PUT    /cs/phrase/group/{id}        # 编辑分组 { "name": "新名称" }
DELETE /cs/phrase/group/{id}        # 删除分组（组内短语移至未分组）
PUT    /cs/phrase/group/sort        # 批量排序 { "ids": [3, 1, 2] }
```

### 3.2 公共短语（管理员端调用）

#### 公共短语分页查询

```
GET /cs/phrase/public/page?page=1&size=20&groupId=1
```

**响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "total": 45,
    "list": [
      {
        "id": 301,
        "content": "公共问候语内容",
        "groupId": 1,
        "groupName": "标准话术",
        "sortOrder": 1,
        "createTime": "2025-03-01T10:00:00Z",
        "updateTime": "2025-03-05T14:30:00Z"
      }
    ]
  }
}
```

#### 公共短语 CRUD

```
POST   /cs/phrase/public            # 新增
PUT    /cs/phrase/public/{id}       # 编辑
DELETE /cs/phrase/public/{id}       # 删除
```

#### 公共分组 CRUD

```
GET    /cs/phrase/group/public      # 查询公共分组列表
POST   /cs/phrase/group/public      # 新增
PUT    /cs/phrase/group/public/{id} # 编辑
DELETE /cs/phrase/group/public/{id} # 删除
```

### 3.3 客服端获取公共短语（全量）

```
GET /cs/phrase/public/all
```

**响应**：结构同 `GET /cs/phrase/my`，返回公共分组 + 公共短语。
客服端启动时调用一次，缓存到本地。

---

## 四、后端实现要点

### 4.1 分层结构

```
controller/
  CsPhraseController.java        # 接口层（个人 + 公共短语）
service/
  CsPhraseService.java           # 业务逻辑
  CsPhraseGroupService.java      # 分组业务逻辑
mapper/
  CsPhraseMapper.java
  CsPhraseGroupMapper.java
entity/
  CsPhrase.java
  CsPhraseGroup.java
dto/
  PhraseCreateDTO.java
  PhraseUpdateDTO.java
vo/
  PhraseGroupVO.java             # 分组 + 短语嵌套结构
```

### 4.2 关键逻辑

- **删除分组**：将该分组下所有短语的 `group_id` 更新为 0（未分组），再逻辑删除分组
- **个人短语鉴权**：所有个人短语接口根据当前登录客服 ID 过滤，禁止操作他人短语
- **公共短语权限**：公共短语接口需校验 `cs:phrase:manage` 权限码
- **短语数量上限**：新增时校验，个人短语 ≤ 200 条/人，公共短语 ≤ 500 条

---

## 五、前端实现要点

### 5.1 <admin-app>（公共短语管理页）

使用 `UniversalTable` 组件实现标准 CRUD 页面：

- 路径：`views/cs/PublicPhrases.vue`
- 搜索条件：分组筛选（下拉）
- 表格列：内容、分组、排序权重、更新时间、操作
- 编辑弹窗：内容（textarea）、分组（select，动态加载公共分组列表）、排序权重（number）
- 权限：`cs:phrase:manage`

公共分组管理可在同页面提供"管理分组"按钮，弹窗操作。

### 5.2 <desktop-app>（客服端）

#### 个人短语设置页

- 路径：`views/settingsTabPage/standardPhrases/StandardPhrases.vue`（已有骨架，在此基础上实现）
- 左侧分组列表（可拖拽排序），右侧短语列表
- 支持新增、编辑、删除短语和分组

#### 聊天短语面板

- 路径：新增 `components/chat/PhrasePanel.vue`
- 触发方式：聊天输入框旁图标点击
- 面板结构：顶部 Tab（个人 / 公共）→ 搜索框 → 短语列表
- 搜索：前端本地过滤，对 `content` 字段做子串匹配
- 点击短语：通过 emit 将内容传递给输入框组件，插入光标位置

#### 数据缓存

- 个人短语：每次进入设置页时从服务端拉取
- 公共短语：应用启动时调用 `/cs/phrase/public/all` 全量拉取，存入 Pinia Store

---

## 六、数据流

```
【管理员新增公共短语】
<admin-app> → POST /cs/phrase/public → <backend-root>（写入 DB）

【客服端获取公共短语】
<desktop-app> 启动 → GET /cs/phrase/public/all → 缓存到 phraseStore

【客服使用短语】
客服点击短语面板 → 从 phraseStore 读取 → 搜索过滤 → 点击插入输入框

【客服管理个人短语】
设置页 → CRUD → POST/PUT/DELETE /cs/phrase → <backend-root>（写入 DB）
```

---

## 七、技术决策记录

| 决策 | 选择 | 理由 |
|------|------|------|
| 公共短语客服端缓存策略 | 启动时全量拉取，不自动刷新 | 公共短语变更频率低，全量拉取简单可靠；避免轮询或 WebSocket 通道复杂度 |
| 短语搜索 | 前端本地过滤 | 数据量小（≤ 700 条），本地搜索响应更快，无需后端接口 |
| 分组删除策略 | 短语移至未分组 | 避免数据丢失，用户可在未分组中重新归类 |
| 短语内容格式 | 纯文本 | 首版保持简单，富文本需求待后续迭代评估 |
