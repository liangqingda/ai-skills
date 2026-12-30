---
title: 系统已有控件就用，别自绘
impact: MEDIUM
impactDescription: 自绘的菜单 / 弹窗 / 动作表每处都差一档系统外观，且版本一升就要重补
tags: api, menu, popover, sheet, 控件选型, 系统控件
---

## 系统已有控件就用，别自绘

**Impact: MEDIUM**

一种交互如果系统有现成控件，就用那个控件，不要把容器自己拼出来仿它的外观：
圆角、材质、分隔线、勾位、进出场、无障碍与键盘路径都由系统给，自绘只会在每一处
都差一档，还要跟着每个系统版本重补。**自绘容器必须在注释里写清「试过哪个系统控件、
差在哪」**；说不清就是还没查。

| 要做的交互 | 用哪个 | 不要怎么写 |
| --- | --- | --- |
| 点工具栏 / 导航栏按钮开菜单 | `Menu`；UIKit 用 `UIButton.menu` + `showsMenuAsPrimaryAction = true` | 自绘 `VStack` + `Divider` 塞进 `.popover` / `.sheet` |
| 长按条目出菜单 | `.contextMenu` | 拿 `.contextMenu` 当「点按钮」的菜单，或反过来 |
| 一组单选（视图档、排序档） | `Menu` 里放 `Picker`（行尾自带勾，选中态是系统给） | 自绘带 ✓ 的行，自己算哪个该勾 |
| 底部动作表（几个选项 + 取消） | `.confirmationDialog`；UIKit `UIAlertController(.actionSheet)` | 自绘底部卡片 |
| 二选一确认（含不可逆操作） | `.alert` | 自绘居中浮层 |
| 列表行左滑动作 | `List` 的 `.swipeActions` | 自绘侧滑手势 |
| 下拉刷新 / 搜索 / 分享 | `.refreshable` / `.searchable` / `ShareLink` | 自绘刷新控件、搜索框、分享面板 |

**坑：`.popover` 在 iPhone 上不是浮层。** 横向 compact 尺寸类下 `.popover` 会被系统
适配成 sheet——从下方上来的整屏 / 页卡。拿它装菜单，得到的是一个很大的面板而不是贴着
按钮的菜单卡片。要真按浮层走得显式 `.presentationCompactAdaptation(.popover)`
（iOS 16.4+）；但**菜单本来就不该用 popover**，它是 `Menu` 的事。

**Incorrect（自绘菜单塞进 popover：卡片外观、宽度、留白全靠估，且 iPhone 上变成 sheet）:**

```swift
// 想复刻系统「文件」右上「⋯」，结果是从下方上来的大面板
Button { isMenuOpen = true } label: {
  Label("更多", systemImage: "ellipsis")
}
.popover(isPresented: $isMenuOpen) {
  VStack(spacing: 0) {
    Button("选择") { selection.start() }
    Divider()
    Button("新建文件夹") { createFolder() }
    Divider()
    HStack {
      Text("列表")
      Spacer()
      Image(systemName: "checkmark")
    }
  }
  .frame(width: 230)
}
```

**Correct（`Menu` 自己出卡片，菜单项与选中态交给系统）:**

```swift
Menu {
  Button("选择", systemImage: "checkmark.circle") { selection.start() }
  Button("新建文件夹", systemImage: "folder.badge.plus") { createFolder() }
  Divider()
  Picker("视图", selection: $viewMode) {
    Label("图标", systemImage: "square.grid.2x2").tag(ViewMode.grid)
    Label("列表", systemImage: "list.bullet").tag(ViewMode.list)
  }
} label: {
  Label("更多", systemImage: "ellipsis")
}
```

**例外：** 系统控件给不了的组合（菜单行内要自定义视图、要副行小字、要多列）可以自绘，
但判据是「**不为一个次要细节换掉整个容器**」：先砍掉那个细节，砍不掉再自绘，并在注释里
写明试过哪个控件、差在哪；外观与尺寸收在一个自研壳里复用，不在各页重抄一份。

Reference: [Menu](https://developer.apple.com/documentation/swiftui/menu) ·
[presentationCompactAdaptation](https://developer.apple.com/documentation/swiftui/view/presentationcompactadaptation(_:))
