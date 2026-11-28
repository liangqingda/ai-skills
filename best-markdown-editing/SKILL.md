---
name: best-markdown-editing
description: Build or review Markdown editing surfaces with a safe parse-to-model round trip, document-specific editor slots, and lossless fallback for unknown syntax. Use when editing Markdown in a React app, adding block editors, or changing parse/serialize behavior. 触发：Markdown 编辑器、块编辑、解析回写、往返一致。
---

# Markdown Editing

编辑能力的目标是**往返逐字一致**，不是「尽量多解析几种写法」。解析器不保证的写法，
宁可整块降级成源码，也不要解析后重排。

## 职责边界

公共预览 / 编辑壳只提供插槽：一份 Markdown 快照 + `onChange` 草稿回传（需要定位时再加
`onHandleReady` 一类能力）。**编辑逻辑按文档类别放在页面目录里**；通用的解析、控件才上提。

不要在通用预览组件里为某一类文档写编辑分支。

## 分三层

1. **页面适配层**：把公共插槽接到本页的编辑器；
2. **受控控件**：按块渲染编辑界面，只改用户实际编辑的块；
3. **解析 / 回写**：正文 ↔ 块模型，纯函数，放页面 `utils/` 或共享包。

预览态与保存始终用**未筛选原文**；筛选只影响展示，不进入保存链路。

## 数据安全底线

- 判据是**往返是否逐字一致**，不是结构白名单：任何解析器无法保证往返不丢结构的写法，
  整块降级为「源码文本块」，让用户直接改原文，不硬解析后重排。
- 新增块类型要同时改解析与序列化两侧；只改一侧就是下一轮的丢格式 bug。
- **不要走 contentEditable + DOM 反向序列化**：会丢格式、和 React 抢 DOM，父级刷新时编辑内容
  还会当场消失。

## 验证

- 对真实文件做 `parse → serialize` 逐字 diff，而不是只看渲染截图；
- 夹具覆盖：未知语法降级、嵌套结构、实体、属性、表格单元内标签等高风险形态；
- 块操作（增删行 / 移动块）只允许动目标块，其余块逐字不变；
- 撤销栈按「步数 + 总字节」双重封顶；只按固定步数裁剪会让长文档的栈随篇幅线性吃内存。

## 审查信号

出现以下任一条就停下来补判据，不要继续加解析分支：

- 解析器遇到不认识的结构时「尽量猜」而不是降级；
- 保存后的文件与打开时不是逐字一致；
- 编辑控件为了对齐而把组件库输入框全部覆盖成原生 `<input>` / `<textarea>`（只有编辑器表层可以，
  且要写明理由）；
- 通用预览组件里出现某类文档的名词 / 字段 / 模板判断。
