---
name: best-react-code
description: Client-side React performance and cross-project engineering conventions (adapted from Vercel Engineering, trimmed to client-only React/SPA — Vite/CRA/plain React). Use when writing, reviewing, or refactoring client-side React code, deciding what to share across components/pages, choosing UI ownership layers, adding dependencies, or running a final review. Triggers on React components, client-side data fetching, bundle optimization, publicization boundaries, dependencies, or self-review. 触发：React 组件、代码审查、公共化、依赖、自检。
license: MIT
metadata:
  author: vercel (adapted)
  version: "1.0.0"
---

# Client-Side React Best Practices

Comprehensive performance and engineering guide for client-side React applications (Vite / CRA / plain React SPA). Contains 45 performance rules across 5 categories, plus cross-project conventions for publicization boundaries, persistence, UI ownership layers, dependencies, and self-review. Server-side / SSR-specific rules (RSC, Next.js API Routes, Server Actions, hydration) are intentionally excluded.

## When to Apply

Reference these guidelines when:
- Writing new React components or pages
- Implementing client-side data fetching
- Reviewing code for performance issues
- Refactoring existing React code
- Optimizing bundle size or load times

## Rule Categories by Priority

| Priority | Category | Impact | Prefix |
|----------|----------|--------|--------|
| 1 | Bundle Size Optimization | CRITICAL | `bundle-` |
| 2 | Re-render Optimization | MEDIUM | `rerender-` |
| 3 | Rendering Performance | MEDIUM | `rendering-` |
| 4 | JavaScript Performance | LOW-MEDIUM | `js-` |
| 5 | Advanced Patterns | LOW | `advanced-` |

## Quick Reference

### 1. Bundle Size Optimization (CRITICAL)

- `bundle-barrel-imports` - Import directly, avoid barrel files
- `bundle-analyzable-paths` - Prefer statically analyzable import and file-system paths to avoid broad bundles and traces
- `bundle-dynamic-imports` - Use React.lazy / dynamic import for heavy components
- `bundle-conditional` - Load modules only when feature is activated
- `bundle-preload` - Preload on hover/focus for perceived speed

### 2. Re-render Optimization (MEDIUM)

- `rerender-defer-reads` - Don't subscribe to state only used in callbacks
- `rerender-memo` - Extract expensive work into memoized components
- `rerender-memo-with-default-value` - Hoist default non-primitive props
- `rerender-dependencies` - Use primitive dependencies in effects
- `rerender-derived-state` - Subscribe to derived booleans, not raw values
- `rerender-derived-state-no-effect` - Derive state during render, not effects
- `rerender-functional-setstate` - Use functional setState for stable callbacks
- `rerender-lazy-state-init` - Pass function to useState for expensive values
- `rerender-simple-expression-in-memo` - Avoid memo for simple primitives
- `rerender-split-combined-hooks` - Split hooks with independent dependencies
- `rerender-move-effect-to-event` - Put interaction logic in event handlers
- `rerender-transitions` - Use startTransition for non-urgent updates
- `rerender-use-deferred-value` - Defer expensive renders to keep input responsive
- `rerender-use-ref-transient-values` - Use refs for transient frequent values
- `rerender-no-inline-components` - Don't define components inside components

### 3. Rendering Performance (MEDIUM)

- `rendering-animate-svg-wrapper` - Animate div wrapper, not SVG element
- `rendering-content-visibility` - Use content-visibility for long lists
- `rendering-hoist-jsx` - Extract static JSX outside components
- `rendering-svg-precision` - Reduce SVG coordinate precision
- `rendering-activity` - Use Activity component for show/hide
- `rendering-conditional-render` - Use ternary, not && for conditionals
- `rendering-usetransition-loading` - Prefer useTransition for loading state

### 4. JavaScript Performance (LOW-MEDIUM)

- `js-batch-dom-css` - Group CSS changes via classes or cssText
- `js-index-maps` - Build Map for repeated lookups
- `js-cache-property-access` - Cache object properties in loops
- `js-cache-function-results` - Cache function results in module-level Map
- `js-cache-storage` - Cache localStorage/sessionStorage reads
- `js-combine-iterations` - Combine multiple filter/map into one loop
- `js-length-check-first` - Check array length before expensive comparison
- `js-early-exit` - Return early from functions
- `js-hoist-regexp` - Hoist RegExp creation outside loops
- `js-min-max-loop` - Use loop for min/max instead of sort
- `js-set-map-lookups` - Use Set/Map for O(1) lookups
- `js-tosorted-immutable` - Use toSorted() for immutability
- `js-flatmap-filter` - Use flatMap to map and filter in one pass
- `js-request-idle-callback` - Defer non-critical work to browser idle time

