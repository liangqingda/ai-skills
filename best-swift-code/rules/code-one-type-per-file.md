---
title: 一个文件一个类型，文件名 = 类型名
impact: LOW
impactDescription: 定位与拆分都能机械化
tags: code, file, naming, structure
---

## 一个文件一个类型，文件名 = 类型名

**Impact: LOW**

`PlayerPool.swift` 里只有 `PlayerPool`。找代码不用翻，重构时剪切粘贴不会带走半个文件，评审看文件名就知道改动范围。

**Incorrect（一个文件塞一堆类型）:**

```swift
// Models.swift
struct Document { }
struct DocumentID { }
enum LoadError { }
final class LibraryStore { }
```

**Correct（一文件一类型）:**

```
Sources/Library/
├── Document.swift
├── DocumentID.swift
├── LoadError.swift
└── LibraryStore.swift
```

**例外：** 类型自用的扩展写在本文件末尾；只服务主类型的小枚举（失败原因、状态）跟着主类型走；被两个以上类型使用的才单独成文件。一个文件超过 300 行就该拆，拆出去的部分必须自成一个概念，不是「从中间切一半」。

Reference: [API design guidelines](https://www.swift.org/documentation/api-design-guidelines/)
