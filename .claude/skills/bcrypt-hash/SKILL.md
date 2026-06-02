---
name: bcrypt-hash
description: BCrypt password hash / verify helper. Used when generating test user data or verifying password fields. Runs a local Python script (requires `bcrypt` package) via PowerShell.
---

# bcrypt-hash — BCrypt 加密 / 校验 Skill

> 常用场景：生成测试数据 SQL 中 `tb_sys_user.password` 字段、验证某个 hash 是否与明文匹配。

---

## 调用约定

### 模式 1：生成 hash

| 字段 | 说明 | 默认 |
|------|------|------|
| `mode` | `hash` | — |
| `plaintext` | 明文密码 | — |
| `rounds` | bcrypt cost factor | 10 |

返回：bcrypt hash 字符串（`$2b$...`）。

### 模式 2：校验

| 字段 | 说明 |
|------|------|
| `mode` | `verify` |
| `plaintext` | 明文 |
| `hash` | 要校验的 bcrypt hash |

返回：`true` / `false`。

---

## 执行

```powershell
# Hash
python <skill_dir>\bcrypt_util.py hash "<plaintext>" --rounds 10

# Verify
python <skill_dir>\bcrypt_util.py verify "<plaintext>" "<hash>"
```

首次使用前若未装包：

```powershell
pip install bcrypt
```

---

## 注意

- Spring Security `BCryptPasswordEncoder` 默认 `strength=10`，与本 Skill 默认 `rounds=10` 兼容；其他后端 / 其他 rounds 配置请按需调整
- bcrypt hash 含随机 salt，同一明文每次生成的 hash 不同，但都能通过 verify
- 测试数据中常用的 `123456` 对应 hash 可以一次生成后写入种子脚本复用

---

## 硬约束

1. 禁用 Bash —— 仅用 PowerShell 调 python
2. **不要**把明文密码写到日志或返回给 Coordinator 上下文（Coordinator 转述用户时不复述明文）
3. 不读写任何其他文件
