---
title: body 里不解析、不 IO、不排序
impact: HIGH
impactDescription: 避免每次重算都重跑一遍重活
tags: render, body, parsing, performance
---

## body 里不解析、不 IO、不排序

**Impact: HIGH**

`body` 会被反复调用，触发条件包括父级重算、窗口尺寸变化、Dynamic Type 变化等等。里面每多一件重活，都会按这个频率重复执行。

**Incorrect（每帧解析一次）:**

```swift
var body: some View {
  let blocks = MarkdownParser.parse(text)   // 每次重算都重新解析
  return VStack {
    ForEach(blocks) { BlockView(block: $0) }
  }
}
```

**Correct（解析一次，body 只读结果）:**

```swift
struct ReaderView: View {
  let blocks: [Block]   // 由上层解析好传进来
  var body: some View {
    VStack {
      ForEach(blocks) { BlockView(block: $0) }
    }
  }
}
```

**「放 init 里算」也不算数：** 父级每次重算都会新建子视图，`init` 跟着跑。真正只该跑一次的东西（解析、扫目录、建索引）放模型里缓存，或放进 `.task`。

Reference: [Performance analysis](https://developer.apple.com/documentation/swiftui/performance-analysis)
