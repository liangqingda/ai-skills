---
title: 禁 !、try!、as!
impact: LOW
impactDescription: 把崩溃换成能处理的失败
tags: code, force-unwrap, optionals, crash
---

## 禁 !、try!、as!

**Impact: LOW**

`!`、`try!`、`as!` 的共同点是「失败时直接崩」。它们的失败条件通常不由当前代码控制（磁盘、用户数据、系统版本），所以不能靠「这里不可能失败」的直觉。

**Incorrect:**

```swift
let data = try! Data(contentsOf: url)      // 文件被删就崩
let window = NSApp.keyWindow!              // 无焦点窗口就崩
let doc = value as! Document               // 类型一变就崩
```

**Correct:**

```swift
guard let data = try? Data(contentsOf: url) else {
  return .failed(.unreadable(url))
}

guard let window = NSApp.keyWindow else {
  return .failed(.noKeyWindow)
}

guard let doc = value as? Document else {
  return .failed(.unexpectedType(String(describing: type(of: value))))
}
```

**例外：** 测试的 `setUp` 里 `private var directory: URL!` 这类「每个用例都会赋值」的属性可以保留；`@IBOutlet` 由运行时保证的也行。其余场景要写 `!`，就在上一行注释写清「谁保证了它非 nil」，让评审能核对。

Reference: [Optional chaining](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/optionalchaining/)
