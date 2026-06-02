# 功能分析报告：<feature-name>

> 功能切片分析报告模板（`analysis-agent` mode=feature_scan 产出）。
> 实际报告位于 `.spec/analysis/<name>/report.md`。
> 写给人看的——产品 / 测试 / 新来的开发都应该能从头到尾读懂。
> Coordinator 仅转述路径给用户，不读报告内容。

---

## 0. 检索依据

**用户原话**：
> "<原样保留用户提出的一句话功能描述>"

**关键词集合**：
- 业务名词：订单、导出、批量
- 动作动词：创建、导出、批量处理
- 实体/表名暗示：tb_order、tb_order_export_task
- 角色/端：管理员（admin 后台）
- 别名候选：Order / 订单、Export / 导出 / 下载 / Excel

**命中 spec（含已归档）**：

| 路径 | 状态 | 一句话讲它是啥 |
|------|------|--------------|
| `.spec/features/order-export/product.md` | ✅ 在用 | 订单导出功能的产品方案，规定了一次最多导 10000 条 |
| `.spec/features/legacy-export/technical.md` | 📦 已归档 | 老版本导出实现，已被新版替换 |
| `.spec/epics/order-platform/roadmap.md` | ✅ 在用 | 订单模块整体路线图，包含导出这个 Feature |
| `.spec/bugfix/export-encoding/analysis.md` | 📦 已归档 | 历史 Bug：Excel 中文乱码，原因是文件头少了 UTF-8 BOM |

**命中代码文件**（按它在系统里扮演的角色分组）：

| 角色 | 文件 |
|------|------|
| 接收前端请求的入口 | `<backend-root>/<module>/.../OrderExportController.java` |
| 核心业务逻辑 | `OrderExportService.java` + `OrderExportServiceImpl.java` |
| 操作订单表的 DB 接口 | `OrderMapper.java` |
| 数据结构 | `OrderEntity.java`、`OrderExportDTO.java` |
| 后台真正干活的异步工人 | `OrderExportAsyncWorker.java` |
| 前端页面 | `<admin-app>/src/views/order/export/index.vue` |
| 前端调用接口的代码 | `<admin-app>/src/api/order/exportApi.ts` |
| 建表 SQL | `<backend-root>/sql/order.sql` |

**相近但排除的 spec**（防止误判"未具备"）：

| 路径 | 排除原因 |
|------|---------|
| `.spec/features/product-export/product.md` | 那是商品导出，跟订单导出是两回事 |

**命中历史 Bug**：
- BUG-042：Excel 中文列名乱码（已修复，跟本次功能强相关，§8 风险点会复用此情报）

---

## 1. 功能存在性

**一句话结论**：✅ 已具备 —— 用户可以在管理后台勾选订单点"批量导出"，系统会异步生成 Excel 并提供下载链接。

**证据**：
- 产品方案明确定义了"批量导出最多 10000 条"（`.spec/features/order-export/product.md` §2）
- 后端接口已上线：`POST /order/export/batch`（`OrderExportController.java:38`）
- 数据库表已建：`tb_order_export_task`（`order.sql:124`）
- ⚠ 老版本 `LegacyExportService` 代码还留在仓库里但已经没人调用，属于死代码（详见 §8）

---

## 2. 业务流程

**用户视角讲一遍**：管理员在订单列表页勾几条订单，点"批量导出"按钮，系统不会让他等在那看进度条，而是立刻告诉他"任务已提交"，给一个任务编号。后台另起一个线程慢慢生成 Excel、上传到对象存储；前端每隔几秒查一次状态，一旦显示"完成"就给出下载链接。

**完整流程图**：

```mermaid
sequenceDiagram
    actor U as 管理员
    participant FE as 前端页面
    participant API as 后端接口
    participant SVC as 业务逻辑
    participant WK as 后台工人
    participant DB as 数据库任务表
    participant OSS as 对象存储

    U->>FE: 勾选订单 + 点批量导出
    FE->>API: POST 导出请求
    API->>SVC: 创建导出任务
    SVC->>DB: 插入一条「待处理」任务
    SVC-->>API: 返回任务编号
    API-->>FE: 立刻返回任务编号（不用等）

    Note over WK: 后台另起线程接手
    WK->>DB: 把任务状态改为「进行中」
    WK->>DB: 分页拉订单数据
    WK->>OSS: 上传生成的 Excel
    WK->>DB: 改为「成功」并写下载链接

    loop 前端每几秒查一次
        FE->>API: 查任务状态
        API-->>FE: 状态 + 下载链接（如已成功）
    end
```

**任务状态怎么流转**：

| 状态 | 怎么进入这个状态 |
|------|----------------|
| 待处理 | 用户刚点导出，任务记录刚写入数据库 |
| 进行中 | 后台工人接到活儿，开始干 |
| 成功 | Excel 生成完 + 上传完，下载链接已就绪 |
| 失败 | 中途任意一步出错（数据库挂、对象存储超时等） |

**异常情况会怎样**：