### 5. Advanced Patterns (LOW)

- `advanced-effect-event-deps` - Don't put `useEffectEvent` results in effect deps
- `advanced-event-handler-refs` - Store event handlers in refs
- `advanced-init-once` - Initialize app once per app load
- `advanced-use-latest` - useLatest for stable callback refs

## How to Use

Read individual rule files for detailed explanations and code examples:

```
rules/bundle-barrel-imports.md
```

Each rule file contains:
- Brief explanation of why it matters
- Incorrect code example with explanation
- Correct code example with explanation
- Additional context and references

## Full Compiled Document

The historical compiled guide is in `AGENTS.md`. For current engineering conventions, use this skill and its referenced guidance.

## 工程约定（跨项目通用）

本节是「需要判断、规则写不出来」的那部分约定，对任何 React + TS 项目都成立。
**分工前提**：机器能判的别写在这里。

| 约定类型 | 落点 |
| --- | --- |
| import 分组与空行、内联 type、命名、单文件行数上限、语句间空行、禁嵌套三元、禁数组变异 | `@liangqingda/eslint-config`（`eslint .` 直接拦） |
| 编译期严格度 | `@liangqingda/tsconfig`（新项目用 `strictest.json`） |
| 拆分维度、公共化边界、持久化边界、UI 分层、依赖决策、性能反模式、注释语义、review 判据 | 本节（模型判断） |
| 布局/弹窗/数据链路等契约、废弃目录 | 各项目自己的 `AGENTS.md` + `docs/` |

写在这里的规则如果哪天能被 lint 表达出来，就把它搬进 `eslint-config`，本节只留一句指针，避免两处漂移。

### 先判根因归属：修数据，还是修代码

现象落到某段内容/数据上时（渲染不对、点不动、字段不显示、排序乱了），第一件事是判断
**错的是代码，还是喂给代码的那份内容/数据/配置**。不要一上手就在组件里打补丁。

- **内容 / 数据错**（Markdown 里标签没闭合、笔记模板字段写错、接口返回缺字段、配置值填错）
  → 结论是「源数据有缺陷」，说清错在哪个文件哪一行、怎么改，让源头修。
- **代码错**（渲染、交互、状态、边界处理本身不成立）→ 才改代码。
- **判据是复现而不是猜**：把那段数据改成正确形态，现象是否消失？消失 = 数据问题；仍然复现 = 代码问题。
- **在代码里兼容坏数据是最容易选错的那条路**：它把数据缺陷藏起来，问题会以别的形式反复出现，
  还会被后来维护的人当成正常契约照抄。除非「这份坏数据来自我们改不了的外部来源」且能论证
  该兜底在真实数据上零触发、条件明确，否则不要加。
- 两者都沾边时（如某类数据在任何来源都可能畸形）先修数据，兜底逻辑要单独论证并在回复里说明。
- 回复里明确写这次改的是哪一侧、为什么。「顺手加的容错」不算修复，不能当成修复悄悄带过去。
- 用户报的现象听起来像代码 bug 也要先走这一步：先说清根因归属，再决定动不动代码。

### 分层拆分（五维归位）

按职责落位，而不是按文件大小切：

- 类型 → `types.ts`；纯函数 → `utils.ts`（多了就建 `utils/`，每文件一类）；副作用与状态逻辑 → `hooks/`；
  展示单元 → 一组件一目录 `组件名/index.tsx`；常量 → `constants.ts`。
- **一个 `index.tsx` 只放一个组件**，不把多个组件堆在一个文件里；拆出的子组件直接放父组件目录
  （`Foo/Bar/index.tsx`），不要写 `Foo/components/Bar/`。
- 文件超过项目配置的行数限制，或出现两套互不相关的状态机时，按本表拆开；「该不该跨页上提」
  按下一节《公共化边界》判，不在拆分表里重复。
- 样式跟着组件走：项目若要求 `index.tsx` 与 `index.scss` 成对，就按项目约定执行；没有这条要求时，
  只在组件真要写自己的样式规则时建 `index.scss`，不为「凑成对」建空文件。
