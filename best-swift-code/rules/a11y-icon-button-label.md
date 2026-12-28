---
title: 图标按钮必须有无障碍名称
impact: MEDIUM
impactDescription: VoiceOver 与键盘导航能读出这个按钮是什么
tags: a11y, accessibility, voiceover, button
---

## 图标按钮必须有无障碍名称

**Impact: MEDIUM**

只有 `Image(systemName:)` 的按钮，VoiceOver 只能读到 SF Symbol 的名字（或什么都读不到），用户不知道按下去会发生什么。

**Incorrect:**

```swift
Button {
  addDocument()
} label: {
  Image(systemName: "plus")   // VoiceOver 只会读「plus」
}
```

**Correct（一：文字随图标一起给）:**

```swift
Button("添加文档", systemImage: "plus") {
  addDocument()
}
```

**Correct（二：视觉上只要图标，无障碍给名称）:**

```swift
Button {
  addDocument()
} label: {
  Image(systemName: "plus")
}
.accessibilityLabel("添加文档")

// 纯装饰图标，明确排除
Image(systemName: "chevron.right")
  .accessibilityHidden(true)
```

同时检查：点击区域不小于 44×44 pt（macOS 鼠标目标可略小但要能稳定命中），禁用状态用 `.disabled` 而不是把按钮藏掉。

Reference: [accessibilityLabel](https://developer.apple.com/documentation/swiftui/view/accessibilitylabel(_:)-1mq8l)
