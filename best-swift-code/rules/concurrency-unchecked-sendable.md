---
title: @unchecked Sendable 必须自带同步
impact: HIGH
impactDescription: 消除「编译通过、运行崩」的竞争
tags: concurrency, sendable, actor, unchecked
---

## @unchecked Sendable 必须自带同步

**Impact: HIGH**

`@unchecked Sendable` 不是标注，是承诺：你保证这个类型被多个隔离域同时访问也安全。没有锁、没有不可变性，这个承诺就是假的。

**Incorrect（只为止住编译错误）:**

```swift
final class ThumbnailCache: @unchecked Sendable {
  private var storage: [MediaID: Data] = [:]
  func data(for id: MediaID) -> Data? { storage[id] }
  func store(_ data: Data, for id: MediaID) { storage[id] = data }
}
```

**Correct（一：用 actor，同步交给语言）:**

```swift
actor ThumbnailCache {
  private var storage: [MediaID: Data] = [:]
  func data(for id: MediaID) -> Data? { storage[id] }
  func store(_ data: Data, for id: MediaID) { storage[id] = data }
}
```

**Correct（二：确实要同步读，自己上锁并写理由）:**

```swift
// 上锁的理由：主线程每次滚动都要同步读缓存，await 会打断布局
final class ThumbnailCache: @unchecked Sendable {
  private let lock = NSLock()
  private var storage: [MediaID: Data] = [:]

  func data(for id: MediaID) -> Data? {
    lock.withLock { storage[id] }
  }
}
```

真需要 `@unchecked` 时，理由写在类型声明的上一行注释里；同时检查 `storage` 的每一次读写是否都在锁内。

Reference: [Sendable](https://developer.apple.com/documentation/swift/sendable)
