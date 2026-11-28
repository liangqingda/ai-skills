---
name: best-react-code
description: Client-side React performance optimization guidelines (adapted from Vercel Engineering, trimmed to client-only React/SPA — Vite/CRA/plain React). This skill should be used when writing, reviewing, or refactoring client-side React code to ensure optimal performance patterns. Triggers on tasks involving React components, client-side data fetching, bundle optimization, or performance improvements in client-rendered apps.
license: MIT
metadata:
  author: vercel (adapted)
  version: "1.0.0"
---

# Client-Side React Best Practices

Comprehensive performance optimization guide for client-side React applications (Vite / CRA / plain React SPA). Contains 45 rules across 5 categories, prioritized by impact to guide automated refactoring and code generation. Server-side / SSR-specific rules (RSC, Next.js API Routes, Server Actions, hydration) are intentionally excluded.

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

For the complete guide with all rules expanded: `AGENTS.md`

## 工程约定（跨项目通用）

本节是「需要判断、规则写不出来」的那部分约定，对任何 React + TS 项目都成立。
**分工前提**：机器能判的别写在这里。

| 约定类型 | 落点 |
| --- | --- |
| import 分组与空行、内联 type、命名、单文件行数上限、语句间空行、禁嵌套三元、禁数组变异 | `@liangqingda/eslint-config`（`eslint .` 直接拦） |
| 编译期严格度 | `@liangqingda/tsconfig`（新项目用 `strictest.json`） |
| 拆分维度、性能反模式、注释语义、什么时候 memo、review 判据 | 本节（模型判断） |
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
- 判定「该上提」的信号：同一段逻辑/类型/常量出现**第二处引用**；单文件超过 300 行（lint 会报）；
  一个文件里出现两套互不相关的状态机。
- 组件目录里 `index.tsx` 与 `index.scss` **成对存在**（哪怕样式文件暂时只有注释）：样式跟着组件走，
  否则下次改样式时要先猜它属于谁。
- 反例：把组件里的 props 类型留在 `index.tsx` 里、把纯格式化函数留在组件文件中、把 6 个类型重复写在两个服务文件里。
- 组件内部的局部变量、别名不要与 import 进来的组件 / 函数同名（两个图标别名都叫 `Icon`、
  局部状态叫 `Header` 之类）；重名后代码读起来会分不清哪层是哪层。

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

### React 质量基线（review 必查）

- 不在组件内部定义组件（每次渲染重建、子树状态被破坏）。
- 条件渲染用三元，不用 `&&`（避免渲染出 `0` / 空串）。
- 嵌套三元用 lint 拦，别靠缩进硬写：抽成 `resolveXxx` 纯函数返回字符串/配置，而不是三层 `? :`。
- 派生数据先 `useMemo`，且 memo 的返回值要稳定：空数组/空对象提到模块级常量，别在 render 里 `[]`。
  只用一次、依赖都是原始值的简单表达式不要套 `useMemo`。
- 列表/聚合逻辑：先建 `Map` 再查，别用 `filter` + `sort` 的嵌套循环；一次遍历能出结果就不要三次 `filter`。
- 数组累加禁止展开运算符重建（`arr = [...arr, x]` 在循环里是 O(n²)），改下标追加；不可变 API 用 `toSorted` / `toReversed`。
- 错误处理不许静默：`catch(() => {})` 会让失败伪装成正常态，至少给用户可见的提示或日志。
- 空态与错误态不许互相冒充：读失败时不能说「还没有数据」，空数组、加载中、越界下标（`index === -1`）都要有明确分支。
- 改接口就同步四处：前端类型、fixture、测试 mock、文档；只改一边就是下一轮的 bug。
- 收尾查残留：旧目录、旧引用字符串、已删页面、失效文档段落，一并清掉再交付。
- 类名与用途一致：同一个类名被复用到语义不同的元素上就是命名缺陷（如 `.themeToggle` 同时用在「重启」按钮）。

### 副作用收口与异步竞态

lint 一条都不会报，只能靠人看。三类问题都长在 `useEffect` 里：

- **清理**：`addEventListener` / 订阅式 API（`onXxx(cb)`、`.subscribe()`）、`ResizeObserver` /
  `IntersectionObserver`、`setInterval` / `setTimeout`、流式连接，必须在返回的清理函数里解掉；
  订阅式 API 要确认它确实返回了 unsubscribe，不能假设。
