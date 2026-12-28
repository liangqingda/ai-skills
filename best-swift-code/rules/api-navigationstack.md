---
title: NavigationStack 替 NavigationView
impact: MEDIUM
impactDescription: 路由可枚举、可测试、可深链
tags: api, navigationstack, navigationview, navigationdestination
---

## NavigationStack 替 NavigationView

**Impact: MEDIUM**

`NavigationView` 已弃用，且它是「一层套一层」的隐式导航，路径不可读。`NavigationStack` 用显式路径数组，能深链、能恢复、能写测试。

**Incorrect（隐式 push，路径无从得知）:**

```swift
NavigationView {
  List(documents) { doc in
    NavigationLink(destination: ReaderView(document: doc)) {
      Text(doc.title)
    }
  }
}
```

**Correct（显式路由 + 类型化目的地）:**

```swift
enum Route: Hashable {
  case reader(DocumentID)
}

struct LibraryView: View {
  @State private var path: [Route] = []

  var body: some View {
    NavigationStack(path: $path) {
      List(documents) { doc in
        NavigationLink(doc.title, value: Route.reader(doc.id))
      }
      .navigationDestination(for: Route.self) { route in
        switch route {
        case .reader(let id):
          ReaderView(documentID: id)
        }
      }
    }
  }
}
```

macOS 与 iPad 上要「侧栏 + 详情」就用 `NavigationSplitView`，别拿 `NavigationStack` 硬凑。路径用具体路由类型的数组，少用类型抹平的 `NavigationPath`——后者读不出当前在哪一页，恢复状态时只能整体存盘。

Reference: [NavigationStack](https://developer.apple.com/documentation/swiftui/navigationstack)
