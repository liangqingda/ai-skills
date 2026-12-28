---
title: Task 继承调用方隔离，重活要显式切走
impact: CRITICAL
impactDescription: 避免主 actor 被同步计算占满
tags: concurrency, task, actor, isolation, nonisolated
---

## Task 继承调用方隔离，重活要显式切走

**Impact: CRITICAL**

`Task { }` 不切线程，它继承创建处的 actor 隔离。在 `@MainActor` 的视图或模型里开 `Task`，块内的同步代码照样占主线程——界面卡顿常从这里来。

**Incorrect（以为 Task 就是后台）:**

```swift
@MainActor
func export() {
  Task {
    let decoded = decodeAll(files)   // 同步解码，仍在主 actor
    images = decoded                 // 界面在这期间完全没响应
  }
}
```

**Correct（重活写进 @concurrent 函数，只把结果带回来）:**

```swift
@concurrent
func decodeAll(_ files: [URL]) async throws -> [Decoded] {
  try files.map { try decode($0) }
}

@MainActor
func export() {
  Task {
    let decoded = try await decodeAll(files)   // 真的在并发线程池上跑
    images = decoded
  }
}
```

**版本差异（写之前必须确认）：** Swift 6.2 起 `nonisolated` 的 `async` 函数默认跟随调用方隔离（`nonisolated(nonsending)`），要不继承调用方就得写 `@concurrent`；6.1 及以前相反，`nonisolated async` 本来就会切走。先 `swift --version`，再看项目的并发相关构建设置，别照抄旧文章的结论。

Reference: [Task](https://developer.apple.com/documentation/swift/task)、[SE-0461](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0461-async-function-isolation.md)
