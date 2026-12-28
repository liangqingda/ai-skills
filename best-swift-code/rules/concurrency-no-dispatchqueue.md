---
title: 不混 GCD，延后交给可取消的 Task
impact: HIGH
impactDescription: 计时与延后能随视图消失一起取消
tags: concurrency, dispatchqueue, task, cancellation, timer
---

## 不混 GCD，延后交给可取消的 Task

**Impact: HIGH**

`DispatchQueue.main.asyncAfter` 的块不可取消、不带 actor 上下文，视图已经消失它还照改状态。Swift 6 里没有理由混用 GCD。

**Incorrect（关不掉的一次性计时）:**

```swift
func flashHint() {
  hintVisible = true
  DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
    hintVisible = false     // 视图没了也执行，无法取消
  }
}
```

**Correct（随 `.task` 生命周期结束，取消时也收尾）:**

```swift
.task(id: hintToken) {
  hintVisible = true
  defer { hintVisible = false }   // 正常结束与被取消都会走到
  try? await Task.sleep(for: .seconds(1.5))
}
```

**跨回主 actor：** 从非隔离代码显式切回时用 `await MainActor.run { }` 或标 `@MainActor`；需要周期性重复的工作用 `Task` 里的循环加 `Task.sleep`，或干脆用 `TimelineView`，仍不要回到 `Timer` + GCD。

Reference: [Task.sleep(for:)](https://developer.apple.com/documentation/swift/task/sleep(for:tolerance:clock:))
