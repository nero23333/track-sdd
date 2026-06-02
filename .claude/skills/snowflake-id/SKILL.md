---
name: snowflake-id
description: Generate Snowflake IDs (64-bit Twitter-style) for test data SQL or any place needing a stable Long ID. Outputs IDs as strings to avoid JS precision loss. Runs a local Python script via PowerShell.
---

# snowflake-id — 雪花 ID 生成 Skill

> 用于生成 64 位 Long ID，可作为测试数据中的主键 / 外键。
> 接入项目时建议与后端的雪花算法配置（epoch / workerId / datacenterId 位数）对齐——见 `snowflake.py` 顶部常量。
> 常用场景：测试数据 SQL 中需要稳定 ID、批量生成 ID 列表。

---

## 调用约定

| 字段 | 说明 | 默认 |
|------|------|------|
| `count` | 要生成的 ID 数量 | 1 |
| `worker_id` | 机器 ID（0-31） | 1 |
| `datacenter_id` | 数据中心 ID（0-31） | 1 |

返回：纯文本 ID 列表（每行一个），调用方可直接拼到 SQL。

---

## 执行

```powershell
python <skill_dir>\snowflake.py --count <count> --worker <worker_id> --datacenter <datacenter_id>
```

---

## 注意

- ID 是 64 位整数，**前端 JS 精度只到 53 位**，往前端传时后端必须加 `@JsonFormat(shape = STRING)`
- 同一进程内连续生成保证单调递增；跨进程不保证（不同 worker_id 隔离）
- 生成测试数据时建议把 ID 固定到 `9001+` 段位以避免与真实雪花 ID 冲突；如需"真实风格"再用本 Skill

---

## 硬约束

1. 禁用 Bash —— 仅用 PowerShell 调 python
2. 生成结果**不**写回任何文件，由调用方自行决定用途
