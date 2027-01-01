---
name: best-swift-code
description: Client-side Swift and SwiftUI engineering guide — Swift 6 concurrency boundaries, state ownership, view rendering cost, modern API migration, accessibility, and cross-project file/format conventions. Use when writing, reviewing, or refactoring SwiftUI apps for iOS/macOS, deciding who owns state or where an actor boundary goes, migrating deprecated APIs, adding a dependency, or running a final self-review. 触发：Swift、SwiftUI、actor、@Observable、视图性能、弃用 API、依赖、代码审查。
metadata:
  author: lqd (grounded in Apple docs; ideas from emilkowalski/write-swift and twostraws/swiftui-pro)
  version: "1.0.0"
---

# Swift 与 SwiftUI 代码实践

面向 iOS / macOS 的客户端 SwiftUI 代码：写、改、审都用这一份。服务端 Swift（Vapor）、UIKit 优先的工程、Objective-C / C++ 互操作不在范围内。

## 使用方式

- 先读项目自己的 `AGENTS.md`、`docs/`、`.swift-format`；项目约定与本文件冲突时**以项目为准**，本文件是缺省判据。
- 一次改动先确认三件事：状态归谁、哪条 actor 边界、这行代码跑在哪个线程。其余规则按改动范围按需读 `rules/`。
- 工程层约定（状态所有权、并发边界、分层与边界、文件与排版、依赖准入、验证）读 [`references/architecture-and-reliability.md`](references/architecture-and-reliability.md)，规则文件不复述。
- 每个规则文件是「判据 + 错误写法 + 正确写法」，只读命中的那几条，不要整目录通读。

## 一条贯穿的判断

**默认取最简、最静态、单线程的方案；要引入并发、引用语义、逃逸闭包、`AnyView` 这类「动性」，必须能指出理由。** 说不出理由就是还没到需要它的地方。

版本基线：Swift 6 语言模式（严格并发）＋ iOS 26 / macOS 26 SDK。写具体 API 前先 `swift --version` 与看项目的部署目标，别把高版本 API 用到低部署目标上。

## 规则分类

| 优先级 | 分类 | 影响 | 前缀 |
| --- | --- | --- | --- |
| 1 | 并发与隔离 | CRITICAL | `concurrency-` |
| 2 | 状态与数据流 | HIGH | `state-` |
| 3 | 视图与渲染成本 | HIGH | `render-` |
| 4 | 现代 API 迁移 | MEDIUM | `api-` |
| 5 | 无障碍与平台规范 | MEDIUM | `a11y-` |
| 6 | 语言与内存热路径 | MEDIUM | `perf-` |
| 7 | 文件与代码形态 | LOW | `code-` |
| 8 | 依赖准入 | LOW | `deps-` |

## 快速索引

### 1. 并发与隔离（CRITICAL）

- `concurrency-mainactor-ui` — 界面读写的状态标 `@MainActor`
- `concurrency-task-inherits-actor` — `Task {}` 继承调用方隔离，重活要显式切走
- `concurrency-structured` — `async let` / `TaskGroup` 替手搓并发
- `concurrency-unchecked-sendable` — `@unchecked Sendable` 必须自带同步并写理由
- `concurrency-no-dispatchqueue` — 不混 GCD，计时与延后交给可取消的 `Task`

### 2. 状态与数据流（HIGH）

- `state-observable-model` — `@Observable` 替 `ObservableObject` + `@Published`
- `state-owned-vs-passed` — 拥有 `@State`、传入 `@Bindable`/`@Binding`、只读传值
- `state-single-source` — 一份状态一处真源，视图不另存显示副本
- `state-derived-not-stored` — 派生值现算，不写回 `@State`
- `state-cheap-initializer` — `@State` 初始值每次 `init` 都会求值，重活别放这里

### 3. 视图与渲染成本（HIGH）

- `render-split-subviews` — `body` 只搭结构，内容拆子视图
- `render-no-anyview` — 用 `@ViewBuilder` 而不是 `AnyView`
- `render-stable-identity` — `ForEach` 的身份必须稳定
- `render-lazy-containers` — 长列表用 `List` / `LazyVStack`
- `render-no-work-in-body` — `body` 里不解析、不 IO、不排序

### 4. 现代 API 迁移（MEDIUM）

- `api-foregroundstyle` — `foregroundStyle` 替 `foregroundColor`
- `api-navigationstack` — `NavigationStack` / `NavigationSplitView` 替 `NavigationView`
- `api-onchange-two-params` — `onChange` 用两参新签名
- `api-task-modifier` — `.task` 替 `onAppear` 里起 `Task`
- `api-avoid-uikit-detour` — 能纯 SwiftUI 就不套 `UIViewRepresentable`
- `api-system-control-first` — 系统有现成控件就用，不自己拼容器仿外观（菜单用 `Menu`）

### 5. 无障碍与平台规范（MEDIUM）

- `a11y-icon-button-label` — 图标按钮必须有无障碍名称
- `a11y-dynamic-type` — 文字跟随 Dynamic Type，不写死字号
- `a11y-reduce-motion` — 大位移动画尊重「减弱动态效果」

### 6. 语言与内存热路径（MEDIUM）

- `perf-set-map-lookups` — 重复查找用 `Set` / `Dictionary`
- `perf-value-semantics` — 默认 `struct`，共享可变状态收口到一处
- `perf-autoreleasepool-loop` — 循环里大批桥接对象用 `autoreleasepool`
- `perf-measure-first` — 先用 Instruments / 计时量出来再优化

### 7. 文件与代码形态（LOW）

- `code-one-type-per-file` — 一个文件一个类型，文件名 = 类型名
- `code-purpose-directories` — 目录按职责命名，不建 `Views` / `Utils`；约 20 个文件或 1200 行按概念分家
- `code-no-force-unwrap` — 禁 `!`、`try!`、`as!`
- `code-guard-early-return` — `guard` 先行，嵌套不超过两层
- `code-comments-why` — 注释写「为什么」，不写「做了什么」

### 8. 依赖准入（LOW）

- `deps-zero-default` — 默认零第三方依赖，新增要写准入理由

## 审查输出格式

按文件列问题，每条给「位置 + 违反了哪条规则 + 前后对比」，只报真问题，不凑数。最后按影响排序给 3 条以内的优先动作。

```
Sources/Player/PlayerPool.swift:42 违反 concurrency-mainactor-ui
  原因：界面读的播放态在非隔离类里被后台任务写
  改法：类标 @MainActor，后台只把解码结果交回
```

## 与上游的关系

- 结构（分类 + 前缀 + 单条规则文件）取自 `best-react-code`；「渐进式披露」这条主线取自 `emilkowalski/write-swift`；审查维度（弃用 API、数据流、导航、无障碍、性能）参考 `twostraws/swiftui-pro`。
- 规则正文按 Apple 官方文档重写并落到 iOS 26 / Swift 6 的现状，不含上游原文；上游技能未覆盖的工程约定层（文件形态、排版数值、平台分层、依赖准入、验证）放在 `references/`，来源是本机 `berth`、`markdown` 两个 SwiftUI 仓库的实际做法。
