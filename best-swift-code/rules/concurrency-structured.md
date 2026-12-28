---
title: 用结构化并发代替手搓任务
impact: HIGH
impactDescription: 取消、错误传播与顺序一次拿到
tags: concurrency, async-let, taskgroup, cancellation
---

## 用结构化并发代替手搓任务

**Impact: HIGH**

多个并发子任务要么用 `async let`（数量固定），要么用 `TaskGroup`（数量不定）。手写 `Task.detached` 加共享变量加 `sleep` 等结果，等于把取消、错误传播和写入顺序全扔了。

**Incorrect（共享可变数组 + sleep 等结果）:**

```swift
func loadAll() async -> [Data] {
  var slots = [Data?](repeating: nil, count: 3)
  for i in 0..<3 {
    Task.detached { slots[i] = try? await fetch(i) }
  }
  try? await Task.sleep(for: .seconds(1))
  return slots.compactMap { $0 }   // 顺序、错误、取消全丢
}
```

**Correct（async let：数量固定）:**

```swift
func loadAll() async throws -> [Data] {
  async let first = fetch(0)
  async let second = fetch(1)
  async let third = fetch(2)
  return try await [first, second, third]
}
```

**Correct（TaskGroup：数量不定，结果自己归位）:**

```swift
func loadAll(_ ids: [Int]) async throws -> [Data] {
  try await withThrowingTaskGroup(of: (Int, Data).self) { group in
    for id in ids {
      group.addTask { (id, try await fetch(id)) }
    }
    var byID: [Int: Data] = [:]
    for try await (id, data) in group {
      byID[id] = data
    }
    return ids.compactMap { byID[$0] }
  }
}
```

组内任务按 id 归位，不依赖完成顺序；父任务取消时整组一起取消，不需要自己写 `isCancelled` 轮询。

Reference: [TaskGroup](https://developer.apple.com/documentation/swift/taskgroup)
