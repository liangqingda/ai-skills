---
title: 目录按职责命名
impact: LOW
impactDescription: 依赖方向与归属一眼可判
tags: code, directory, structure, naming
---

## 目录按职责命名

**Impact: LOW**

目录用 PascalCase 的职责名（`Library`、`Player`、`Settings`、`Ports`），不用按形状或「杂物」命名（`Views`、`Components`、`Utils`、`Helpers`）。按形状分类会逼着每个功能散落在十几个目录里。

**Incorrect:**

```
Sources/
├── Views/          # 所有视图堆一起
├── Models/
├── ViewModels/
└── Utils/          # 什么都能往里塞
```

**Correct（按职责，功能内聚）:**

```
Sources/
├── Library/        # 打开、扫描、排序、最近打开
├── Player/
├── Settings/
├── Ports/          # 平台端口协议
├── PlatformMacOS/
└── PlatformIOS/
```

判断标准：新增一个功能，改动能不能落在 1–2 个目录里？要跨五个 `Views/` 之外的目录才算说明分层错了。

Reference: [API design guidelines](https://www.swift.org/documentation/api-design-guidelines/)
