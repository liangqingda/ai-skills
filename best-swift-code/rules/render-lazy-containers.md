---
title: 长列表用 List / LazyVStack
impact: HIGH
impactDescription: 只创建可见行，滚动不再越滚越卡
tags: render, list, lazyvstack, scrollview
---

## 长列表用 List / LazyVStack

**Impact: HIGH**

`ScrollView + VStack + ForEach` 会一次创建全部行：几百条就开始卡在首次布局上。长列表必须用懒容器。

**Incorrect（一次全建）:**

```swift
ScrollView {
  VStack {
    ForEach(documents) { DocumentRow(document: $0) }
  }
}
```

**Correct（按需创建）:**

```swift
// 默认选择：List 自带回收、选中、滑动手势与平台样式
List(documents) { doc in
  DocumentRow(document: doc)
}

// 只要自定义排版、不需要选中与滑动操作时
ScrollView {
  LazyVStack(spacing: 0) {
    ForEach(documents) { DocumentRow(document: $0) }
  }
}
```

两者都按需创建行，差别在外壳：`List` 还管回收、行选中、滑动手势和平台样式；`LazyVStack` 只负责排布。别在 `List` 行里塞 `ScrollView`，两层滚动会把惰性布局的假设打掉。

懒容器只管「建多少行」，不管「每行解码多少图」：缩略图按显示尺寸取档、离屏卸图、逐行不加 `.blur` / 滤镜、缓存有上限——这套成本判据（含 Web 侧同一套模型）见 `best-react-code` 的《渲染与内存预算》，本仓数值写在 `docs/self-check.md`。

Reference: [Creating performant scrollable stacks](https://developer.apple.com/documentation/swiftui/creating-performant-scrollable-stacks)