- 反例：把组件里的 props 类型留在 `index.tsx` 里、把纯格式化函数留在组件文件中、把 6 个类型重复写在两个服务文件里。
- 组件内部的局部变量、别名不要与 import 进来的组件 / 函数同名（两个图标别名都叫 `Icon`、
  局部状态叫 `Header` 之类）；重名后代码读起来会分不清哪层是哪层。

### 公共化边界：UI 与逻辑分开判

同一件事同时有 UI 和逻辑时，先分开问，允许只提一半：

- **UI**（按钮、字段、面板外壳、外观与默认交互）跨页面是否完全一致？
- **逻辑**（数据来源、业务语义、持久化、落盘、校验、边界口径）是否也完全一致？

四组答案对应四种做法：

| UI | 逻辑 | 做法 | 调用方还留什么 |
| --- | --- | --- | --- |
| 提 | 提 | 公共组件 / 公共能力；带业务语义就落业务层 | 只给数据与事件 |
| 提 | 留 | 公共外壳 + 插槽；壳只认 `active` / `onChange` / `children` 这类中性参数 | 选项、文案、`render` / `children`、回调 |
| 留 | 提 | 纯函数或状态 hook；渲染归页面 | 自己决定怎么画 |
| 留 | 留 | 页面本地 | 全部 |

- **先证语义相同**：输入、输出、边界条件、持久化口径四项都一致才合并；只是长得像、语义不同的只提外观。
- **公共件里不许出现页面语义**：代码一旦按某页的名词、字段、段落标记做判断，就是提过头了（注释里举某篇文档当例子不算）。
- **调用方只留「给数据、给事件」**；改完把旧实现直接删掉，不留一份对照。
- **高频中性能力按语义与维护成本判断上提**：体积 / 路径 / 时间 / 错误文案 / 剪贴板这类几乎每页都会用、输入输出中性的能力，跨页口径稳定且复用收益明确时可提前提取，拿不准时先保留本地实现。
- **配置对象也算外观资产**：同一套外观参数出现第二处就提成一份常量；复制件注释里写着「同一份口径」就是信号。
- **props 中转字段**：同一回调 / 同一组数据在两层以上原样转发、中间层不加工，就是中转字段。先在 hook 层聚合成一个稳定回调，中间层只接自己真渲染或真回调的字段；props 过多时先检查职责与组件边界；有明确语义的一组字段可收成对象。
- **memo 配套**：被 `memo` 的组件收到的回调和派生数组 / 对象必须是稳定引用，否则每次渲染新建会把 memo 直接击穿。

**常见提错**：公共组件里出现某页的名词；只提按钮外壳、键位与 tooltip 没一起提；hook 返回 JSX / `className` / 自己包布局；页面为「统一」又复制一份样式或常量；只出现一处、且不构成某类对象的唯一形态，却先封壳。命中任一条，按上表退回对应层。

自检：遍历公共组件的 props 与 `constants.ts`，逐条问「这个词来自哪一页」；再查两次以上改动的同一段 UI / 逻辑，口径不同却合并的拆回页面。这两步只是**找重复的线索，不是上提门槛**——该不该提只按上面的四组答案与「唯一形态」判。

### 能力上提与持久化边界

- **上提判据不是只看第二处**：跨页面高频、输入输出中性、口径跨页一致的能力先上提；页面专属的文案、阈值、存储键、文档语义不上提。
- **界面状态持久化只记用户手动切换的展示偏好**（展开 / 收起、全屏、视图形态）；由数据或操作结果推导的状态（正在加载、当前选中项、排序方向）不记——要么能重算，要么记下来会与真实数据不一致。
- **同一组件挂在不同页面必须各记一套**：页面标识由调用方传，组件不许写死页面标识；存储键按「页面 / 能力」分命名空间，同一组件的一组偏好存成一个对象。
- **改名与旧键**：改名后旧键是否迁移由项目决定；没有兼容要求就直接失效，不要默默保留两套别名。不要在各个组件里散落直接读写 `localStorage` 的代码，序列化、脏值与默认值收进项目统一的存储 helper。

### UI 分层与唯一入口

组件库优先，原生标签只在组件库没有对应能力、或只是纯语义容器时出现，并能当场说出理由。

