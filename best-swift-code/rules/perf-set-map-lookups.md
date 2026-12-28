---
title: 重复查找用 Set / Dictionary
impact: MEDIUM
impactDescription: O(n×m) 降到 O(n)
tags: perf, set, dictionary, lookup
---

## 重复查找用 Set / Dictionary

**Impact: MEDIUM**

在循环里对数组做 `contains` / `first(where:)` 是 O(n)；外层再套一层循环就是 O(n×m)。判断「在不在集合里」用 `Set`，「按 key 取一项」用 `Dictionary`。

**Incorrect（两层循环 = 一百万个比较）:**

```swift
func visible(_ documents: [Document], allowed: [DocumentID]) -> [Document] {
  documents.filter { allowed.contains($0.id) }   // 每个 doc 扫一遍 allowed
}
```

**Correct（一次建集合，逐项 O(1)）:**

```swift
func visible(_ documents: [Document], allowed: [DocumentID]) -> [Document] {
  let allowedSet = Set(allowed)
  return documents.filter { allowedSet.contains($0.id) }
}

// 按 id 取整条时用字典，别在循环里反复 first(where:)
let byID = Dictionary(
  documents.map { ($0.id, $0) },
  uniquingKeysWith: { _, latest in latest }
)
```

**Set 会丢顺序、要求 Hashable：** 既要顺序又要查得快，就用 `Set` 建索引 + 按原数组遍历；需要自己定义相等语义时实现 `Hashable`，别塞一个可变字段进去。

Reference: [Set](https://developer.apple.com/documentation/swift/set)
