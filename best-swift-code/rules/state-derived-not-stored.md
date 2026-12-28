---
title: 派生值现算，不写回 @State
impact: HIGH
impactDescription: 少一份状态就少一类不同步
tags: state, derived, onchange, filter
---

## 派生值现算，不写回 @State

**Impact: HIGH**

能从现有状态算出来的值，不要存。存了就得管初始值、管什么时候重算、管漏更新。

**Incorrect（用 onChange 维护派生值）:**

```swift
@State private var query = ""
@State private var filtered: [Document] = []

var body: some View {
  List(filtered) { doc in Text(doc.title) }
    .searchable(text: $query)
    .onChange(of: query) { _, new in
      filtered = documents.filter { $0.matches(new) }   // 首帧还是空数组
    }
}
```

**Correct（读的时候算）:**

```swift
private var filtered: [Document] {
  query.isEmpty
    ? documents
    : documents.filter { $0.matches(query) }
}

var body: some View {
  List(filtered) { doc in Text(doc.title) }
    .searchable(text: $query)
}
```

**贵的派生值：** 过滤、排序在大数据集上确实可能卡，这时把结果缓存进模型（按 `(输入, 参数)` 做键），而不是缓存成视图里的 `@State`。缓存放模型里，才只有一处需要保证失效。

Reference: [Managing model data in your app](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app)
