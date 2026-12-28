---
title: @Observable 替 ObservableObject
impact: HIGH
impactDescription: 视图按读取的属性失效，不再整对象刷新
tags: state, observable, observableobject, published
---

## @Observable 替 ObservableObject

**Impact: HIGH**

`ObservableObject` 的任何一个 `@Published` 变化都会让观察它的整个视图失效；`@Observable` 按视图实际读了哪些属性来失效。新代码用 `@Observable`。

**Incorrect（一处变化、整页重算）:**

```swift
final class LibraryStore: ObservableObject {
  @Published var documents: [Document] = []
  @Published var selectedID: DocumentID?
}

struct LibraryView: View {
  @StateObject private var store = LibraryStore()
  var body: some View { /* 读 documents，但 selectedID 变了也重算 */ }
}
```

**Correct（读什么，变什么才重算）:**

```swift
import Observation

@Observable
final class LibraryStore {
  var documents: [Document] = []
  var selectedID: DocumentID?
}

struct LibraryView: View {
  @State private var store = LibraryStore()
  var body: some View { DocumentList(store: store) }
}

struct DocumentList: View {
  @Bindable var store: LibraryStore   // 传入的 @Observable 用 @Bindable 取绑定
  var body: some View { /* 只读 documents */ }
}
```

迁移时一起换三处：`@StateObject` → `@State`，`@ObservedObject` → `@Bindable`，`@EnvironmentObject` → `@Environment(Type.self)`。

Reference: [Migrating from the Observable Object protocol](https://developer.apple.com/documentation/swiftui/migrating-from-the-observable-object-protocol-to-the-observable-macro)
