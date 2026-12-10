---
name: best-ui-interactions
description: Review UI interaction and layout defects that static checks cannot catch — nested click targets, hover hit areas, popover open/close timing, collapse animation, stacking contexts, context provider boundaries, cross-column table alignment, and style-scope / library-override precedence. Use when building or debugging interactive UI in React/CSS. 触发：嵌套点击、hover 命中区、弹层开合、折叠动画、层叠上下文、Provider 边界、样式选择器失效、组件库覆盖不生效。
---

# UI Interactions

这些不是审美偏好，每一类都有确定的触发模型。修的时候改事件归属、命中区或层叠上下文，
不要只在出问题的位置补一个视觉补丁。

## 点击语义只落一处

- 一个区域只承担一种点击语义。外层可点行里再放按钮时，内层动作先停止冒泡，外层切换只执行一次。
- 需要区分「点开」与「点外关闭」时，在指针按下那一刻把开合意图记进 ref；`click` 先按这个手势
  收口，再读实时状态兜底。只读 `click` 时的 `open` 状态，会在同一次点击里先关后触发底层动作。
- 同一弹层只留一个开合入口；不要在 document 上叠多个 outside-close 监听，也不要用延迟定时器
  猜点击顺序。

## Hover 命中区跟视觉单元一致

- 整行 / 整段高亮挂在祖先行、段的 `:hover` 上向下传，不要只挂在内部按钮上；否则悬停在
  内边距、间隙处不会亮。
- 选择器限定到直接子级操作元素（如 `> button`），不要用后代选择器扫到同段其它瓦片按钮。
- 命中区要覆盖视觉上属于同一行的留白；只覆盖文字或图标会让用户觉得「有时灵有时不灵」。

## 居中与间距

- 居中 flex 行里混图标与文案时，文案不要 `flex: 1` 拉伸；图标与文案作为一个整体交给容器
  `justify-content: center`。
- 上下留白用对称的 `padding-block`，不要在业务里另写 `padding-top` / `padding-bottom`；
  垂直居中沿用单元格或容器默认的 `vertical-align`，别重复声明。
- 跨列的分组 / 标题行，标题要对齐全行，不是只对齐首列；对齐档位由共享标题组件提供参数，
  不在一处写死。

## 折叠动画按实测高度

- flex 列 + grid 壳里，`0fr` 或直接写 `height` 往往收不拢；用 hook 实测 `max-height`，
  从当前高度过渡到 0，收起态样式表保留 `max-height: 0`，内层加 `overflow: hidden`。
- 后台隐藏标签页会冻结 CSS 过渡，不要用那里的截图或时序判断动画失效。
- 收起后若仍露出内容，先查内层是否溢出、再查起始高度是否被压缩器当初始值删掉。

## 层叠上下文与 Portal

- 页面根带 `z-index`（尤其全屏 `position: fixed` 铺满）时，页面内部所有浮层都被关进同一个
  层叠上下文，和弹窗的 `z-index` 不再同级比较；此时把 `z-index` 调到 999 也不会浮到弹窗上面。
- 必须压在弹窗外层的浮层用 `Portal` 挂到文档级，不要继续在页面内加码。
- 同一层叠层级只留一个负责人；不要用任意大数字互相压，先问「谁应该创建层叠上下文」。

## Context / Provider 边界

- 消费组件必须是 Provider 的 `children`。页面组件在自己的顶层读 context，拿到的是默认值；
  看起来「状态改了但没变化」，先查读取层级，不要先怀疑状态没更新。
- Provider 包在 `children` 外边；需要读状态的组件由它作为 `children` 挂进去。
- 验证看真实 DOM 上的目标类名 / 属性是否出现，不只看 typecheck 和 props 传递。

## 样式作用域与覆盖优先级

样式写对了却不生效，先判这三层，别急着加权重或 `!important`：

- **作用域被改写**：CSS Module 会给类名加哈希，写在组件样式里的「组件库 / 布局写在 DOM 上的全局类」
  规则会静默失效（选择器命中不到）。这类规则只能写进全局样式入口。
- **内联样式优先**：元素上写死的内联 `cursor` / `color` 等，类选择器压不过，此时 `!important` 是
  唯一出口，并要在注释里写明原因。
- **库规则特异性更高**：组件库按自身变量（尺寸、offset）生成规则，特异性高于 `styles` 生成的类，
  传 `styles` 补偿会被压掉；正解是改结构让位（由外层让出轨道 / 内边距），不是在库值上再加一层。
- **业务静态规则反压库交互态**（上一条的反面）：为固定列 / 玻璃层 / 选中态给行、卡片容器新增一条静态
  `background`（或 `color` / `border`）时，它的选择器常比库自带的 `:hover` / `:active` / 选中规则特异性更高，
  把悬停 / 按压 / 选中高亮盖成静态色，看着像「交互态没了」。别删静态底（固定格 `inherit`、玻璃铺层还靠它）：
  改用更高权重、或借库挂的状态标记（如 `[data-hover]`）把交互态重新让出来。新增静态底色前先列它命中哪些
  既有选择器、比一遍特异性，确认没压掉 `:hover` / `:active` / 选中 / 库状态类。

## 自检

- 每个可点容器：点击由谁处理？内层是否停止冒泡？点外关闭是否用了指针按下的手势？
- 每个 hover：把指针移到内边距、间隙、边界，高亮是否仍然触发？会不会带起同段其它按钮？
- 每条新增静态背景 / 底色层（固定列、玻璃、选中底）：它命中哪些既有选择器？特异性是否压掉了库的
  `:hover` / `:active` / 选中 / 状态类？这条不起浏览器，比权重即可查。
- 每个折叠：实测 `max-height` 是否生效？收起后内层是否还溢出？
- 每个浮层：它处在哪个层叠上下文？是否必须用 Portal？
- 每个 context：消费组件是不是 Provider 的子级？默认值是不是被当成了真实状态？

## 落位

- 本 skill 只放跨项目的交互 / 布局判据。
- 具体页面名、组件路径、断点值、复现步骤写在项目的 `docs/` 或组件 `README.md`；项目文档不要
  再抄一份通用修法。