- 一次勾超过 10000 条 → 接口直接拒绝，返回业务错误码 EXP_001（人话：参数校验不通过）
- 上传对象存储超时 3 次 → 任务标记「失败」，错误信息写到 `task.error_msg` 字段供排查
- 后台工人进程崩了 → 任务会一直卡在「进行中」，没有自动恢复机制（详见 §8 风险）

---

## 3. 关键类清单

每个类的作用、所在文件、有啥特殊行为，一目了然：

| 类 — 一句话职责 | 在哪个文件 | 这块代码的特殊行为（说人话） |
|---------------|----------|---------------------------|
| **OrderExportController** —— 接收前端请求的入口 | `OrderExportController.java:1` | 入口前要过权限注解（人话：没有 `order:export` 权限的用户进不来） |
| **OrderExportService** —— 业务接口（只是契约定义） | `OrderExportService.java:1` | 无 |
| **OrderExportServiceImpl** —— 业务核心，创建任务、查任务 | `OrderExportServiceImpl.java:1` | 开了数据库事务（人话：要么任务完整写入要么不写入，避免半截数据） |
| **OrderExportAsyncWorker** —— 后台真正干活的工人 | `OrderExportAsyncWorker.java:1` | 在独立的线程池里跑（人话：不占用接口线程，前端不用干等） |
| **ExportExecutorConfig** —— 工人线程池的配置 | `ExportExecutorConfig.java:1` | 决定后台能同时跑几个导出任务 |
| **OrderExportTaskMapper** —— 操作任务表的数据库接口 | `OrderExportTaskMapper.java:1` | 用 MyBatis-Plus，常规增删改查 |

---

## 4. 关键类协作流程

**怎么串起来的**：

```mermaid
flowchart LR
    Ctrl[请求入口 Controller]
    Svc[业务核心 Service]
    Wk[后台工人 Worker]
    OrderMp[订单表 Mapper]
    TaskMp[任务表 Mapper]
    OSS[对象存储客户端]

    Ctrl -->|创建任务| Svc
    Svc -->|插入任务记录| TaskMp
    Svc -->|发个消息让工人开干| Wk
    Wk -->|改状态为进行中| TaskMp
    Wk -->|分页拉订单| OrderMp
    Wk -->|上传 Excel| OSS
    Wk -->|改状态为成功| TaskMp
    Ctrl -->|查任务| Svc
    Svc -->|按 ID 查| TaskMp
```

**编排叙述**（讲清谁先谁后、为啥这么设计）：

1. 请求进来后先到 Controller，Controller 不自己干活，立刻交给 Service
2. Service **同步**地把任务记录写到数据库（事务保证记录稳稳落库），然后返回任务编号给前端 —— **这一步必须先完成**，因为前端拿到编号才能后续查状态
3. 事务**提交之后**，Service 发一个"导出请求"事件出去；Worker 监听这个事件接住活儿。这里特意用「事务提交后才发事件」，是为了避免事务还没提交、Worker 就开始读，结果什么都读不到（脏读）
4. Worker 在**独立线程池**里跑，不占用接口线程，所以高峰期接口不会被导出任务拖慢
5. 前端通过任务编号轮询任务表，跟 Worker 完全解耦：Worker 挂了，前端也只是看到状态没变化，不会报错

---

## 5. 详细调用链

### 入口 A：`POST /order/export/batch` —— 创建批量导出任务

```
1. Controller 收到请求 (OrderExportController.java:38)
   ▶ 先过权限检查（注解 @Permission("order:export")）
2. 转交给 Service 创建任务 (OrderExportServiceImpl.java:55)
   ↓ 开数据库事务
3. 校验：勾选订单数 ≤ 10000，否则报错 EXP_001 (line 60)
4. 往任务表插入一条「待处理」记录 (OrderExportTaskMapper.java:18)
5. 发一个「导出请求」事件 (line 78)
6. 返回任务编号给前端
7. ▶ 事务提交后，Worker 才被触发（避免脏读）
8. → Worker 接住事件 (OrderExportAsyncWorker.java:42)  ▶ 换线程（独立线程池跑，不占接口线程）
   ...（详见下方 Worker 内部链）
```

### 入口 A 异步分支（Worker 内部干啥）

```
8. Worker 接到事件 (OrderExportAsyncWorker.java:42)  ▶ 异步线程
9. 把任务状态改为「进行中」 (OrderExportTaskMapper.java:30)
10. 分页拉订单数据，一页 500 条 (OrderMapper.java:120)
11. 调用 Excel 工具生成文件字节流 (ExcelUtils.java:50)  ▶ 跨模块（去通用工具模块用通用工具）
12. 把字节流上传到对象存储 (OssClient.java:88)  ▶ 跨模块（同上）
13. 改任务状态为「成功」，写入下载链接 (OrderExportTaskMapper.java:35)
14. ⚠ 任意一步出错 → 捕获后改为「失败」并记录错误信息 (line 95)
```

### 入口 B：`GET /order/export/task/{id}` —— 查询任务状态

```
1. Controller 收到查询请求 (OrderExportController.java:62)
2. 转交给 Service 查询 (OrderExportServiceImpl.java:110)  无事务（只读）
3. 按任务 ID 查数据库 (OrderExportTaskMapper.java:14)
4. 返回任务详情（含状态和下载链接）给前端
```