- **竞态**：快速切页或连点刷新时，旧请求的响应会覆盖新状态，表现是「数据闪回上一页」。
  用 `AbortController`，或用 `cancelled` 标记在清理函数里置位，落 state 前判断。
- **轮询纪律**：不为「保持最新」加后台 `setInterval`。只在进入页面、页面重新可见
  （`visibilitychange`）、窗口聚焦、手动刷新时取数；仅当有任务正在执行（启动 / 部署 / 进行中）
  才短暂按固定间隔刷新，任务结束立刻停。

自检方法（工具不报，自己 grep）：把所有 `addEventListener` / `onXxx` 订阅 / `setInterval` /
`new (Resize|Intersection)Observer` 列出来，逐个确认有清理；再查 `useEffect` 里的请求是否有
abort 或 cancelled 收口。

### 架构层面：上提共享与自动化

review 不只看这次改对了没有，还要看**这次改动暴露的规则 / 逻辑 / 步骤该不该离开本项目**。四个信号：

- **第二次出现就上提**：同一段逻辑、同一条约定、同一套校验在第二个地方出现（两个模块、两个项目）就该上提；「以后可能用到」不算理由，一次性的抽象只是把复杂度搬了个家。
- **多宿主只抽动作，不复制容器**：同一交互有页面、浮层、恢复窗等多个宿主时，删除 / 保存 / 翻篇 / 确认这些动作必须是一份共享 hook；宿主只提供数据源与落点，不得在自己的容器里重写业务分支。页面卸载、刷新或换宿主后也要能实例化同一份动作，不能靠已卸载宿主的旧闭包继续工作。
- **机器可判的别留成人判**：每次 review 都要靠眼睛确认的条目，说明它该被写成可执行检查（lint 规则 / 校验 CLI / CI 步骤 / 生成脚本）。判据是「这条规则能不能用代码表达」——能就别只留在清单里，人判的条目越多，执行越不一致。
- **工具只干自己领域内的事**：TS 规则 → `eslint-config` / `tsconfig`；一类文件的排版与结构 → 独立校验 CLI（零依赖、任何项目能跑）；需要模型判断的标准 → skill；项目特有的契约 → 该项目 `docs/` + `AGENTS.md`。为了「统一入口」把语言规则塞进不对口的工具，是负债不是收敛。

落点速查：

| 东西 | 落点 |
| --- | --- |
| 可机器判的语言 / 格式规则 | `@liangqingda/eslint-config`、`@liangqingda/tsconfig` |
| 跨项目通用、但要遍历文件才能判的规则 | 共享校验 CLI（`liangqingda-check-scss` 这类，随 eslint-config 包分发） |
| 需要模型判断的标准（拆分、性能、竞态、架构判据） | skill（本节） |
| 单个项目的契约、目录约定、流程 | 该项目 `AGENTS.md` + `docs/` |

上提前的成本核算：共享包要发版本、各项目升级、CI 都要覆盖，只有「两个以上项目会用 + 规则还会继续演进」才值得；判断类规则硬塞进 lint 会逼出一堆 `eslint-disable`，那是把规范变成噪音。

发现之后的动作：**能当场改就当场改**（本项目与共享包一起改，一次说清影响面）；需要发版本或推远程的，说清影响与升级方式，别默默改完当没发生。

### Review 时的判据顺序

1. 功能与数据流是否正确（错误态、空态、越界、并发）。
2. 副作用是否收口（监听 / 订阅 / 定时器清理、请求竞态、轮询纪律）。
3. 是否有 O(n²) / 重复计算 / 无谓重渲染。
4. 分层是否归位（类型、纯函数、常量、组件边界、超行数）。
5. 样式与命名（块间空行、选择器列表、行尾空格、类名语义、与数据长度的隐式耦合）。
6. import 分组是否符合共享 `import/order`（不要自己加例外）。
7. 架构层面：这次暴露的规则 / 逻辑 / 步骤有没有该上提共享（package 或 skill）、该自动化的东西，工具落点对不对口。

以上第 4、6 条的一部分已由 `@liangqingda/eslint-config` 强制；第 5 条的排版（块间空行、选择器列表、行尾空格）与类名的**书写**（非 ASCII、数字/连字符开头、下划线、同文件混用 camelCase 与 kebab-case）由 `liangqingda-check-scss` 机器判；类名是否表达用途、与数据长度的隐式耦合仍需人判——判断类硬塞进 lint 只会换来 `eslint-disable`。
