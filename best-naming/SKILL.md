---
name: best-naming
description: Cross-stack naming shape — type roles (Options/Result/State), callback prefixes (on* vs handle*), boolean prefixes, constant casing, one verb per action, allowed abbreviations, and one word per concept. Use when naming or renaming files, types, props, callbacks, booleans, constants or functions, or when two names describe the same thing. Examples are TypeScript; a per-stack table covers Swift / Kotlin differences. 触发：命名、改名、起名、回调命名、布尔命名、常量、函数动词、缩写、一个概念一个词。
---

# 命名

只判**名字的形状**：这个名字说明它是什么、扮演什么角色。具体词表（本项目的 `folder` / `entry`、
类型词、领域缩写）与文件命名规则写字在各项目 `docs/naming.md` 与 lint 配置里。

一条总判据：**读名字能判断它是什么角色，不必读实现**。判断不了就是名字没说完，而不是「风格不同」。

## 类型

| 角色 | 写法 | 例（TS） |
| --- | --- | --- |
| 入参对象 / 配置 | `<名字>Options` | `UseFramesOptions`、`DirectMoveOptions` |
| 出参、查询结果 | `<名字>Result`，有状态机语义时 `<名字>State` | `UseMediaGateResult`、`DocumentInteractionsState` |
| 领域实体、快照 | 名词，不带后缀 | `FolderEntry`、`AppSettings` |
| 取几个值之一 | `<名字>Kind` / `Mode` / `Behavior` / `Scope` | `CodecKind`、`SwitchMotionMode` |
| 失败原因 | `<名字>Failure` 或 `<名字>Error` | `FrameCaptureFailure` |

- 入参对象**只有 `Options` 一种写法**，不用 `Params`、`Args`、`Config`。
- 自己的类型不写 `Type` / `Interface` / `Data` 后缀，也不用 `Data` 兜底命名——说清是哪种东西；
  第三方与系统类型名不动。
- 一个概念只用一个后缀：`Props` 只给组件入参，`Options` 只给函数 / hook 入参，别混用。

```ts
// 角色写完，调用方不用读实现就知道该怎么给
type FetchRowsOptions = { path: string; limit?: number }
type FetchRowsResult = { rows: Row[]; truncated: boolean }
```

**其他栈差异**：Swift 的 `Data` 是内置类型，不能当兜底名；`Options` / `Result` 同样适用，`State` 常给
`@Observable` 模型；Kotlin 的 `Options` 惯用 `Config` 时按项目口径统一，别两种都留。

## 回调与处理函数

**回调只有两种叫法**：别人给的用 `on*`，本模块自己实现、自己绑的一律 `handle*`。

| 位置 | 前缀 |
| --- | --- |
| 传进来的回调（组件 props、函数入参） | `on`：`onOpen`、`onReady` |
| 摊给组件的返回键（同目标 props 同名） | `on`：返回 `onCapture` / `onOpenExternal` |
| 本模块实现并自己绑的（含 `addEventListener`、返回给调用方去绑的处理函数） | `handle`：`handleKeyDown`、`handleBodyClick` |
| 出参里的命令式动作（不是「事件发生了」） | 动词：`close`、`capture`、`setIndex` |

- 改名时 `addEventListener` 与 `removeEventListener` 两处一起改，漏一处就是运行时不响应。
- 订阅式 API（`onPageRefresh(handler)`）是「接收回调」的入口本身，不受这条约束。

**其他栈差异**：SwiftUI 的闭包参数常直接叫 `onSelect`、`onDismiss`（系统 API 已用 `on`），自己实现的
方法用 `handle*`；Kotlin 的回调参数 `on*`、私有方法 `handle*` 同理。

## 布尔

- 用 `is` / `has` / `can` / `should` / `allow` 前缀，或直接是形容词（`opened`、`disabled`、`dirty`）。
- 名词、介词短语不当布尔：压在媒体画面上写 `isOnMedia`，不写 `onMedia` / `media`。
- 组件 / 库的布尔 props 跟随库口径用裸形容词（`loading`、`opened`），不加 `is`。
- 取反两次的名字（`notDisabled`、`isNotReady`）拆成正向名使用处取反。

