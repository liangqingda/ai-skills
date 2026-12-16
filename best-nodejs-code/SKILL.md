---
name: best-nodejs-code
description: Use when designing, implementing, or reviewing Node.js backend services, APIs, server modules, database access, security, reliability, and tests.
---

# Node.js 后端开发实践

适用于 Node.js 服务端开发和代码审查。先识别运行环境、部署方式、数据边界和项目已有约定，再选择适用实践。

## 使用方式

- 先阅读项目规则、入口、现有模块和测试，沿用已建立的技术栈。
- 按变更范围查阅下列参考文件。涉及数据库或安全边界时必须检查对应章节。
- 从正确性、权限、数据完整性和故障恢复入手，按风险排序处理问题。
- 小型本地服务优先采用简单的模块与显式依赖组装。按实际需要引入中间件、队列或缓存。
- 修改行为时同步测试与文档。审查结论说明位置、触发条件、影响和验证方式。

## 参考索引

| 场景 | 文件 |
| --- | --- |
| 模块边界、依赖方向、服务拆分 | [架构](references/architecture.md) |
| TypeScript、异步代码、配置与资源生命周期 | [代码质量](references/code-quality.md) |
| HTTP 契约、认证授权、输入与来源校验 | [API 与安全](references/api-security.md) |
| 查询、事务、并发、迁移 | [数据库](references/database.md) |
| 超时、重试、任务、缓存与关闭 | [可靠性](references/reliability.md) |
| 日志、指标、健康检查 | [可观测性](references/observability.md) |
| 测试分层与验证 | [测试](references/testing.md) |

## 交付检查

- 检查失败路径、权限边界和资源释放。
- 执行项目适用的类型检查、静态检查和测试，说明未验证的部分。
