---
title: 一份状态一处真源
impact: HIGH
impactDescription: 消除「两处状态互相追」的同步 bug
tags: state, single-source, sync, onchange
---

## 一份状态一处真源

**Impact: HIGH**

同一份数据只存一处，其它地方现算。视图里另存一份「显示用副本」，再用 `onChange` 往回同步，是最容易写出循环更新和丢更新的结构。

**Incorrect（副本 + 回写）:**

```swift
struct LibraryView: View {
  @Environment(LibraryStore.self) private var store
  @State private var rows: [Row] = []

  var body: some View {
    List(rows) { row in Text(row.title) }
      .onChange(of: store.documents) { _, new in
        rows = new.map(Row.init)      // 两处状态互相追
      }
  }
}
```

**Correct（真源唯一，视图现算）:**

```swift
struct LibraryView: View {
  @Environment(LibraryStore.self) private var store

  private var rows: [Row] {          // Row: Identifiable
    store.documents.map(Row.init)
  }

  var body: some View {
    List(rows) { row in Text(row.title) }
  }
}
```

**例外：** 拖拽中的滑块值、只影响这一帧的 `isHovering`、正在输入但未提交的文本草稿，可以留在视图；只要第二个视图也要读，就必须上提到模型。

Reference: [Managing model data in your app](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app)