## 常量与变量

- 模块级常量 `UPPER_SNAKE_CASE`（`ACTION_ICON_SIZE`、`TILE_GRID_GAP`）；有结构的值用 camelCase 加用途名
  （`selectedCodec`），不算魔法数。
- 局部变量 camelCase；不用 `data` / `info` / `obj` / `temp` 这种不带信息的名词；与 `prev` 成对的下一份
  状态写 `next`。
- 数组 / `Map` / `Set` 用复数（`folders`、`paths`），单条用单数；数组变量不写 `xxxList`。
- 数字常量带单位：`ANIMATION_MS`、`TILE_GAP_PX`，不写 `ANIMATION_TIME`。

**其他栈差异**：Swift 常量同样 `static let` + camelCase（`TileGap`），枚举 case camelCase；Kotlin 常量
`UPPER_SNAKE_CASE`、`val` 用 camelCase。

## 函数动词

同一类动作只用一个动词，别让 `get` / `fetch` / `load` / `read` 混着用：

| 动词 | 用途 |
| --- | --- |
| `read*` | 读本地文件 / 响应体，返回数据 |
| `fetch*` | 发 HTTP 请求 |
| `load*` | 懒加载模块 / 资源 |
| `get*` | 从已有对象取一个值，无副作用 |
| `resolve*` | 校验并归一成一个可用值（可能失败） |
| `normalize*` | 把外部数据整成内部形状 |
| `to*` | 纯转换（`toRows`、`toSorted`） |
| `build*` | 组装成结构（树、索引） |
| `describe*` | 拼展示文案 |
| `ensure*` | 保证一次性初始化（幂等挂载） |
| `use*` | hook（React） |

谓词（`is*` / `has*` / `can*` / `should*`）只返回布尔，不顺手做副作用。

**其他栈差异**：Swift 的 `fetch` / `load` 相同；`ensure*` 对应 `ensureLoaded()` 一类幂等入口；Kotlin 用
`load*` / `fetch*` 同义，协程入口不另造动词。

## 缩写

- 只保留公认缩写：`id`、`url`、`app`、`dir`、`ref`、`rect`、`ms`、`px`、`thumb`。
- 不新增 `idx` / `cb` / `fn` / `arg` / `obj` / `tmp` / `val` / `evt` / `el` / `num` / `str`。
- 事件参数统一 `event`（Swift 的 `NSEvent` / 闭包参数按系统习惯，别缩成 `e`）。
- 专有名词保持官方大小写：`iOS`、`JSON`、`URL`、`ID` 出现在混排名字里时按项目约定统一，不两种都留。

## 一个概念一个词

- 同一个东西在代码、文案、存储键里只用**一个词**；同义词只允许出现在注释解释历史时。
- 一个词只指一个东西：`entry` 是「列表里的一条」，`item` 只给通用数组元素；`dir` 是路径字符串，
  `folder` 是那条记录——两种混写就是两套模型。
- 改名要连带：类型名、变量名、存储键、文案、`README` 一起改；留旧名别名等于两套口径并存。

| 判据 | 做法 |
| --- | --- |
| 同一概念两种写法并存 | 选一个，全仓 grep 另一个改成它 |
| 一个词指两种东西 | 拆词，或给其中一个加限定（`pathValue` vs `path`） |
| 名字里带「管理 / 处理 / 工具」 | 说清管的是什么：`SettingsStore` 而不是 `SettingsManager` |

## 自查

1. 类型后缀与角色对得上（`Options` 只用于入参，`Result` / `State` 只用于出参）；
2. 回调是非 `on*` 即 `handle*`，两处监听一起改了；
3. 布尔都能读成一句判断，没有双重否定；
4. 常量带单位，数组是复数，没有 `data` / `temp` 兜底名；
5. 同一动作只有一种动词，同一概念只有一个词；
6. 改名连带存储键、文案与文档，没有留别名。
