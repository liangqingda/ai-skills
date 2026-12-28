---
title: 循环里大批桥接对象用 autoreleasepool
impact: MEDIUM
impactDescription: 峰值内存从「全量堆积」降到「单次」
tags: perf, autoreleasepool, memory, image
---

## 循环里大批桥接对象用 autoreleasepool

**Impact: MEDIUM**

批量解码图片、遍历大量文件时，Objective-C 桥接对象（`UIImage`、`CGImage`、`FileHandle`、`Data` 转出的 NS 对象）会攒到当前 runloop 结束才释放。循环里用 `autoreleasepool` 把每一轮的内存就地还掉。

**Incorrect（一千张图全攒着）:**

```swift
for url in urls {
  let image = decode(url)      // 峰值内存 ≈ 全部图片之和
  thumbnails.append(thumbnail(of: image))
}
```

**Correct（每轮就地释放）:**

```swift
for url in urls {
  autoreleasepool {
    let image = decode(url)
    thumbnails.append(thumbnail(of: image))
  }
}
```

**它只管桥接对象：** 纯 Swift 值类型（`struct`、`Array`）不受 `autoreleasepool` 影响，加了也不会省内存。真正的问题是「为什么要把一千张图同时留在内存里」时，先改数据流（分页、逐张落盘），别只加池子。

Reference: [autoreleasepool](https://developer.apple.com/documentation/swift/autoreleasepool(invoking:))
