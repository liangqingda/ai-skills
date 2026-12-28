---
title: body 只搭结构，内容拆子视图
impact: HIGH
impactDescription: 状态变化只重算受影响的子树
tags: render, body, viewbuilder, performance
---

## body 只搭结构，内容拆子视图

**Impact: HIGH**

视图是值类型：父视图失效时，`body` 里内联的一切都会跟着重算。把内容拆成独立子视图，SwiftUI 才能只重算真正读了变化属性的那一块。

**Incorrect（一坨 body）:**

```swift
var body: some View {
  VStack {
    ForEach(store.documents) { doc in
      HStack {
        Text(doc.title).font(.headline)
        Spacer()
        Text(doc.updatedAt, format: .dateTime)
          .foregroundStyle(.secondary)
      }
      .padding(.vertical, 4)
    }
    // 还有工具条、空态、错误条……
  }
}
```

**Correct（拆出只吃自己输入的 Row）:**

```swift
struct DocumentRow: View {
  let document: Document

  var body: some View {
    HStack {
      Text(document.title).font(.headline)
      Spacer()
      Text(document.updatedAt, format: .dateTime)
        .foregroundStyle(.secondary)
    }
    .padding(.vertical, 4)
  }
}

var body: some View {
  VStack {
    ForEach(store.documents) { DocumentRow(document: $0) }
  }
}
```

判断依据：一个子视图只吃它自己那几个输入，就能独立跳过重算；如果把整个 store 传进去，它照样会因为 store 其它属性变化而重算。

Reference: [Performance analysis](https://developer.apple.com/documentation/swiftui/performance-analysis)
