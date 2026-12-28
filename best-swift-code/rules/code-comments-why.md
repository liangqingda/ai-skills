---
title: 注释写为什么，不写做了什么
impact: LOW
impactDescription: 让「看起来多余」的代码有据可查
tags: code, comments, docc, todo
---

## 注释写为什么，不写做了什么

**Impact: LOW**

代码本身说明「做了什么」；注释只补两件事：为什么这么写、不这么写会怎样。每个「看起来多余」的判断、每个状态机分支、每个平台端口的取舍，都要有一句理由。

**Incorrect（复述代码）:**

```swift
// 如果 id 不为空
if let id {
  // 加载文档
  load(id)
}
```

**Correct（写判断依据）:**

```swift
// 目录可能只读：先看能不能写，再决定是否提示「另存为」
if let id {
  load(id)
}

// 平台端口：Core 里不许出现 #if os，故这里用 AnyView 抹平实现
var playbackSurface: AnyView
```

约定：对外 API 用 `///`（会进文档），实现理由用 `//`；不写空注释；`TODO` 带阶段号，如 `// TODO(阶段 2): 相册落点`。

Reference: [Writing documentation](https://www.swift.org/documentation/docc/)
