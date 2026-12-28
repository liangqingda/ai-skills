---
title: 默认零第三方依赖
impact: LOW
impactDescription: 少一条供应链与升级路径
tags: deps, dependency, spm, admission
---

## 默认零第三方依赖

**Impact: LOW**

能用系统框架解决就不引第三方。真需要引，先在提交或 `docs/dependencies.md` 里写清四件事：替代方案试过什么、体积代价、维护状态（最近一次提交、是否随系统版本跟进）、许可。

**Incorrect（为一个小工具引整包）:**

```swift
// 只为了把一段文本变成日期，引入一个 3 MB 的第三方库
import DateMasterKit
```

**Correct（先用系统能力，确需依赖再登记）:**

```swift
document.updatedAt.formatted(.dateTime.year().month().day())
```

**引入时的写法：** SPM 钉到具体版本区间（`from:` / `.upToNextMinor`），并用 `Package.resolved` 进仓库；只允许出现在明确的目录里（例如解析器只许在 `Rendering` 下 `import`）。同一能力已经有一个依赖时，不再引第二个。

Reference: [Swift Package Manager](https://www.swift.org/documentation/package-manager/)
