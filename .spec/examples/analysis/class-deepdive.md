# 关键类深入分析：<SimpleClassName>

> 关键类深入分析报告模板（`analysis-agent` mode=class_deepdive 产出）。
> 实际报告位于 `.spec/analysis/<name>/classes/<SimpleClassName>.md`。
> 本报告**继承**首轮 feature_scan 报告的 §1/§2，只聚焦这一个类，重做 §4-§8。
> 写给人看的，多用白话，术语必须括注。

---

## 0. 锚点

- **目标类**：`OrderExportAsyncWorker` —— 订单导出的后台工人，负责在异步线程里把任务真正干完
- **文件**：`<backend-root>/<module>/.../OrderExportAsyncWorker.java`
- **首轮报告**：`.spec/analysis/order-export/report.md`
- **首轮里它的一句话画像**：注册成 Spring 组件，方法标了 `@Async("exportExecutor")`（人话：在独立线程池里跑，不占接口线程），不开事务，依赖订单 Mapper、任务 Mapper、对象存储客户端

---

## 1. 对外方法全表

这个类对外暴露 3 个方法，分别是干啥的：

| 方法 | 用来干嘛 | 入参 | 返回 | 啥情况会抛错 | 是否有事务 | 多久被调一次 |
|------|---------|------|------|------------|-----------|------------|
| `onExportRequested(event)` | 监听导出请求事件，开始真正干活 | 一个事件对象，里面有任务 ID | 无返回 | 中间任何异常会被捕获写入「失败」状态，不向外抛 | 否（事件监听本身在事务提交后才触发） | 每次用户点导出 = 1 次 |
| `manualRetry(taskId)` | 运维手动重试某个失败的任务 | 任务 ID | 是否启动成功 | 任务不是「失败」状态会抛 IllegalStateException | 否 | 极低频，运维兜底用 |
| `cancelRunning(taskId)` | 撤销正在跑的任务 | 任务 ID | 是否撤销成功 | 无 | 否 | 极低频 |

---

## 2. 谁在调我

| 调用方位置 | 调的是哪个方法 | 在什么场景下触发 |
|----------|--------------|---------------|
| `OrderExportServiceImpl.java:78` | `onExportRequested` | 用户在前端点了批量导出，Service 发出事件 |
| `OrderExportAdminController.java:32` | `manualRetry` | 运维在后台界面对失败任务点「重试」按钮 |
| `OrderExportAdminController.java:48` | `cancelRunning` | 运维在后台对进行中任务点「撤销」按钮 |
| `OrderExportTaskRecoverJob.java:25` | `manualRetry` | 定时任务巡检发现超时的「进行中」任务，自动触发重试 |

---

## 3. 依赖项（这个类靠谁活着）

| 用到啥 | 类型 | 注入方式 | 用来干嘛 |
|--------|------|---------|---------|
| `orderMapper` | 订单表数据库接口 | `@Resource` 注入 | 拉订单原始数据 |
| `orderExportTaskMapper` | 任务表数据库接口 | `@Resource` 注入 | 改任务状态、写下载链接 |
| `ossClient` | 对象存储客户端（来自通用工具模块） | `@Resource` 注入 | 上传生成好的 Excel 文件 |
| `excelUtils` | Excel 生成工具（来自通用工具模块） | 静态工具类 | 把订单数据转成 Excel 字节流 |
| `EXPORT_PAGE_SIZE` | 类内常量 = 500 | `final` 写死 | 每次拉订单的分页大小 |

---

## 4. 协作流程（这个类在每条业务里怎么参与）

### 子流程 A：用户正常导出

**讲一遍**：Service 把任务记录存入数据库后发个事件，Worker 接住，把状态改成「进行中」，分页拉订单（一次 500 条），调 Excel 工具生成文件，上传到对象存储拿到下载链接，最后把任务状态改成「成功」并写入链接。整个过程**不开事务**，因为单个步骤本身是幂等的（人话：每一步重做也不会出乱子），出错也只是局部影响。

