---
name: best-ui-interactions
description: Cross-stack criteria for how a UI behaves — hit areas and click ownership, stacking and overlays, hover/focus feedback, collapse, motion tiering and duration, reduced-motion fallback, and loading states (skeleton / mask / spinner). Use when building or debugging interactions, transitions, show/hide timing, or "still loading" presentation. Examples are CSS/React; each section ends with SwiftUI / Android mapping. 触发：交互、命中区、层叠、浮层、hover、焦点、折叠、动效、时长、曲线、减少动态、加载态、骨架、遮罩、转圈。
---

# 表现层：交互、动效与加载态

判据跨栈成立：Web（React/CSS）、SwiftUI/UIKit、Android Compose 是同一套问题，只是 API 不同。
正文以 CSS / TSX 举例，每节末尾给其他栈的映射；**具体数值、令牌名与落点目录写在各项目 `docs/`**。

两处不在本技能：**方向归属与键位归外壳**（键位、翻页方向由触发处声明）见 `best-reuse-boundaries`；
「这条规则该落 docs 还是目录 README」见 `best-docs`。

## 一、命中区与点击归属

- 每个动作只有一个所有者：优先并列的语义控件，不在可点击行里嵌可点击块；行本身也接点击时，内层动作
  必须阻断冒泡。
- hover 与点击区跟视觉单元一致，包含 padding；选择器限定到目标子元素，避免兄弟控件继承无关状态。
- 命中区可以大于视觉块，别反过来（视觉很大、只有图标能点）。

```tsx
// 内层动作先停冒泡，再执行自己的事
<button onClick={(event) => { event.stopPropagation(); onOpen() }}>打开</button>
```

**其他栈**：SwiftUI 用 `.contentShape(Rectangle())` 把留白纳入命中；`.onTapGesture` 与外层手势冲突时，
内层优先、用 `.highPriorityGesture` 或显式布尔传递意图。Android 用 `Modifier.clickable` 的 `indication`
边界 + 最小触控 48dp。

## 二、层叠与浮层

- 改 `z-index` 之前先查裁切与层叠上下文：`overflow: hidden`、`transform` / `filter` / `opacity` 都会
  新建上下文，子元素再大的 `z-index` 也出不去。要逃出祖先才用 Portal / overlay 容器，并让它跟随
  触发器的弹窗与焦点范围。
- 开合状态只有一个真源，与触发器协调外部关闭；同一个手势既关闭又重开时，在 pointerdown 记下意图，
  键盘激活也要覆盖。
- 浮层要有键盘路径：Esc 关闭、关闭后焦点回到触发器、禁用态不参与。

```css
/* 被父级 transform 建了层叠上下文时，子浮层抬多高都出不去 —— 改挂载点，不是改数字 */
.modal-host { transform: translateZ(0); }
```

**其他栈**：SwiftUI 用 `.sheet` / `.popover` / `.overlay` 的层级语义，不手写绝对定位叠窗；macOS 多窗口
按窗口层级而不是视图序。Android 用 `Dialog` / `Popup`，不靠 `elevation` 抢层级。

## 三、状态与交互反馈

- hover / 按下 / 选中 / 禁用四种状态各自可辨，且加静态底、边框、文字色时不要盖掉它们；被盖掉要先
  还原基础层再补状态层。
- 指针进入的延迟只挂在「进」的那一态；指针离开立刻按基础态收回。
- 可点击整块要有指针与反馈（光标、hover 底、按下态），不能只有文字像链接。
- 焦点环不许用 `outline: none` 单独消掉；只换实现，不取消可见焦点。

**其他栈**：SwiftUI 用 `.buttonStyle` 统一按下与 hover（macOS `onHover`）；Android 用 `indication` +
`interactionSource`，别每处自己写 `Modifier.pointerInput`。

## 四、折叠与尺寸过渡

- 优先用现成组件的折叠行为或合适的 CSS 方案；需要量高度的就量，并考虑内容变化与溢出。
- 过渡尺寸用**能被撑开的量**（`flex`、`max-height`、容器内 `if` 配过渡），起始值按实测钉住；
  不逐帧写 JS 算布局。
- 开与关都要验：被打断的过渡、隐藏页签里动画被挂起、内容变短后的回弹。

```css
/* 折叠高度：起始值实测钉住，内容变长靠容器测量更新 */
.collapse { max-height: var(--measured-height); overflow: hidden; transition: max-height 220ms var(--ease-layout); }
```

**其他栈**：SwiftUI 用容器内 `if` + `.transition`，起始值实测；不要对 `.frame` 做动画。Android 用
`AnimatedVisibility` / `animateContentSize`。

## 五、动效