- **三层**：组件库 → 唯一入口壳（同一类对象全站只允许一种形态 / 一套交互）→ 业务组件（基于壳加业务增量）。
- **唯一入口壳不看「出现第二处」**：看「这类对象是否只允许一种形态 / 一套交互」。一处用也可能要封；反过来，只服务一页、且不构成唯一形态的东西留在页面。
- **判的是对象，不是功能**：先把一个功能拆成外壳 / 主对象 / 贴在主对象上的交互（缩放、框选、播放控制）/ 业务动作，逐个问「这类对象是否只允许一种形态」——不要拿「整块是不是业务」一刀切。已封 Free 的组件里、业务组件私有目录里的交互，同样按这条问一遍。
- **壳必须真的锁东西**：尺寸档、边框、间距、默认开合、键位、加载 / 错误态、tooltip 这类外观与默认行为。说不清锁什么，就是组件库的别名，先别建。
- **业务不许越过壳直连底层**：缺 props / 插槽 / 尺寸档，就给壳加，不在业务里另抄一套外观；同一组件的样式和配置常量不复制。
- **同一交互只落一处**：给已有弹窗新增操作前，先问另一扇弹窗有没有同一操作、它是哪个键；有就一次上提，键位、通知和 tooltip 键位标注一起搬；业务层不各自监听 `keydown`。
- 项目可以用统一前缀（如 `FreeXxx`）标记唯一入口；前缀的具体命名与目录留在项目规范。

### 别名与跨模块引用

- 跨模块一律 `@/` 直接路径；同一模块内部用相对路径。
- 相对路径**只能在本模块目录内使用**，跨出目录（`../其他模块/…`）一律换成别名——否则一移动目录就集体断链，
  也让「哪些文件属于同一模块」变得看不出来。
- 不造 barrel（`utils/index.ts` 转导出）：它会让依赖图变糊、失去可静态分析的边界，也让拆分白做。
  eslint 的 `import/order` 管分组，不管「页面内部该不该用别名」，这条靠自律。

### 注释 / JSDoc

- 所有提取出来的共享代码（`constants`、`utils`、`types`、契约类型）必须带 JSDoc。
- 类型级与函数级用多行块；对象类型属性用单行，写在字段上方：

```ts
/**
 * 把块级 Markdown 渲染成可编辑行。
 */
export const toRows = () => {};

export type Note = {
  /** 唯一 id。 */
  id: string;
};
```

- 注释描述「为什么」，不复述代码「做了什么」；实现改了要同步改注释，注释与实现不一致本身就是缺陷。

### 架构与可靠性补充

涉及状态设计、跨模块依赖、请求缓存、错误恢复、安全、测试或可访问性时，读
`references/architecture-and-reliability.md`，按场景检查。规则优先级为正确性与安全、
状态与副作用、模块边界、可访问性、性能；项目契约由项目规范确定。

### React 质量基线（review 必查）

- 不在组件内部定义组件（每次渲染重建、子树状态被破坏）。
- 条件渲染确保条件为布尔值；可能返回数字等值时用三元或显式布尔判断。
- 嵌套三元用 lint 拦，别靠缩进硬写：抽成 `resolveXxx` 纯函数返回字符串/配置，而不是三层 `? :`。
- 派生数据默认在渲染中计算；计算昂贵或下游确需稳定引用时考虑 `useMemo`。
  需要稳定的空数组或空对象可使用模块级常量，避免为简单表达式增加缓存。
- 列表/聚合逻辑：先建 `Map` 再查，别用 `filter` + `sort` 的嵌套循环；一次遍历能出结果就不要三次 `filter`。
- 数组累加禁止展开运算符重建（`arr = [...arr, x]` 在循环里是 O(n²)），改下标追加；不可变 API 用 `toSorted` / `toReversed`。
- 错误处理不许静默：`catch(() => {})` 会让失败伪装成正常态，至少给用户可见的提示或日志。
- 空态与错误态不许互相冒充：读失败时不能说「还没有数据」，空数组、加载中、越界下标（`index === -1`）都要有明确分支。
- 改接口就同步四处：前端类型、fixture、测试 mock、文档；只改一边就是下一轮的 bug。
- 收尾查残留：旧目录、旧引用字符串、已删页面、失效文档段落一并清掉再交付；删一个能力要连入口、实现、类型、测试、依赖、文档与专属注释一起删，判据是全仓 grep 该能力名除历史提交外 0 命中。
- 类名与用途一致：同一个类名被复用到语义不同的元素上就是命名缺陷（如 `.themeToggle` 同时用在「重启」按钮）。

### 逐条渲染的「×N」成本

