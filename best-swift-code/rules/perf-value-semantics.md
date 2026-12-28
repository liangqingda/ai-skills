---
title: 默认 struct，共享可变状态收口
impact: MEDIUM
impactDescription: 少一类跨处修改引发的 bug
tags: perf, value-semantics, struct, class, cow
---

## 默认 struct，共享可变状态收口

**Impact: MEDIUM**

模型默认用 `struct`：拷贝便宜（写时复制），传参不需要考虑谁在改。只有「确实需要被多处同时修改的那个点」才做成引用类型，并且收口到一处（`@Observable` 类或 `actor`）。

**Incorrect（到处是 class，到处复制状态）:**

```swift
final class Document {
  var id: DocumentID
  var title: String
  var blocks: [Block]
}

// 传进视图后，任何地方都能改它；为了防竞争再加锁、再写同步
```

**Correct（值类型做数据，引用类型做真源）:**

```swift
struct Document: Identifiable, Hashable {
  let id: DocumentID
  var title: String
  var blocks: [Block]
}

@MainActor
@Observable
final class LibraryStore {          // 唯一需要被多处改的地方
  private(set) var documents: [Document] = []
  func rename(_ id: DocumentID, to title: String) { /* 集中改 */ }
}
```

判断标准：这个类型需要「同一份实例被两处同时改」吗？不需要就是 `struct`。用 `class` 只是为了省一次拷贝，通常换来的是别名 bug。

Reference: [Structures and Classes](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/structuresandclasses/)
