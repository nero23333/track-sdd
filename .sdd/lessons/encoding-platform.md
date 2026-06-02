---
category: encoding-platform
display_name: 编码 & 平台
triggers:
  keywords: [UTF-8, GBK, 编码, 乱码, charset, Content-Type, Windows, curl, 中文, 平台差异, PowerShell, Git Bash, locale, Jackson, embedding, query, Invoke-RestMethod, Invoke-WebRequest, StreamReader, BOM]
  file_paths: []
  module_hints: []
  task_types: [dev, bugfix]
  testing_context: true
---

# 编码 & 平台 经验教训

> 累积超过 15 条时考虑拆分子主题。
> **特殊**：`testing_context: true` 表示**任何模块的测试 / 调试场景**都应加载本分类（如 curl 测试、调试中文字符串等）。

---

## [framework / PowerShell UTF-8 请求侧]

- **状态**：✅ 有效
- **现象**：AI 直接发 HTTP 请求测试接口时，PowerShell `Invoke-RestMethod` 默认用系统 ANSI（中文 Windows = GBK）序列化字符串 body，后端按 UTF-8 解码导致中文乱码或解析报错
- **教训**：PowerShell 调外部 HTTP 时不能让它"自动"序列化字符串 body，必须手工转 UTF-8 字节流再传给 `-Body`
- **下次怎么做**：
  - 所有 HTTP 接口测试统一走 `api-test` Skill（封装了 UTF-8 字节流 + `charset=utf-8` Content-Type）
  - 不要再让 Coordinator / TestAgent 直接 `Invoke-RestMethod`
  - 必须手工写时模板：
    ```powershell
    $bodyJson = $body | ConvertTo-Json -Compress -Depth 10
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($bodyJson)
    Invoke-RestMethod -Uri $url -Method POST -Body $bytes `
      -ContentType "application/json; charset=utf-8" -Headers $headers
    ```

## [framework / PowerShell 响应解码]

- **状态**：✅ 有效（与"PowerShell UTF-8 请求侧"对称的硬约束）
- **现象**：验收脚本调 `Invoke-RestMethod` 拿 GET 响应，中文 description / tags 字段 mojibake → 与脚本内中文常量比对全失败，AC 误判 FAIL。后端实测正确，只是脚本侧编码假阴
- **根因**：PowerShell 5.1 的 `Invoke-RestMethod` 对 HTTP 响应解码：Content-Type 头含 `charset=UTF-8` 才用 UTF-8；不含或大小写 fallback 到 ISO-8859-1，UTF-8 字节按 Latin-1 解码 → mojibake。与请求侧的 GBK 序列化是**对称问题**，不能只防一边
- **教训**：脚本读响应中文时必须自管解码 —— 用 `[System.Net.HttpWebRequest]` + `StreamReader([System.Text.Encoding]::UTF8)`，不能让 Invoke-RestMethod "自动"返回 string
- **下次怎么做**：
  - 任何 .ps1 脚本要断言响应中文字段，必须用 `HttpWebRequest + StreamReader(UTF8)` 拿原始字节后 ConvertFrom-Json
  - api-test Skill 已封装该模式，优先调 Skill 不自写
  - Login / 仅含 ASCII token 的响应可保留 Invoke-RestMethod（无中文风险）
  - 控制台输出中文显示乱码：脚本顶部加 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` + `$OutputEncoding = [System.Text.Encoding]::UTF8`

## [framework / .ps1 文件保存编码]

- **状态**：✅ 有效
- **现象**：TestAgent 用 Write 工具写 .ps1 验收脚本，默认 UTF-8 无 BOM。用户运行报 "字符串缺少终止符: '。"，中文字符显示 "鍚?"。脚本文件没毛病，是 PowerShell 5.1 读文件用 GBK 解码 UTF-8 字节 → 中文 mojibake → 引号配对失败
- **根因**：PowerShell 5.1 读 .ps1 时若文件无 BOM，按系统 ANSI（中文 Windows = GBK）解码；UTF-8 字节按 GBK 解码必然乱；一旦中文引号被乱码切断，parser 就报"字符串缺少终止符"
- **教训**：含中文的 .ps1 文件**必须** UTF-8 with BOM 写入。Write 工具默认编码不可靠，需显式 `[System.IO.File]::WriteAllText($path, $content, [System.Text.UTF8Encoding]::new($true))` 强制 BOM
- **下次怎么做**：
  - AI 写任何含中文的 .ps1 必须 UTF-8 with BOM（头 3 字节 `EF BB BF`）
  - 写完自检：`[System.IO.File]::ReadAllBytes($path)[0..2]` 应为 `239 187 191`
  - 不含中文的 .ps1 用无 BOM 也行，但统一带 BOM 不出错
  - .java 文件**禁止**加 BOM（javac 部分版本会 choke）；.ps1 必须 BOM —— 两者反向，别搞混

## [framework / 禁用 Bash]

- **状态**：✅ 有效
- **现象**：AI 调 Bash 工具失败后常会"聪明地"改成 PowerShell 重试，导致同一命令两种 shell 都跑过、错误信息混杂、调用链不可复现
- **教训**：Windows 项目下 Bash / PowerShell 的差异（`/dev/null` vs `$null`、`$VAR` vs `$env:VAR`、`&&` 不可用等）会让 AI 不停"翻译"命令；与其放任 AI 试错，不如直接禁用 Bash
- **下次怎么做**：
  - 框架强约束：所有 shell 操作走 PowerShell，DevAgent / WalkthroughAgent 不携带 Bash 工具
  - ReviewAgent / TestAgent 工具列表中 Bash 改为 PowerShell
  - workflow 示例中所有 `cd xxx && yyy` 改为 `Set-Location xxx; yyy`