```mermaid
sequenceDiagram
    participant Svc as 业务核心
    participant W as 后台工人
    participant TaskMp as 任务表
    participant OrderMp as 订单表
    participant OSS as 对象存储

    Svc->>W: 事务提交后发事件（带任务 ID）
    W->>TaskMp: 改状态为「进行中」
    loop 分页 500 条一次
        W->>OrderMp: 拉这一页的订单数据
    end
    W->>W: 调工具生成 Excel
    W->>OSS: 上传文件
    OSS-->>W: 返回下载链接
    W->>TaskMp: 改为「成功」+ 写下载链接
```

### 子流程 B：中途出错

**讲一遍**：任何一步抛异常都会被 catch 住，错误信息写到任务表的 `error_msg` 字段，状态改为「失败」。**异常不再向外抛**，否则线程池里的线程会被这个异常带挂掉，影响后续任务。

```mermaid
sequenceDiagram
    participant W as 后台工人
    participant TaskMp as 任务表

    W->>W: 任意步骤抛异常
    W->>W: catch 住，不向外抛
    W->>TaskMp: 改为「失败」+ 写错误信息
    Note over W: 异常吞掉，保证线程池存活
```

### 子流程 C：运维手动重试

**讲一遍**：运维在后台对一个「失败」任务点重试 → Controller 直接调 `manualRetry` → Worker 先查这个任务真的是「失败」状态（防止误重试），然后**同步**走一遍正常导出主体（不再发事件）。

```mermaid
sequenceDiagram
    actor Ops as 运维
    participant Ctrl as 后台 Controller
    participant W as 后台工人
    participant TaskMp as 任务表

    Ops->>Ctrl: 点「重试」按钮
    Ctrl->>W: 调 manualRetry(任务ID)
    W->>TaskMp: 查这个任务，校验状态是「失败」
    W->>W: 同步走一遍正常导出主体
```

---

## 5. 调用链（每个对外方法各算一条）

### 入口 1：`onExportRequested(event)`

```
1. 接到事件 (OrderExportAsyncWorker.java:42)  ▶ 异步线程（独立线程池跑）
2. 任务表改状态为「进行中」 (OrderExportTaskMapper.java:30)
3. 循环分页（第 0 页到第 N 页）
4.   拉这一页的订单数据 (OrderMapper.java:120)  ▶ SQL: SELECT * FROM tb_order WHERE id IN(...)
5. 调 Excel 工具生成文件 (ExcelUtils.java:50)  ▶ 跨模块（去通用工具模块）
6. 上传到对象存储 (OssClient.java:88)  ▶ 跨模块（同上）
7. 任务表改为「成功」+ 写下载链接 (OrderExportTaskMapper.java:35)
8. ⚠ 任意异常被 catch → 改为「失败」+ 写错误信息 (line 95)
```

### 入口 2：`manualRetry(taskId)`

```
1. 收到重试请求 (OrderExportAsyncWorker.java:130)
2. 查任务记录 (OrderExportTaskMapper.java:14)
3. 校验：状态必须是「失败」，否则抛 IllegalStateException（防误重试）
4. 同步调用入口 1 的主体（不再走事件，直接干）
```

### 入口 3：`cancelRunning(taskId)`

```
1. 收到撤销请求 (OrderExportAsyncWorker.java:160)
2. 仅当任务状态是「进行中」时，改为「已撤销」
3. ⚠ 只改状态，**不真的中断**正在跑的线程；如果 Worker 还在执行，它干完后会用「成功」覆盖「已撤销」（详见 §8 风险）
```

---

## 6. 依赖关系（这个类的朋友圈）

