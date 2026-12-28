---
title: .task 替 onAppear 里起 Task
impact: MEDIUM
impactDescription: 异步加载随视图出现/消失自动取消
tags: api, task, onappear, cancellation
---

## .task 替 onAppear 里起 Task

**Impact: MEDIUM**

`.onAppear { Task { await load() } }` 起出来的任务不随视图消失取消：来回切页会叠出一串并发加载，旧结果还可能晚到覆盖新结果。

**Incorrect（叠任务、不取消、可能旧覆盖新）:**

```swift
.onAppear {
  Task { await store.load(documentID) }
}
```

**Correct（随出现启动、随消失取消）：**

```swift
.task {
  await store.load(documentID)
}

// 依赖变化时重新加载：id 一变，旧任务先被取消
.task(id: documentID) {
  await store.load(documentID)
}
```

**按钮触发的一次性动作**不属于 `.task` 的场景：在模型里持有句柄，重复点击前先 `cancel()`，或让状态机挡住重复进入。

Reference: [task(priority:_:)](https://developer.apple.com/documentation/swiftui/view/task(priority:_:))
