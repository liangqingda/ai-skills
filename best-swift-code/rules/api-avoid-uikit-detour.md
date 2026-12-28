---
title: 能纯 SwiftUI 就不套 UIViewRepresentable
impact: MEDIUM
impactDescription: 少一层桥接、少一处生命周期漏洞
tags: api, uikit, uiviewrepresentable, bridging
---

## 能纯 SwiftUI 就不套 UIViewRepresentable

**Impact: MEDIUM**

包一层 `UIViewRepresentable` 就多一份生命周期要自己管：`updateUIView` 被频繁调用、状态可能与 SwiftUI 真源脱节、无障碍信息要手工搬。先确认纯 SwiftUI 真的做不到。

**Incorrect（为了可选中文本去包 UITextView）:**

```swift
struct SelectableText: UIViewRepresentable {
  let text: String
  func makeUIView(context: Context) -> UITextView { UITextView() }
  func updateUIView(_ view: UITextView, context: Context) {
    view.text = text          // 每次更新都重建整段
    view.font = .preferredFont(forTextStyle: .body)
  }
}
```

**Correct（系统已提供的能力直接用）:**

```swift
Text(text)
  .textSelection(.enabled)
```

同类还有：多行输入用 `TextEditor`，富文本用 `Text(AttributedString)` 或 `Text` 拼接，滚动容器用 `ScrollView`，手势用 `.gesture`。

**确需桥接时：** 在注释里写清「SwiftUI 没有对应能力」的具体原因；`updateUIView` 保持幂等（先比对新旧值再改），delegate 交 `Coordinator`，`dismantleUIView` 里断开回调与释放资源。

Reference: [UIViewRepresentable](https://developer.apple.com/documentation/swiftui/uiviewrepresentable)
