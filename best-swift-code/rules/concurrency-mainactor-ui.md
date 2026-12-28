---
title: 界面读写的状态标 @MainActor
impact: CRITICAL
impactDescription: 消除数据竞争，杜绝「界面读、后台写」
tags: concurrency, mainactor, isolation, observable
---

## 界面读写的状态标 @MainActor

**Impact: CRITICAL**

只要一个状态被视图读，它的写入就必须在主 actor 上，且这个约束要写在类型的声明上，不能靠每个调用点自觉。

**Incorrect（`@unchecked Sendable` 掩盖竞争）:**

```swift
@Observable
final class PlayerPool: @unchecked Sendable {
  var currentID: MediaID?
  var isPlaying = false
}

func warmUp() {
  Task {
    let entry = await library.load()   // 后台线程
    pool.currentID = entry.id          // 与视图读取同时发生
  }
}
```

**Correct（隔离写在声明上，跨线程只交结果）:**

```swift
@MainActor
@Observable
final class PlayerPool {
  var currentID: MediaID?
  var isPlaying = false
}

@MainActor
func warmUp() async {
  let entry = await library.next()   // 等待期间让出主 actor
  pool.currentID = entry.id          // 回到主 actor 再写
}
```

`@MainActor` 标在类上比标在每个方法上更难写错：漏标一个方法，编译器就会在跨线程调用处报错。

Reference: [MainActor](https://developer.apple.com/documentation/swift/mainactor)
