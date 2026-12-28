---
title: 先量再改
impact: MEDIUM
impactDescription: 不把时间花在没热度的路径上
tags: perf, instruments, signpost, measurement
---

## 先量再改

**Impact: MEDIUM**

没有数字的「优化」通常是猜。先用 Instruments 的 Time Profiler 或 SwiftUI 模板看是谁在占帧时间，改完再量一次，两次数字都记进提交说明或文档。

**Incorrect（凭直觉加缓存、加并发）:**

```swift
// 「滚动卡，那就先加个缓存吧」——卡的可能是一次布局或一次磁盘读
```

**Correct（先定位，再定点改，再对比）:**

```swift
import os

let clock = ContinuousClock()

let elapsed = clock.measure {
  _ = parser.parse(text)
}
print("parse: \(elapsed)")     // 只用于本地测量，不进上线代码

// 需要长期可观测的路径用 signpost，在 Instruments 里看时间轴
let log = OSLog(subsystem: "com.example.app", category: .pointsOfInterest)
os_signpost(.begin, log: log, name: "render")
render()
os_signpost(.end, log: log, name: "render")
```

量什么：帧时间（滚动时是否掉到 60/120 fps 以下）、首屏到可交互的时间、峰值内存。别用「感觉快了点」当结论。

Reference: [Improving app performance with signposts](https://developer.apple.com/documentation/os/logging)