### 曲线只有一套，按语义分五档

业务代码禁止裸写曲线字面量（`ease`、`ease-out`、`cubic-bezier(...)`、`.easeInOut`、`.spring()`），
一律取项目令牌。

| 令牌 | 判据（语义，不是外观） |
| --- | --- |
| `standard` | 常规状态变化：颜色、背景、边框、阴影、透明度、小元素位移、淡入淡出 |
| `emphasized` | 有方向的大位移：整条滑出、飞入落点、工具栏浮出、换页时正文滑入 |
| `layout` | 布局尺寸变化：宽度、`flex` 分配、折叠高度、面板高度 |
| `exit` | 退场 / 收起 / 折叠 / 关窗：起步慢、收得进去 |
| `spring` | 落点回弹：只给「缩回迷你窗」「图标由小长到落点」这类一步到位的收尾 |

`linear` 只给持续旋转的等待指示；循环呼吸类用 `standard`；只变透明度或颜色也用 `standard`。

```css
:root { --ease-standard: cubic-bezier(.2, 0, 0, 1); --ease-emphasized: cubic-bezier(.2, 0, 0, 1); }
.panel { transition: opacity 120ms var(--ease-standard); }
```

**其他栈**：SwiftUI 收在一个 `Motion` 常量文件（`.easeInOut(duration:)` / `.snappy` 之类只在常量里出现）；
Android 用 `MotionScheme` / 自定义 `Easing`，不散写 `tween(300)`。

### 时长按「变化面积 / 距离」分档

时长不设全局唯一值：同一语义在不同面积下就该不同。分档维度（参考区间，项目令牌表为准）：

| 变化范围 | 参考 | 判据 |
| --- | --- | --- |
| 只换色、不挪位 | 100–140ms | 颜色、文字、背景、行状态 |
| 小元素位移、浮层显隐 | 140–180ms | 位移不超过自身尺寸 |
| 整块在动，或尺寸在变 | 200–260ms | 面板、抽屉、折叠、布局尺寸 |
| 整屏 / 整窗移动（同一时刻只一个） | 360–420ms | 大区块展开、整窗进出全屏 |
| 距离跨越大半个屏幕 | 520–560ms | 跨区域飞行、收起落点 |
| 循环指示 | 900ms 旋转 | 只表达「还在进行」 |

- **延迟不是时长**：「静止 1 秒后收起」的 1 秒是延迟，口径写进交互文档。
- 一次性提示的停留时间（自动淡出、不打断操作）单独记，不按上面分档。
- 循环与提示类动画只表达状态，不用来表达「可点」「加载完成」。

### 只动合成 / 绘制属性

- 首选 `transform` / `opacity`（SwiftUI 对应 `.offset`、`.scaleEffect`、`.opacity`）；其次颜色、背景、
  边框、阴影这类可插值的绘制属性。
- **不动布局属性**：`width` / `height` / `top` / `left` / `frame`，也不逐帧读几何算布局。
- 确需过渡尺寸时见《四、折叠与尺寸过渡》。
- 用户正在直接操作的尺寸变化不播动画（拖窗口边缘、拖分隔条、拉伸画布）。
- 不要给逐条渲染的元素常挂 `filter` / `backdrop-filter` / `.blur`：每一条都要一张合成层纹理，
  成本随条数线性叠加；`opacity: 0` 也照样提升合成层。需要虚化的只留少量浮层。

### 进和退不是一条

- 进场可以慢、可以有轻微过冲（回弹只落在终点）；退场更快，只做淡出 + 轻微缩放，不做大位移。
- **退场时长不超过进场。**
- hover / 指针进入的延迟只挂「进」；离开立刻按基础态收回。

### 减少动态由动画自己兜底

- 每处动画自己读系统设置并短路给终态：Web 用 `prefers-reduced-motion` 媒体查询 + JS 的
  `prefersReducedMotion()`；SwiftUI 用 `@Environment(\.accessibilityReduceMotion)`；Android 读
  `Settings.Global.ANIMATOR_DURATION_SCALE` / `LocalMotionDurationScale`。
- **不做全局一刀切禁用**：漏写的视图会被一起掩盖，问题留到用户报上来才发现。
- 被降级的是位移、旋转、缩放、3D 与视差；纯透明度过渡通常可保留。

```css
@media (prefers-reduced-motion: reduce) {
  .panel { transition: opacity 120ms linear; } /* 或直接置 none，退场只留 opacity + visibility */
}
```

### 方向由触发处声明