列表、网格、缩略图、预览都是逐条渲染：单条的 DOM、解码位图、滤镜合成层会随条目数线性叠加，
几十条看不出来，上千条就是几百 MB 与掉帧。评审这类改动先问一句「这条会不会 ×N」。

- **每条的 DOM 也是成本**：瓦片 / 卡片里一排操作按钮，上千条就是几万元素；能收进菜单的别默认全摆。
- **逐条元素不挂 `backdrop-filter` / `filter`**：每层虚化都是一张按元素尺寸分配的合成层纹理；
  虚化只留给数量不随数据量变的浮层（遮罩、顶栏、控制栏）。
- **媒体按显示尺寸取**：缩略图按「显示宽 × 设备像素比」请求对应档位，列表里摆原图等于把整册解码
  位图铺在 DOM 上；原图只在预览层出现。
- **长列表要能离屏卸载**：撤图源或虚拟滚动，滚过一遍不该让位图整册常驻；卸载留一点宽限，
  避免来回扫视时反复挂载。
- **模块级缓存必须有上限与淘汰**：预取、抽帧、转换结果这类 `Map` 没有淘汰策略就等于泄漏；
  上限与 TTL 和缓存放在一起，写在注释里。
- **量法**：改前后各滚到底再回顶部静置，比对元素数、图源数、渲染进程内存是否回落；
  只看 JS 堆会漏掉解码位图与合成层。

### 依赖决策

装不装一个包，按三问：

1. 已在用的依赖里有等价件吗？有就用。确实不能用，把差异写在使用处的 JSDoc 头部，不留在脑子里。
2. 这个包的招牌能力会不会带出与项目约束冲突的第二套范式？会就不装；只要它某个通用小件，回第 1 问。
3. 以上都过了就装，哪怕只用它一个函数 / hook。

- **体积不是门槛**：按需引入在产物成立，看 ESM 产物与 `sideEffects: false`；dev 阶段 `optimizeDeps` 预打包只影响启动与缓存，不代表产物体积。
- **宽接口包窄类型**：要库的实现、但接口要窄时，在自己的文件 import 库，再以窄类型导出；既不自造整套实现，也不把宽类型铺给调用方。
- **装进来就要能删掉**：能力下线同一次改动里把包从 `package.json` 与 lockfile 移除；判据是全仓已经没有 import，不要留「以后也许用到」。

### 副作用收口与异步竞态

lint 一条都不会报，只能靠人看。三类问题都长在 `useEffect` 里：

- **清理**：`addEventListener` / 订阅式 API（`onXxx(cb)`、`.subscribe()`）、`ResizeObserver` /
  `IntersectionObserver`、`setInterval` / `setTimeout`、流式连接，必须在返回的清理函数里解掉；
  订阅式 API 要确认它确实返回了 unsubscribe，不能假设。
- **竞态**：快速切页或连点刷新时，旧请求的响应会覆盖新状态，表现是「数据闪回上一页」。
  用 `AbortController`，或用 `cancelled` 标记在清理函数里置位，落 state 前判断。
- **卸载 / 迟到响应**：`await` / `.then` 之后的 `setState`、通知、向父层回传，要么有取消 / 最新请求
  校验，要么有挂载标记；`finally` 里复位 loading 也要判。订阅 / 定时器清理之外，这是第二类必查。
- **回调依赖**：检查闭包实际读取的响应式值。配置变化后验证事件回调使用新值；为稳定引用省略依赖时，须有明确的最新值读取机制。
- **轮询纪律**：不为「保持最新」加后台 `setInterval`。只在进入页面、页面重新可见
  （`visibilitychange`）、窗口聚焦、手动刷新时取数；仅当有任务正在执行（启动 / 部署 / 进行中）
  才短暂按固定间隔刷新，任务结束立刻停。

自检方法（工具不报，自己 grep）：把所有 `addEventListener` / `onXxx` 订阅 / `setInterval` /
`new (Resize|Intersection)Observer` 列出来，逐个确认有清理；再查 `useEffect` 里的请求是否有
abort 或 cancelled 收口，以及 `await` 后写状态 / 通知前是否有挂载或最新请求守卫。

### 架构层面：上提共享与自动化

review 不只看这次改对了没有，还要看**这次改动暴露的规则 / 逻辑 / 步骤该不该离开本项目**。四个信号：

