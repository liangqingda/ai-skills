# 架构与可靠性

工程约定层。`rules/` 管「这一行怎么写」，本文管「这个类型该归谁、这个目录该不该存在、这次改动怎么算完」。细则按项目自己的 `AGENTS.md` / `docs/` 为准，本文给缺省判据。

## 状态所有权

一份状态只有一个持有者，其它地方要么传值、要么通过它的方法改。

| 状态种类 | 持有者 | 谁能改 |
| --- | --- | --- |
| 业务真源（列表、当前选中、播放态） | 一个 `@MainActor @Observable` 模型 | 只经该模型的方法 |
| 用户偏好 | 独立的设置模型 + 存储层 | 只经设置面板与模型 API |
| 跨启动进度（阅读位置、播放进度） | 独立的进度存储 | 由业务模型在离开时落盘 |
| 只影响这一帧的临时状态（hover、拖拽值、草稿） | 视图自身 `@State` | 视图 |

- 视图不另存一份「显示用副本」，派生值现算；贵的派生值缓存在模型里，按输入做键。
- 状态的创建与销毁要能说清时机：谁在什么条件下重置它。多窗口应用里「每个窗口一份」还是「全局一份」必须先定，再写代码。
- 互斥状态用可辨识联合（`enum State { case idle, loading, failed(Error), ready(Document) }`），不要用三个互相约束的 `Bool`。

## 并发边界

- 主 actor 只做界面与轻量计算；磁盘、解码、解析、网络在 `actor`、`@concurrent` 函数或独立 `Task` 里。
- 被视图读的类型标 `@MainActor`；跨隔离域只传值类型或 `Sendable` 类型，传对象就说明边界画错了。
- 一次加载要能回答三件事：谁启动的、什么时候取消、旧结果晚到怎么办（用请求标识比对，或 `.task(id:)` 自动取消）。
- 不用 `DispatchQueue`、不用 `Timer` 排逻辑；周期性 UI（时钟、计时）用 `TimelineView` 或 `Task` 循环。
- 严格并发打开后，`@unchecked Sendable` 与 `nonisolated(unsafe)` 都要在声明处写理由，并核对同步手段。

## 平台分层

iOS 与 macOS 共用一个 App 时，把「能力」和「实现」分开：

```
App ──▶ 业务模块（Core/…）──▶ Ports ◀── PlatformMacOS / PlatformIOS
```

- 业务模块只认识 `Ports` 里的协议，协议本身不出现平台类型（`NSWindow`、`UIViewController`、`AppKit`、`UIKit`）。
- 业务模块里出现 `#if os(...)` 就算错：这是「能力差异」没被抽成协议。
- 每个端口协议在两个平台各有且只有一份实现，缺一边编译期或校验脚本就要拦住。
- 视图型端口允许用 `AnyView` 抹平返回类型（见 `rules/render-no-anyview`），别在别处再开口子。
- 两个平台实现不许互相 import、不许互相复制代码；重复出现就说明这段该上提到业务层。

新增一个类型先问：它需要知道平台吗？需要 → 协议进 `Ports`、实现进两个 `Platform*`；不需要 → 进对应业务目录。答不上来，说明还没拆干净。

## 文件与排版

数值只有三处写：`.swift-format`（工具读）、规范文档的表格（人读）、校验脚本（机械查）。只改一处就应当失败。

| 项 | 口径 |
| --- | --- |
| 缩进 | 2 空格，不用 Tab |
| 行宽 | 80 列，按字符算（按字节算会把中文注释压到二十几列） |
| 花括号 | 同行开（K&R），`else` / `catch` 不换行 |
| 折行 | 参数一行一个，闭合括号单独一行；续行只加一级缩进，不手工对齐冒号与括号 |
| 尾逗号 | 多行数组、多行参数表保留尾逗号 |
| 空行 | 类型之间 1 行；类型内按「属性 → init → public → private」分段；不连空两行 |

- 一文件一类型，文件名 = 类型名，两者 PascalCase；>300 行该拆，拆出去的部分必须自成一个概念。
- 目录按职责 PascalCase，不建 `Views` / `Components` / `Utils` / `Helpers`。
- `import` 分组：系统与框架（组内字母序）→ 空行 → `@testable import`（末位）。
- 注释写「为什么」与「不这么写会怎样」；对外 API 用 `///`，实现理由用 `//`；`TODO` 带阶段号。
- 排版交给工具（`swift-format` 或项目的 `bin/format`），不手工对齐列。

## 构建严格项

| 项 | 口径 |
| --- | --- |
| 语言模式 | Swift 6 语言模式，`SWIFT_STRICT_CONCURRENCY = complete` |
| 警告 | 视为错误，新代码不许留警告；确要忽略的参数写 `_` |
| 弃用 API | 不新增弃用调用；动到的地方顺手迁（见 `api-*` 规则） |
| 类型兜底 | 不用 `Any` / `AnyObject` 当兜底类型 |
| 强制解包 | 禁 `!` / `try!` / `as!`（见 `code-no-force-unwrap`） |

## 依赖准入

默认零第三方依赖。新增要写清：系统框架为什么不够（具体到 API 名）、替代方案试过什么、体积与启动代价、维护状态与许可、只许在哪些目录 `import`。版本用 SPM 钉住，`Package.resolved` 进仓库。同一能力只有一个依赖。

## 测试与验证

- 优先覆盖：状态转换（`enum State` 的每条边）、解析与渲染分派、端口契约、失败恢复（读盘失败、解码失败、取消）。
- 能纯函数化的判断（路由解析、排序规则、路径归一）提出来单测，不靠起界面。
- 性能类改动给两次测量：改前、改后，仪器与场景写清。
- 跑 `xcodebuild test` 或项目自己的 `bin/check`；没跑的项在交付说明里写「未验证」及原因，不写成已通过。

## 提交前自检

1. 新状态有没有第二个持有者？派生值是不是被存起来了？
2. 每个跨隔离域的调用点：谁在等、会不会互相覆盖、取消路径在哪？
3. 每个 `body` 里有没有解析、IO、排序、建索引？
4. 每个 `ForEach` 的 id 在数据变化后还是同一个吗？
5. 图标按钮、固定字号、大位移动画这三处无障碍过了吗？
6. 有没有新增 `!` / `try!` / `as!` / 弃用 API / 新依赖？
7. 排版与结构段跑过校验了吗？跑了哪条命令、结果如何？

参考 [Concurrency](https://developer.apple.com/documentation/swift/concurrency)、[Model data](https://developer.apple.com/documentation/swiftui/model-data)、[Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines)。
