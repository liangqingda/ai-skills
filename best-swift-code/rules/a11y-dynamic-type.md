---
title: 文字跟随 Dynamic Type
impact: MEDIUM
impactDescription: 用户调大字号时布局不裁字、不重叠
tags: a11y, dynamic-type, font, scaledmetric
---

## 文字跟随 Dynamic Type

**Impact: MEDIUM**

写死 `size:` 的字号不随系统设置变化，视障用户调大字号后等于没调。用语义字号（`.body`、`.footnote`），间距用 `@ScaledMetric` 一起放大。

**Incorrect（写死字号与高度）:**

```swift
Text(document.title)
  .font(.system(size: 13))
  .frame(height: 20)
```

**Correct（语义字号 + 可缩放间距 + 允许换行）:**

```swift
@ScaledMetric(relativeTo: .body) private var rowSpacing: CGFloat = 4

Text(document.title)
  .font(.footnote)
  .lineLimit(nil)
  .fixedSize(horizontal: false, vertical: true)
  .padding(.vertical, rowSpacing)   // 间距也跟着字号放大
```

判断标准：把系统字号调到最大档，这个界面还能用吗？行高、间距、图标尺寸都跟着走；确实不能缩放的只有画布、缩略图这类非文字内容。

Reference: [ScaledMetric](https://developer.apple.com/documentation/swiftui/scaledmetric)