翻上一条 / 下一条、换前一篇 / 后一篇：方向由按下的那一下传（`previous` / `next`，或 `prev`）。
共享视图不许按序号大小或总数反推——只有两条时序号变化完全一样，反推必然反。
方向错的表现是「按的是下一条，画面却从反方向进」：先查触发处有没有把方向传下来，不要先怀疑时长。
判据与键位归属见 `best-reuse-boundaries`。

### 动效期间不许出加载态

换条 / 换页若播滑动，新内容的转圈不许跟着滑入的画面闪一下，也不许「滑完空一拍」——画面就绪即落地，
不等动画收场才放开。加载态形态见下一节。

## 六、加载态

### 两问判据

1. **手上有没有旧内容可压？** 有就压遮罩，不清空、不铺骨架——把旧列表抽走会闪一屏。
2. **没有旧内容时，有没有可同构的形态？** 有「行 / 瓦片」就铺骨架，条数只给形状、不铺满一屏；
   没有可同构的东西就居中转圈。

| 场景 | 形态 |
| --- | --- |
| 首屏、无旧内容，形态可预知（表格 / 列表 / 网格） | 骨架，与终态同构 |
| 首屏、整块只有一个实体（连接、清单、首次取数） | 居中转圈 |
| 已有旧内容再取数（切目录、手动刷新、换数据源） | 遮罩 + 居中转圈，旧内容留在下面 |
| 条目行上的动作（打开中、保存中、解码中） | 就地小转圈 |
| 弹窗 / 独立窗正文 | 遮罩 + 转圈，不铺同构骨架 |
| 路由 chunk 还没下载到 | 内容区占位（铺满并居中） |

### 禁止

- **加载中出空态**：空态只表示「拿到结果、确实为空」；加载中渲染「还没有 ×」是把两种状态混成一个。
- **文字占位**：「正在读取…」既不是骨架也不是空态，读起来像失败提示，尺寸还随文案变。
- **首屏空白**：没有骨架可选时至少给居中转圈。
- **加载时给刷新按钮转圈**：按钮像消失；刷新反馈由内容区的骨架 / 遮罩承担。
- **骨架铺满屏**：条数给形状不给满屏，也不给筛选栏、分页这类「还没到的结构」铺骨架。
- **表头空掉**：表格骨架行放表体位置，表头照常显示，读到内容整块替换。
- **整块还没挂载时先出空态**：给同高的块骨架。

### 刷新与首开分开

- 刷新属于「有旧内容可压」那一档：遮罩盖整扇、内容不撤，遮罩撤掉就是新内容，不出现「先消失再出现」。
- 首开 / 换条 / 换篇才置 `loading`：只盖内容区，导航区在首开时不可点。
- 同一页的列表与表格可以各自判；但同一个内容区不许一会儿骨架一会儿文字。

**其他栈**：SwiftUI 用 `.redacted(reason: .placeholder)` 做同构骨架、`ProgressView()` 居中、`.overlay`
压遮罩；Android 用 `Shimmer` / 占位盒 + `CircularProgressIndicator`，遮罩盖内容区而不是整页。

## 七、自查

1. 命中区与视觉块一致，内层动作停了冒泡，键盘路径与 Esc 都走通；
2. 改 `z-index` 前查过裁切与层叠上下文，浮层挂载点对；
3. hover / 按下 / 选中 / 禁用四态都还能看出来；
4. 曲线与时长从项目令牌取，没有裸写的曲线与秒数，时长落在对应面积档；
5. 只动合成 / 绘制属性，逐条渲染的元素没有常驻滤镜；
6. 读了系统「减少动态」并短路给终态；
7. 退场时长不超过进场，同一时刻只有一个大位移；
8. 加载态按两问判过，没有加载中空态、文字占位、空表头，也没有与滑动抢拍。

## 八、各栈落点（只换这一层）

| 项 | Web | SwiftUI | Android |
| --- | --- | --- | --- |
| 曲线令牌 | `:root` 变量 + easing 常量模块 | `Motion` 常量文件 | `MotionScheme` / 自定义 `Easing` |
| 施加动画 | `transition` / `@keyframes` / Web Animations | `withAnimation` / `.animation(_:value:)` / `.transition` | `animate*AsState` / `AnimatedVisibility` |
| 减少动态 | `prefers-reduced-motion` | `@Environment(\.accessibilityReduceMotion)` | `LocalMotionDurationScale` |
| 骨架 | `Skeleton` 系组件 | `.redacted(.placeholder)` | `Shimmer` / 占位盒 |
| 遮罩 | 浮层 + 居中 `Loader` | `.overlay` + `ProgressView` | `Box` + `CircularProgressIndicator` |

落点目录、令牌命名与具体数值写在各项目 `docs/`；本技能只判「怎么算同一套、动什么、进退怎么取、
谁来兜底、加载态选哪种」。
