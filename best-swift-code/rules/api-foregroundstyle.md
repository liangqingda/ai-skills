---
title: foregroundStyle 替 foregroundColor
impact: MEDIUM
impactDescription: 用上层级样式，且不被弃用签名绊住
tags: api, foregroundstyle, deprecated, color
---

## foregroundStyle 替 foregroundColor

**Impact: MEDIUM**

`foregroundColor(_:)` 自 iOS 17 / macOS 14 起弃用，新签名是 `foregroundStyle(_:)`。除了弃用本身，`foregroundStyle` 还能接任意 `ShapeStyle`（层级样式、渐变、材质），`foregroundColor` 只能接颜色。

**Incorrect:**

```swift
Text(document.title)
  .foregroundColor(.secondary)

Image(systemName: "lock")
  .foregroundColor(.orange)
```

**Correct:**

```swift
Text(document.title)
  .foregroundStyle(.secondary)      // 层级样式，跟随语义与主题

Image(systemName: "lock")
  .foregroundStyle(.orange)

// 需要渐变等非颜色样式时，只有 foregroundStyle 收得下
Text("置顶")
  .foregroundStyle(
    LinearGradient(
      colors: [.orange, .pink],
      startPoint: .leading,
      endPoint: .trailing
    )
  )
```

`tint(_:)` 与 `foregroundStyle` 不是一回事：前者改控件强调色（按钮、开关），后者改内容的前景色。换名字时别顺手把语义也换掉。

Reference: [foregroundStyle](https://developer.apple.com/documentation/swiftui/view/foregroundstyle(_:))