```mermaid
graph LR
    W[后台工人]
    OMp[订单表 Mapper]
    TMp[任务表 Mapper]
    OSS[对象存储客户端]
    XU[Excel 工具]
    Cfg[线程池配置]
    EvSvc[业务核心]
    AdmCtrl[后台 Controller]
    Job[定时巡检任务]

    EvSvc -.事件.-> W
    AdmCtrl --> W
    Job --> W
    W --> OMp
    W --> TMp
    W --> OSS
    W --> XU
    W -.线程池.-> Cfg
```

**这张图在讲啥**：左边三个是调它的（业务核心通过事件触发、后台 Controller 直接调、定时任务自动调），右边五个是它依赖的（两个 Mapper、对象存储、Excel 工具、线程池配置）。**断哪边会咋样**：
- 断左边任意一个 → 对应功能丢失，但 Worker 本身还能被别人调
- 断右边任意一个 → Worker 直接不能干活

**跨模块跳点**：

| 跳点 | 从哪到哪 | 为啥要跨 |
|------|---------|---------|
| 调对象存储客户端 | 订单模块 → 通用工具模块 | 对象存储能力是公共能力，不该每个业务模块各自实现 |
| 调 Excel 工具 | 同上 | 同上 |
| 注入线程池 bean | 订单模块 → 启动器模块 | 线程池属于基础设施配置，统一放启动器层管 |

---

## 7. 拓展点（这个类能在哪里加东西）

| # | 想加什么 | 怎么加 |
|---|---------|--------|
| 1 | 分页大小变可配置 | 把 `EXPORT_PAGE_SIZE` 常量改成 `@Value("${order.export.page-size:500}")`，运维可以不用发版改大小（`OrderExportAsyncWorker.java:25`）|
| 2 | 失败时发告警 / 通知 | 现在 catch 块只是落库，可以抽出一个 `ExportFailureHandler` 接口，新增实现接钉钉 / 飞书告警，不动主流程（`OrderExportAsyncWorker.java:95`）|
| 3 | 撤销做成「真停止」 | 引入 `Future` 句柄保存正在跑的任务，撤销时调 `cancel(true)` 中断线程（要小心：中断点必须在循环或 IO 等待处，否则也停不下来）|

---

## 8. 风险点（这个类相关的）

| 风险 | 等级 | 位置 | 会发生什么 | 历史关联 |
|------|------|------|----------|---------|
| Worker 崩了任务卡在「进行中」| P1 | 整个方法体 | 没有 try-finally 兜底状态收尾；JVM 崩溃后任务永远「进行中」，用户看不到结果也没人发现。需要定时巡检任务（`OrderExportTaskRecoverJob`）配合处理 | — |
| 大订单一次性加载到内存生成 Excel | P2 | `OrderExportAsyncWorker.java:80` | 接近 10000 条时单次任务吃几百 MB 堆；并发跑两三个就有 OOM 风险 | — |
| `cancelRunning` 是假撤销 | P2（用户体验） | `OrderExportAsyncWorker.java:160` | 用户点撤销后以为停了，但 Worker 还在跑，最后会用「成功」覆盖「已撤销」，用户疑惑「我明明撤销了怎么又成了」| — |
| Excel 列名国际化漏配 | P2 | 第 5 步传给 ExcelUtils 的入参 | 列名 i18n key 拼接逻辑分散在多处，少配一个就会导出英文 key 字符串 | BUG-042 |
| 事件丢失风险（应用在事务提交后、Worker 接收前崩溃）| P2 | 业务核心的发布点 | Spring 内存事件不会持久化；发布后应用立刻崩溃 → Worker 永远收不到 → 任务永远「待处理」。要彻底解决得改用 MQ | — |

---

## 附录：与首轮报告的差异

- 本报告聚焦 `OrderExportAsyncWorker`，**不**重做首轮的 §1（功能存在性）/§2（业务流程整体）
- 新增 §1 对外方法全表 / §2 谁在调我表
- §5 按"每个对外方法"维度展开（首轮按"每个 HTTP 入口"展开）
- §8 风险更细，聚焦本类内部行为