- **第二个项目就考虑共享包**：同一段逻辑、同一条约定、同一套校验在本项目两处出现 → 先按
  《公共化边界》上提；在第二个项目也出现 → 再考虑共享包。前提是两个以上项目会用且规则还会演进；
  「以后可能用到」不算理由，一次性的抽象只是把复杂度搬了个家。
- **多宿主只抽动作，不复制容器**：同一交互有页面、浮层、恢复窗等多个宿主时，删除 / 保存 / 翻篇 / 确认这些动作必须是一份共享 hook；宿主只提供数据源与落点，不得在自己的容器里重写业务分支。页面卸载、刷新或换宿主后也要能实例化同一份动作，不能靠已卸载宿主的旧闭包继续工作。
- **机器可判的别留成人判**：每次 review 都要靠眼睛确认的条目，说明它该被写成可执行检查（lint 规则 / 校验 CLI / CI 步骤 / 生成脚本）。判据是「这条规则能不能用代码表达」——能就别只留在清单里，人判的条目越多，执行越不一致。
- **工具只干自己领域内的事**：TS 规则 → `eslint-config` / `tsconfig`；一类文件的排版与结构 → 独立校验 CLI（零依赖、任何项目能跑）；需要模型判断的标准 → skill；项目特有的契约 → 该项目 `docs/` + `AGENTS.md`。为了「统一入口」把语言规则塞进不对口的工具，是负债不是收敛。

落点速查：

| 东西 | 落点 |
| --- | --- |
| 可机器判的语言 / 格式规则 | `@liangqingda/eslint-config`、`@liangqingda/tsconfig` |
| 跨项目通用、但要遍历文件才能判的规则 | 共享校验 CLI（`liangqingda-check-scss` 这类，随 eslint-config 包分发） |
| 需要模型判断的标准（拆分、公共化、性能、竞态、架构判据） | skill（本节） |
| 文档写法、Markdown 编辑器安全、UI 交互 / 层叠 / 命中区 | `best-docs` / `best-markdown-editing` / `best-ui-interactions` |
| 单个项目的契约、目录约定、流程 | 该项目 `AGENTS.md` + `docs/` |

上提前的成本核算：共享包要发版本、各项目升级、CI 都要覆盖，只有「两个以上项目会用 + 规则还会继续演进」才值得；判断类规则硬塞进 lint 会逼出一堆 `eslint-disable`，那是把规范变成噪音。

发现之后的动作：**能当场改就当场改**（本项目与共享包一起改，一次说清影响面）；需要发版本或推远程的，说清影响与升级方式，别默默改完当没发生。

### 两轮自检

改完代码走两轮，两轮查的不是同一份清单：

- **第一轮全量**：按《Review 时的判据顺序》逐项过，发现问题当场改。
- **第二轮只看最终 diff 新引入的问题**：把 diff 当别人的代码，重跑命令；查归位、重复实现、注释与实现是否对上、该同步的文档是否漏了、原问题有没有换个形式藏起来。
- **第二轮又动了代码，就再跑一次命令**；命令全绿 + 第二轮不再发现新问题才算收尾。回复里写清第二轮结果，没有也要写「第二轮无新增问题」。

### Review 时的判据顺序

1. 功能与数据流是否正确（错误态、空态、越界、并发），以及输入和权限边界是否安全。
2. 副作用是否收口（监听 / 订阅 / 定时器清理、请求竞态、轮询纪律）。
3. 是否有 O(n²) / 重复计算 / 无谓重渲染；逐条渲染的成本会不会随条目线性失控
   （逐片滤镜、全尺寸解码、无上限缓存）。
4. 分层与公共化边界是否归位（类型、纯函数、常量、组件边界、UI / 逻辑是否分开、公共件有无页面语义、props 是否在中转）。
5. 样式与命名（块间空行、选择器列表、行尾空格、类名语义、与数据长度的隐式耦合）。
6. import 分组是否符合共享 `import/order`（不要自己加例外）。
7. 架构层面：这次暴露的规则 / 逻辑 / 步骤有没有该上提共享（package 或 skill）、该自动化的东西，工具落点对不对口。

以上第 4、6 条的一部分已由 `@liangqingda/eslint-config` 强制；第 5 条的排版（块间空行、选择器列表、行尾空格）与类名的**书写**（非 ASCII、数字/连字符开头、下划线、同文件混用 camelCase 与 kebab-case）由 `liangqingda-check-scss` 机器判；类名是否表达用途、与数据长度的隐式耦合仍需人判——判断类硬塞进 lint 只会换来 `eslint-disable`。
