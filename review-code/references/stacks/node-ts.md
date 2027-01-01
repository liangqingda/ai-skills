# Node / TypeScript 服务端

## 识别

`package.json` 里有 express / fastify / koa / nest / hono / prisma / drizzle，且代码跑在 Node（不是浏览器 bundle）。

## 先加载

- 规则判据：`best-nodejs-code`（分层、错误处理、配置、异步边界）；有 SQL 或 ORM 时叠 `best-postgres-practices`；依赖与命名叠 `best-dependencies`、`best-naming`。
- 与前端共享代码的 monorepo：跨端共享部分另按 `best-reuse-boundaries` 判边界。
- 先读 `tsconfig.json`、`eslint.config.js`、`package.json` 的 `scripts`、`.env.example`、部署编排（Dockerfile / compose / k8s 清单）。

## 命令

| 目的 | 命令 |
| --- | --- |
| 类型 | `npx tsc --noEmit` |
| 检查 | `npx eslint .` |
| 测试 | `node --test` / `npm test`（先看 `scripts` 里真实命令） |
| 依赖面 | `npm audit --omit=dev`、`npm ls --depth=0` |
| 锁文件 | 确认 `package-lock.json` / `pnpm-lock.yaml` 已提交且与清单一致 |

## 高危信号

### bug
- 异步边界：`async` 回调里抛错无人接（事件监听、`setInterval`）；`forEach` 里 `await` 实际没等待；未处理的 promise rejection 导致进程退出策略不明。
- 请求处理：未捕获的 `throw` 落到默认 500 且泄露堆栈；body 未限大小；未设超时（下游挂住占满连接）。
- 输入校验只在前端；`req.body` 直接进 ORM / `JSON.parse` 无 try。
- 并发写同一记录无事务 / 无唯一约束兜底；重试放大（客户端 + 网关双重试）。
- 进程与状态：模块级可变全局在 cluster / 多 worker 下各自一份（限流、缓存、任务锁失效）。
- 定时任务与队列：重复投递未做幂等；任务失败无重试上限与死信。
- 文件与路径：用户输入拼路径（穿越）；`__dirname` 与 ESM 的 `import.meta.url` 混用导致路径错。
- 关闭流程：`SIGTERM` 未优雅关闭（连接池、队列消费者、定时器）。

### 性能与内存
- 事件循环阻塞：大 JSON 序列化、正则灾难回溯、同步 `fs` / `crypto` 在请求路径、CPU 密集循环。
- 循环里查 DB / 发 HTTP（N+1）；`Promise.all` 无并发上限。
- 无界：内存缓存、`req` 上挂大对象、全量 `findAll()`、日志缓冲。
- 流式缺失：大响应整体 `readFileSync` 后返回；上传全进内存。
- 连接池大小与实例数配比不当；`keepAlive` 缺失导致 TIME_WAIT 堆积。
- 内存泄漏：全局监听器累加、`Map` 缓存不淘汰、闭包持有大对象、未 `removeAllListeners`。

### 架构
- 路由层写业务、服务层直接拼 SQL、仓储层返回 DAO 实体给接口。
- 配置：`process.env` 读点散落全仓（应集中到一处校验并导出类型）；缺启动期校验导致运行时 undefined。
- 错误策略不统一：有的返回 `{code}`、有的大写 `Error`、有的抛裸 `Error`。
- 第二份真相：DTO / 校验 schema / DB schema 三处各写一遍且已经不一致。
- 依赖注入缺失导致到处 `import` 单例；跨模块 `../../` 深度引用。
- 可测试性：handler 里直接调真实 DB / 真实第三方；时间与随机未注入。

### 规范
- `tsconfig` 未开 `strict` / `noImplicitAny`；`any` 与 `as` 绕类型。
- 目录按特性分层（`modules/<feature>/{route,service,repo}`）还是按技术类型堆（`controllers/` `services/`）——项目只选一种并保持一致。
- 命名：文件 kebab-case、类型 PascalCase、路由与资源名复数一致。
- 日志：`console.log` 在生产路径；无请求 ID；敏感字段（token、手机号）明文入日志。
- 版本与引擎：`engines` 未声明，`Dockerfile` 基础镜像与 `package.json` 要求不一致。

## 常见误报

- `async` 函数没有 `await`（如直接返回 promise 的转发 handler）不构成问题。
- 单实例本地服务用内存缓存不报无界，除非有用户输入驱动增长。
- 未用 `try/catch` 但框架有统一错误中间件时不报。