---

## 6. 模块依赖关系

```mermaid
graph LR
    subgraph 管理后台前端
        Adm[订单导出页面]
        AdmApi[导出接口调用层]
    end
    subgraph 后端服务
        subgraph 订单模块
            Ctrl[请求入口]
            Svc[业务核心]
            Wk[后台工人]
            Mp[数据库接口]
        end
        subgraph 通用工具模块
            OSS[对象存储客户端]
            Excel[Excel 生成工具]
            Auth[权限注解切面]
        end
        subgraph 启动器模块
            ThreadCfg[线程池配置]
        end
    end
    DB[(数据库)]
    OBJ[(对象存储)]

    Adm --> AdmApi
    AdmApi -.HTTP.-> Ctrl
    Ctrl --> Svc
    Svc --> Mp
    Svc -.事件.-> Wk
    Wk --> Mp
    Wk --> Excel
    Wk --> OSS
    Mp --> DB
    OSS --> OBJ
    Ctrl --> Auth
    Wk --> ThreadCfg
```

**这张图在讲啥**：订单模块是主战场，但它依赖通用工具模块提供的两个能力（生成 Excel、上传到对象存储），还依赖启动器模块提供的线程池配置。前端通过 HTTP 进来，所有数据最终落到数据库，生成的 Excel 文件存到对象存储。

| 依赖关系 | 强度 | 影响 |
|---------|------|------|
| 订单 → 通用工具 | 弱 | 通用工具 API 稳定，订单这边不太需要跟着改 |
| 订单 → 启动器 | 弱 | 只是注入线程池配置，没什么紧密耦合 |
| 后台前端 → 订单 | 标准 HTTP 接口 | 接口契约改了前端就要跟着改 |
| Controller → Worker | 弱（通过事件解耦） | Worker 改实现不会影响接口层 |

---

## 7. 预留拓展点

| # | 想加什么 | 怎么加 |
|---|---------|--------|
| 1 | 新的导出格式（比如 CSV）| 实现 `ExportFormatStrategy` 接口 + 加个 `@Component("csv")` 注解即可自动注册（`OrderExportAsyncWorker.java:60`） |
| 2 | 导出成功后发短信通知 / 统计埋点 | 监听 `OrderExportRequested` 事件，新增一个 `@EventListener` 方法即可，不用动主流程 |
| 3 | 调整后台同时跑几个导出任务 | 改 `application.yml` 里的 `export.executor.*` 配置，不用改代码 |
| 4 | 限制某些角色不能用导出 | 在后台菜单管理里给角色加 / 去掉 `order:export` 权限即可 |

---

## 8. 风险点

每条按"会发生什么 → 影响谁"叙述：

| 风险 | 等级 | 位置 | 会发生什么 | 历史关联 |
|------|------|------|----------|---------|
| Worker 崩了，任务永远卡在「进行中」 | P1 | `OrderExportAsyncWorker.java:42` | 用户一直看不到下载链接，也没人发现这个任务卡死，最终用户以为系统坏了来投诉 —— 需要后台定时巡检超时任务并自动重置或重试 | — |
| 接近 10000 条的大订单导出，内存峰值高 | P2 | `OrderExportAsyncWorker.java:60` | 当前 Excel 工具一次性把所有数据加载到内存再写出，单次任务可能吃几百 MB 堆内存；并发跑两三个就有 OOM 风险，建议改成流式写 | — |
| Excel 列名国际化漏配 | P2 | `ExcelUtils.java:50` | i18n 配置文件里如果漏了某个列名 key，导出来的 Excel 该列会显示英文 key 字符串而不是中文；曾经因此被用户投诉一次 | BUG-042 |
| 老版本导出代码（`legacy-export`）还在 | P2（维护成本） | `LegacyExportService.java:1` | 没有调用方但仍参与编译；新人维护时容易误以为它还有用而改坏。建议走 refactor 流程清理 | 📦 legacy-export feature |
| 查询接口少了权限校验 | P1（安全） | `OrderExportController.java:62` | `GET /task/{id}` 没加 `@Permission` 注解；只要知道任务 ID（容易枚举猜测）就能拿到别人的 Excel 下载链接 —— 数据泄露风险 | — |

---

## 9. 可深入的关键类候选

> 用户如需进一步细分，可显式发起：
> "深入分析 OrderExportAsyncWorker 类"

| 候选类 | 为啥值得细看 |
|--------|------------|
| `OrderExportAsyncWorker` | 它是异步执行 + 依赖多 + 并发风险集中的核心，§5/§8 多处提到，理解透了整个功能就理解透了 |
| `OrderExportServiceImpl` | 事务边界 + 事件发布点都在这里，是理解"为什么前后两阶段不会脏读"的锚点 |
| `ExcelUtils` | 性能瓶颈 + 历史 Bug 都在这里，将来要做内存优化或者改流式写就从这里入手 |

---

## 附录：方法论备忘（可选）

记录本次分析中识别出的可复用方法（如关键词扩展技巧、特定 Grep 模式），供后续 lessons 候选。
