---
name: best-nodejs-code
description: Build production-ready Node.js backend services with Express, implementing middleware patterns, error handling, authentication, database integration, and API design best practices. Use when creating Node.js servers, REST APIs, or microservices architectures.
---

# Node.js Backend Patterns

Comprehensive guidance for building scalable, maintainable, and production-ready Node.js backend applications with modern frameworks, architectural patterns, and best practices.

## When to Use This Skill

- Building REST APIs
- Creating microservices with Node.js
- Implementing authentication and authorization
- Designing scalable backend architectures
- Setting up middleware and error handling
- Integrating databases (SQL and NoSQL)
- Building real-time applications with WebSockets
- Implementing background job processing

## Detailed patterns and worked examples

Detailed pattern documentation lives in `references/details.md`. Read that file when the navigation tier above is insufficient.

## Best Practices

1. **Use TypeScript**: Type safety prevents runtime errors
2. **Implement proper error handling**: Use custom error classes
3. **Validate input**: Use libraries like Zod or Joi
4. **Use environment variables**: Never hardcode secrets
5. **Implement logging**: Use structured logging (Pino, Winston)
6. **Add rate limiting**: Prevent abuse
7. **Use HTTPS**: Always in production
8. **Implement CORS properly**: Don't use `*` in production
9. **Use dependency injection**: Easier testing and maintenance
10. **Write tests**: Unit, integration, and E2E tests
11. **Handle graceful shutdown**: Clean up resources
12. **Use connection pooling**: For databases
13. **Implement health checks**: For monitoring
14. **Use compression**: Reduce response size

## 写接口的来源校验

- 严格同源比较协议、主机与端口。部署在反向代理后时，外部源应来自可信配置或经过验证的代理信息。
- HTTP/2 的请求主机可能在 `:authority`，HTTP/1.1 通常在 `Host`。校验代理信任边界，拒绝未经验证的转发头。
- 来源白名单按完整 origin 匹配。主机白名单与来源白名单分别定义，部署时核对实际入口。
- 浏览器写接口结合认证方式评估 CSRF 防护，并明确缺失或 `null` Origin 的处理策略。

## 危险操作与批量执行

- 对结构化输入按语法层级和实际执行行为校验。关键字出现在字符串、注释或子查询中时，不能据此推断外层操作已受限。无法可靠判定的危险操作应拒绝，或走明确的确认流程。
- 需要确认时，服务端必须验证非空确认凭据。预览与执行共用校验，覆盖绕过界面直接调用的情况。
- 批量操作先确定原子性边界。无法共用事务的操作应提前拒绝混批，或明确返回逐项结果与部分成功状态。测试中覆盖中途失败和回滚。

## 测试

覆盖输入校验、权限边界、失败回滚和资源释放。默认测试使用隔离的依赖替身，真实数据库测试显式启用并使用专用库。
