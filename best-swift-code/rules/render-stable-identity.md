---
title: ForEach 的身份必须稳定
impact: HIGH
impactDescription: 保住滚动位置、焦点、动画与子视图状态
tags: render, foreach, identity, identifiable
---

## ForEach 的身份必须稳定

**Impact: HIGH**

`ForEach` 靠 id 认「这是我上一帧的那个视图」。id 跟着内容或下标变，SwiftUI 就当成新视图重新创建，状态、动画、滚动位置一起丢。

**Incorrect（下标 / 可变内容当身份）:**

```swift
ForEach(documents.indices, id: \.self) { index in
  DocumentRow(document: documents[index])
}

ForEach(documents, id: \.title) { doc in   // 改名即重建
  DocumentRow(document: doc)
}
```

**Correct（持久标识 + Identifiable）:**

```swift
struct Document: Identifiable {
  let id: DocumentID          // 打开时生成、落盘、跨启动不变
  var title: String
}

ForEach(documents) { doc in
  DocumentRow(document: doc)
}
```

判断依据：这个 id 在内容变化后还是同一个吗？排序、改名、改内容都不该改变它。临时列表（没有持久标识的一次性数据）可以用 `id: \.self`，但那个值本身必须稳定且唯一。

Reference: [ForEach](https://developer.apple.com/documentation/swiftui/foreach)
