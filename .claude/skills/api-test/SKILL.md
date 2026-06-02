---
name: api-test
description: PowerShell-based HTTP API testing helper. Loads test credentials, obtains token via login, sends requests with proper UTF-8 handling for Chinese payloads, writes structured report to file. Used by TestAgent whenever HTTP verification is needed.
---

# api-test — HTTP 接口测试 Skill

> 供 TestAgent 在任何需要"发请求验证接口"的场景调用。
> **严禁使用 Bash 工具**——所有 HTTP 调用走 PowerShell `Invoke-RestMethod`。

---

## 何时使用

- TestAgent 在 dev / bugfix / refactor 步骤 8（测试引导阶段）或步骤 10（验收阶段）的 API 验证
- TestAgent 跑 epic 端到端测试
- 用户要求"帮我测一下这个接口"——由 TestAgent 中转调用本 Skill

---

## 调用约定

调用方传入：

| 字段 | 说明 |
|------|------|
| `test_targets` | 接口列表：method / path / body / expected |
| `context` | 测试背景说明（可选） |
| `report_path` | 测试报告写入路径（如 `.spec/features/<name>/test-reports/<timestamp>.md`） |

---

## 执行流程

### 第 1 步：读取测试凭证（必做）

Read `.sdd/test-credentials.md`，提取：
- `service_url` / `context_path` / `backend_login_path` / `portal_login_path`
- `token_header` / `token_response_path`

**关键字段缺失或与实际不符** → 抛出阻塞协议（见下），等用户提供后用 Edit 回写。**严禁猜测端点或账号**。

### 第 2 步：服务可达性

PowerShell 单行 ping（不暴露 password 等敏感字段到日志）：

```powershell
try {
  $resp = Invoke-WebRequest -Uri "$serviceUrl$contextPath/<已知端点>" `
    -Method GET -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
  # 200 / 401 / 403 都算服务可达
} catch [System.Net.WebException] {
  # 连接失败 → 抛阻塞要求用户启动服务
}
```

### 第 3 步：登录拿 token

```powershell
$loginBody = @{ username = "superAdmin"; password = "123456" } | ConvertTo-Json -Compress
$loginBytes = [System.Text.Encoding]::UTF8.GetBytes($loginBody)
$loginResp = Invoke-RestMethod -Uri "$serviceUrl$contextPath$backendLoginPath" `
  -Method POST -Body $loginBytes `
  -ContentType "application/json; charset=utf-8"
$token = $loginResp.data   # 按 token_response_path 取值
```

登录失败（code≠200 / token 为空） → 抛阻塞协议。

### 第 4 步：逐个执行测试

对每个 `test_target`：

```powershell
$bodyJson = $target.body | ConvertTo-Json -Compress -Depth 10
$bodyBytes = [System.Text.Encoding]::UTF8.GetBytes($bodyJson)   # 关键：UTF-8 字节流，避免 GBK
$headers = @{ $tokenHeader = $token }   # $tokenHeader 来自 test-credentials.md 的 token_header
try {
  $resp = Invoke-RestMethod -Uri "$serviceUrl$contextPath$($target.path)" `
    -Method $target.method -Body $bodyBytes -Headers $headers `
    -ContentType "application/json; charset=utf-8"
  # 对照 expected 判定 ✓ / ⚠ / ❌
} catch {
  # 记录失败详情，继续下一个（除非认证失败）
}
```

**中文 UTF-8 关键约束**：
- **必须**用 `[System.Text.Encoding]::UTF8.GetBytes($json)` 转字节流再传给 `-Body`
- **必须**设置 `-ContentType "application/json; charset=utf-8"`
- 不要让 PowerShell 自动序列化字符串（默认会用系统 ANSI 编码 = GBK）

### 第 5 步：写测试报告到文件

不把全文返回给 Coordinator，**写入** `report_path`：

```markdown
# 接口测试报告

**测试时间**：YYYY-MM-DD HH:mm
**测试范围**：<test_targets 摘要>
**上下文**：<context>

## 结果

| # | 接口 | 方法 | 预期 | 实际 | 结论 |
|---|------|------|------|------|------|
| 1 | /api/xxx | POST | code=200 | code=200, data.id=1001 | ✓ |
| 2 | /api/zzz | PUT | code=200 | code=500 | ❌ |

## ❌ 失败详情

### 接口 2：PUT /api/zzz
- 请求：[完整 URL / Headers / Body]
- 响应：status=500, body=[完整响应]
- 初步判断：[简要分析]

## 总结
通过：N / 失败：M / 总计：N+M
```

返回调用方仅一行摘要 + 文件路径：

```
api-test: 通过 N / 失败 M，详见 <report_path>
```

---

## 阻塞协议（按 Coordinator 输出契约）

遇到需要用户干预时，**不直接对话**，返回结构化阻塞体给调用方（Coordinator 或 TestAgent）：

```yaml
⏸ BLOCKED
reason: 服务未启动 / 登录失败 / 凭证缺失
need_from_user: <具体需要用户做什么>
resume_with: <用户回复什么内容后可继续>
detail_file: <可选，详情写入路径>
```

由 Coordinator 转述给用户、收到回复后用 `resume_payload` 重新调用本 Skill。

---

## 硬约束

1. **禁用 Bash 工具**——所有 HTTP 操作走 PowerShell
2. **不做数据库写操作** —— INSERT / UPDATE / DELETE / DDL 必须输出 SQL 让用户执行
3. **不修复 Bug**——只报告
4. 报告必须**写到文件**，不返回全文给调用方
5. 凭证缺失 → 阻塞 + 用 Edit 回写 `.sdd/test-credentials.md`，**严禁猜测**
6. 中文请求体必须用 UTF-8 字节流（见第 4 步），违反此条 → 拒绝执行
7. 认证失败（401 / token 空）→ 立即抛阻塞，不继续测试
