---
title: 用 @ViewBuilder 而不是 AnyView
impact: HIGH
impactDescription: 保留结构身份，减少重算与分配
tags: render, anyview, viewbuilder, identity
---

## 用 @ViewBuilder 而不是 AnyView

**Impact: HIGH**

`AnyView` 抹掉具体类型，SwiftUI 失去结构身份：无法按类型 diff，只能整体替换，还会多一次装箱。分支出不同视图用 `@ViewBuilder`，泛型出 `some View`。

**Incorrect（AnyView 返回不同分支）:**

```swift
func content() -> AnyView {
  if let error {
    return AnyView(ErrorView(error: error))
  }
  return AnyView(DocumentList(documents: documents))
}
```

**Correct（@ViewBuilder 保留真实类型）:**

```swift
@ViewBuilder
var content: some View {
  if let error {
    ErrorView(error: error)
  } else {
    DocumentList(documents: documents)
  }
}
```

**例外（必须写理由）：** 为了让 `Core` 里不出现 `#if os`，端口协议可以返回 `AnyView` 抹平平台实现——这类切换频率低、位置固定。写在别处、或在滚动行里用 `AnyView`，都属于拿性能换省事。用 `AnyView` 的地方在注释里写一句「为什么必须是它」。

Reference: [AnyView](https://developer.apple.com/documentation/swiftui/anyview)
