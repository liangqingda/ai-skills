# Sections

This file defines all sections, their ordering, impact levels, and descriptions.
The section ID (in parentheses) is the filename prefix used to group rules.

---

## 1. 并发与隔离 (concurrency)

**Impact:** CRITICAL
**Description:** 数据竞争与主线程占用是 Swift 6 严格并发下最先炸的地方：先定 actor 边界，再谈写法。

## 2. 状态与数据流 (state)

**Impact:** HIGH
**Description:** 状态归谁、谁能改，决定了后面所有的渲染成本与一致性 bug。

## 3. 视图与渲染成本 (render)

**Impact:** HIGH
**Description:** 视图是值类型，`body` 里放什么，就按什么频率重算；拆分与身份稳定直接影响流畅度。

## 4. 现代 API 迁移 (api)

**Impact:** MEDIUM
**Description:** 弃用 API 不是风格问题：旧签名在新系统上有行为差异，迁移时顺手带走配套写法。

## 5. 无障碍与平台规范 (a11y)

**Impact:** MEDIUM
**Description:** 无障碍名称、Dynamic Type、减弱动态效果是 HIG 的硬要求，不是可选项。

## 6. 语言与内存热路径 (perf)

**Impact:** MEDIUM
**Description:** 热路径上的查找、拷贝与桥接对象开销，量出来再改，别凭直觉。

## 7. 文件与代码形态 (code)

**Impact:** LOW
**Description:** 一类型一文件、目录按职责、禁强制解包——机械可查的部分交给校验，评审只管判断。

## 8. 依赖准入 (deps)

**Impact:** LOW
**Description:** 默认零第三方依赖；新增要能说清替代方案、体积与维护代价。
