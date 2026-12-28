---
title: 大位移动画尊重减弱动态效果
impact: MEDIUM
impactDescription: 前庭功能敏感的用户不被动效伤到
tags: a11y, reduce-motion, animation, accessibility
---

## 大位移动画尊重减弱动态效果

**Impact: MEDIUM**

系统开了「减弱动态效果」后，位移、缩放、视差这类动画应当降级为淡入淡出或直接切换。读 `accessibilityReduceMotion`，别一律硬放动画。

**Incorrect（无条件大位移）:**

```swift
withAnimation(.spring(duration: 0.45)) {
  isExpanded = true
}
// 子视图从 offset(y: 600) 滑入
```

**Correct（按环境降级）:**

```swift
@Environment(\.accessibilityReduceMotion) private var reduceMotion

private var expandAnimation: Animation? {
  reduceMotion ? nil : .spring(duration: 0.45)
}

withAnimation(expandAnimation) {
  isExpanded = true
}
```

淡入淡出类动画（透明度）在减弱动态效果下通常仍可保留；被降级的只有位移、旋转、缩放、3D 变换与视差。用 `.animation(_:value:)` 时把动画值本身设成 `nil`，比在别处加 `if` 分支更不容易漏。

Reference: [accessibilityReduceMotion](https://developer.apple.com/documentation/swiftui/environmentvalues/accessibilityreducemotion)
