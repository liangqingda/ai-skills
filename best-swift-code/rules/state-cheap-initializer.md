---
title: @State 初始值每次 init 都会求值
impact: HIGH
impactDescription: 避免每次父级重算都跑一遍重活
tags: state, initializer, lazy, performance
---

## @State 初始值每次 init 都会求值

**Impact: HIGH**

`@State private var x = 重活()` 里的表达式，在每个 `View` 结构体 `init` 时都会求值；只有第一次的结果被保留，后面每一次都是白算。视图被父级频繁重建时，这就是隐蔽的卡顿源。

**Incorrect（每次父级重算都建索引）:**

```swift
struct LibraryView: View {
  @State private var index = SearchIndex(documents: Library.loadAll())
  var body: some View { /* ... */ }
}
```

**Correct（初始化只搭空壳，重活交给 .task）:**

```swift
struct LibraryView: View {
  @State private var index = SearchIndex()   // @Observable 类，构造廉价

  var body: some View {
    Content(index: index)
      .task { await index.build(from: Library.loadAll()) }
  }
}
```

上面的 `SearchIndex` 是 `@Observable` 类，`build` 把数据装进自己；如果它是值类型，就写成 `.task { index = await SearchIndex.build(from: Library.loadAll()) }`，结果一样只算一次。

判断标准是「这个表达式贵不贵」：`= false`、`= []`、`= Model()` 这类廉价初始化可以内联；读盘、解析、建索引、扫目录一律挪出去。

Reference: [State](https://developer.apple.com/documentation/swiftui/state)
