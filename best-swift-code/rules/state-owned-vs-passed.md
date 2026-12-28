---
title: 拥有用 @State，传入用 @Bindable
impact: HIGH
impactDescription: 避免子视图持副本导致状态不同步
tags: state, binding, bindable, ownership
---

## 拥有用 @State，传入用 @Bindable

**Impact: HIGH**

`@State` 表示「这个视图拥有它、管理它的生命周期」。给传入的模型写 `@State`，等于给了一份永不同步的副本。

**Incorrect（子视图用 @State 接外部模型）:**

```swift
struct ReaderSettingsView: View {
  @State var settings: ReaderSettings   // 副本：改了不会回流
  var body: some View { Toggle("同步进度", isOn: $settings.syncProgress) }
}
```

**Correct（按关系选属性包装器）:**

```swift
struct ReaderSettingsView: View {
  @Bindable var settings: ReaderSettings   // @Observable 类，可读可改
  var body: some View { Toggle("同步进度", isOn: $settings.syncProgress) }
}
```

| 关系 | 写法 |
| --- | --- |
| 自己创建并持有 | `@State private var model = Model()` |
| 外部传入、要改 | `@Bindable var model: Model`（`@Observable`）／`@Binding var value: T`（值类型） |
| 外部传入、只看 | `let model: Model` |
| 从环境取 | `@Environment(Model.self) private var model` |

判断只看一句：这份状态的生命周期归谁？归父级的，子视图一律不加 `@State`。

Reference: [Managing model data in your app](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app)
