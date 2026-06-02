---
name: db-query
description: Read-only MySQL query helper. SELECT / SHOW / DESCRIBE only — write operations (INSERT / UPDATE / DELETE / DDL / TRUNCATE) are refused and returned as SQL scripts for the user to run manually. Reads connection from .sdd/db-credentials.md. Runs Python (pymysql) via PowerShell.
---

# db-query — 数据库只读查询 Skill

> **只查不写**。任何 INSERT / UPDATE / DELETE / DDL / TRUNCATE 必须由用户手动执行，本 Skill 只负责"产出可执行 SQL 文本"返回给调用方。
> 用于：Coordinator 在 workflow 步骤 8 / 10 评估"测试数据是否就绪"、TestAgent 在测试前查 DB 状态、bugfix 流程查现场数据。

---

## 调用约定

| 字段 | 说明 |
|------|------|
| `mode` | `query`（执行查询）/ `script`（输出写操作 SQL 给用户） |
| `sql` | mode=query 时：SELECT/SHOW/DESCRIBE 语句；mode=script 时：要让用户执行的写 SQL |
| `output_path` | 结果写入路径（推荐 `.spec/<flow>/<name>/db-snapshots/<timestamp>.md`） |

返回：一行摘要 + 文件路径。

---

## 执行

### 模式 1：查询

```powershell
python <skill_dir>\db_query.py query --sql "SELECT * FROM tb_order WHERE id=9001" --out "<output_path>"
```

脚本内做 SQL 白名单校验：

```python
ALLOWED_PREFIXES = ("SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN")
```

任何写操作关键字 → 拒绝执行 + 返回非零 exit code。

### 模式 2：脚本输出

```powershell
python <skill_dir>\db_query.py script --sql "INSERT INTO tb_order ..." --out "<output_path>"
```

把传入 SQL 包装成"用户执行清单"写到 `output_path`（带使用说明 + 复制按钮提示），**不连接 DB**。

---

## 连接配置

读 `.sdd/db-credentials.md`（已 gitignore，首次缺失时调用方需要先提示用户创建）：

```yaml
host: 127.0.0.1
port: 3306
user: root
password: <local-only>
database: <YOUR_DATABASE>
charset: utf8mb4
```

**charset 必须 utf8mb4**（避免中文字段乱码）。

---

## 输出文件格式

```markdown
# DB 查询快照

**时间**：YYYY-MM-DD HH:mm
**SQL**：```sql
SELECT * FROM tb_order WHERE id=9001
```

## 结果

| id | status | customer_id | ... |
|----|--------|-------------|-----|
| 9001 | PAID | 9001 | ... |

行数：N
```

写操作脚本模式输出格式：

```markdown
# 待执行 SQL 脚本

> ⚠️ 以下 SQL 含写操作，**请用户手动在数据库客户端执行**，db-query Skill 不自动跑。

```sql
INSERT INTO tb_order ...;
```

执行后请回复 "已执行" 让流程继续。
```

---

## 硬约束

1. 禁用 Bash —— 仅 PowerShell 调 python
2. **绝对禁止**执行任何非 SELECT/SHOW/DESCRIBE/EXPLAIN 语句；白名单在 Python 脚本内强制
3. 结果**写到文件**，不返回全文给调用方
4. **不连接生产库**——`.sdd/db-credentials.md` 应只配本地 / 测试环境
5. 连接失败 / 凭证缺失 → 抛阻塞协议（同 api-test）
6. charset 必须 utf8mb4
