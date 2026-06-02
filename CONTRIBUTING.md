# 贡献指南

感谢你对本 SDD 框架的关注。本项目以**流程与提示词**为主体（markdown 为主，少量 Python/PowerShell 脚本），欢迎以下形式的贡献：

## 可贡献的方向

- **流程改进**：`.sdd/workflows/*.md`、`.sdd/*-protocol.md` 中的步骤、门控、约束的优化
- **Agent / Skill 增强**：`.claude/agents/*.md`、`.claude/skills/*` 的能力完善
- **示例补全**：`.spec/examples/`（规格文档示例）、`examples/modules/`（各技术栈的 `.claude` 规则示例）新增或改进
- **实战数据**：把你用本框架真实落地的项目数据（规模、周期、质量收益）补充到 README 的「实战验证」一节
- **Bug 反馈与文档勘误**

## 提交规范

本框架自身也用约定式提交（见根 `.claude/CLAUDE.md` 第八节）：

```
<type>(<scope>): <subject>

type: feat | fix | refactor | docs | chore
```

例：`docs(readme): 补充 Go 后端实战数据`、`feat(workflows): dev 流程增加端到端验收门控`。

## 流程

1. Fork 仓库并基于 `main`（或默认分支）创建改动
2. 保持改动聚焦，一个 PR 只做一件事
3. 涉及流程文件改动时，按 `.sdd/sync-protocol.md` 同步所有受影响的引用文件（这正是本框架强调的「文档同步」实践）
4. 提交 PR，说明动机与影响范围

## 行为准则

请保持友善、就事论事。提交即表示你同意以本项目的 [MIT 许可证](LICENSE) 授权你的贡献。
