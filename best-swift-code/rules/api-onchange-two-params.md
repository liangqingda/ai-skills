---
title: onChange 用两参新签名
impact: MEDIUM
impactDescription: 旧值与首帧触发都有明确定义
tags: api, onchange, deprecated, initial
---

## onChange 用两参新签名

**Impact: MEDIUM**

`onChange(of:perform:)`（单参闭包）自 iOS 17 / macOS 14 起弃用。新签名有 `oldValue, newValue` 两参，还能用 `initial:` 明确要不要在首帧跑。

**Incorrect（单参旧签名，语义也含糊）:**

```swift
.onChange(of: documentID) { newID in
  load(newID)
}
```

**Correct:**

```swift
.onChange(of: documentID) { oldID, newID in
  guard oldID != newID else { return }
  load(newID)
}

// 需要在首帧也执行时，别用 onAppear 补，直接声明
.onChange(of: documentID, initial: true) { _, newID in
  load(newID)
}
```

**别拿它当派生值同步用：** 能算出来的值直接算（见 `state-derived-not-stored`），`onChange` 只留给真正的外部副作用（落盘、发请求、记日志）。

Reference: [onChange(of:initial:_:)](https://developer.apple.com/documentation/swiftui/view/onchange(of:initial:_:)-4psgg)
