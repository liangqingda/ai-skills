---
title: guard 先行，嵌套不超过两层
impact: LOW
impactDescription: 正常路径始终在左侧最外层
tags: code, guard, early-return, nesting
---

## guard 先行，嵌套不超过两层

**Impact: LOW**

把非法与边界情况在函数开头用 `guard` 清掉，正常路径就不再往右缩进。缩进超过两层，基本说明这段该拆函数了。

**Incorrect（金字塔）:**

```swift
func open(_ url: URL) -> Result {
  if url.isFileURL {
    if let doc = load(url) {
      if doc.blocks.isEmpty {
        return .failed(.empty)
      } else {
        return .opened(doc)
      }
    } else {
      return .failed(.unreadable)
    }
  } else {
    return .failed(.notAFile)
  }
}
```

**Correct（早返回）:**

```swift
func open(_ url: URL) -> Result {
  guard url.isFileURL else { return .failed(.notAFile) }
  guard let doc = load(url) else { return .failed(.unreadable) }
  guard !doc.blocks.isEmpty else { return .failed(.empty) }
  return .opened(doc)
}
```

同样的规则适用于 `switch`：`case` 里能早返回就早返回，别把一个分支写成整个函数的嵌套主体。

Reference: [Guard Statement](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/controlflow/#Early-Exit)
