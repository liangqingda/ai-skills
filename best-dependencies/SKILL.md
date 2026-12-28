---
name: best-dependencies
description: Cross-stack dependency admission — prefer existing/internal capabilities, reject a package that drags a second paradigm or conflicts with project constraints, prove the package can be removed, narrow its wide types at the boundary, and record why a wheel wasn't used. Use when adding, replacing or removing a third-party dependency, or when about to hand-write something a library already does. Examples are TypeScript; a per-stack table covers Swift / Android differences. 触发：加依赖、引库、装包、换轮子、删依赖、许可证、体积、树摇。
---

# 依赖准入

判一个包该不该装、装了怎么接、下线怎么删。**门槛数值（体积、许可证白名单、平台分支）写在各项目
`docs/dependencies.md`**，本技能只给判据与不同栈的差异。

## 三问，按顺序

1. **已在本仓 / 系统里的能力够不够？** 先查既有依赖、标准库、组件的现成实现，再查「自己写要多少行」。
   能用就不装；确实不能用，把差异写在使用处的注释或 `README`，不留在脑子里。
2. **这个包的招牌能力会不会带出与项目约束冲突的第二套范式？** 会就不装。典型：带缓存 / 轮询 / 重试的
   请求库（与「服务状态不做后台轮询」冲突）、自带路由或状态管理的 UI 套件、另一套主题系统。
   只要它某个通用小件时，回第 1 问。
3. **过了前两问就装**，哪怕只用它一个函数——但必须同时满足「装进来能删掉」与「写清为什么」。

## 装进来就要能删掉

- 能力下线同一次改动里把包从 manifest 与 lockfile 移除，判据是**全仓已经没有引用**，不是「以后也许用到」。
- 机器能判的交给检查：按 manifest 逐条核对源码引用，没人 import 的包直接判失败。
- 为了「以后可能扩展」引一整套框架，是最贵的超前设计：它把升级、许可证、构建时间都变成长期成本。

## 接入的三条形状要求

- **宽接口包窄类型**：要库的实现、但不想把宽类型铺给调用方时，在自己的文件里 import 库，再以窄类型导出；
  既不自造整套实现，也不把库的宽类型漏出去。
- **按需引入，别整包拖进来**：确认包的 ESM / 按需入口与 `sideEffects` 声明成立，避免为了一个函数拉进
  整个生态；组件库这类大包只在统一入口里接，业务不各自 import 底层。
- **一个能力只一个包**：同一件事（日期、图标、请求、Markdown 渲染）只保留一个实现，第二套出现就是缺陷。

```ts
// 只把需要的实现与窄类型漏出去，调用方不依赖库的宽接口
import { parse as parseYaml } from 'yaml'

export type FrontMatter = Record<string, string | number | boolean>

export function readFrontMatter(text: string): FrontMatter | null { /* ... */ }
```

## 写清「为什么没用轮子」

自己实现的东西，在文件头部（或目录 `README`）用两三句写断：社区 / 组件库的哪一版为什么不合用、
自己这版多了什么约束。理由随实现走，不进 `docs`——改实现的人一眼能看到；反过来，`docs` 里只记
「哪些包是基线、哪些已定案不换」。

## 各栈的差异（只换这一层）

| 项 | JS / TS | Swift (SPM) | Kotlin / Android |
| --- | --- | --- | --- |
| 门槛数值 | 产物体积看 ESM 与 `sideEffects`，dev 预打包不算产物体积 | 单平台包体积增量上限、静态 / 动态链接 | 依赖大小、`minSdk`、是否带 native |
| 许可证 | 与项目分发方式匹配 | GPL 系一律不进（分发与商店都受限），只收 MIT / Apache-2.0 / BSD | 同左，另看是否要求开源 |
| 「系统能力优先」指向 | 语言标准库、运行时 API、组件库 | 系统 SDK（AVFoundation、Photos、CloudKit…），零依赖是默认 | Jetpack / 平台 API |
| 按需引入 | ESM、`sideEffects: false`、`optimizeDeps` | 纯 SPM、无平台分支的包优先 | R8 / 按需 artifact |
| 机器校验 | 按 manifest 核 import，未使用的包判失败 | 包在 manifest 里但无 import 同理 | 同左 |

## 自查

1. 三问按顺序走完，第一问问过「已有依赖 + 标准库 + 自己写的行数」；
2. 没引第二套范式（请求 / 路由 / 状态 / 主题）；
3. 接入窄类型、按需引入、同一个能力只有一个包；
4. 能删：能力下线时同一次改动把包移除，检查脚本能判；
5. 自己写的实现有「为什么没用轮子」的两三句；
6. 门槛数值（体积、许可证）从项目 `docs/dependencies.md` 取，不在代码里另定一套。
