---
name: review-code
description: 对代码仓库做带证据的五维评审——bug、性能与内存、架构、规范（命名/目录/文档/lint），并按技术栈换判据（React/Vue SPA、Swift/iOS、Node/TS 服务端、Java/Spring、Python、Go）。每条结论带 file:line 与证据、给最小修法，按 P0~P2 排序，默认只报不改。用于「review 一下这个 repo」「审这段代码 / 这个 PR / 这个目录」「看看有没有 bug、性能问题、架构债、规范问题」。不适用于：只跑 lint 或格式化、审文案或合同、渗透测试。
---

# Review Code —— 仓库代码评审

把「这个仓库有什么问题」变成一份**能核对的清单**：每条指到 `file:line`、给得出证据、说清影响、给最小修法。

## 三条定调

1. **项目规范优先**：仓库自己的 `AGENTS.md`、`docs/`、`.swift-format`、`eslint.config.js` 等先读；与任何通用判据冲突时以项目为准。
2. **没有证据的不报**：没读到的代码不推断、不靠框架常识猜「这里八成没做判空」。读不到就写进「未覆盖范围」。
3. **只报有影响的**：lint 已能自动挡住的不占条目，纯风格偏好不报（除非仓库自己规定了格式）。

## 流程

1. **勘察**：`sh scripts/survey.sh <仓库路径>` 一次拿到规模、栈、配置、热点文件、体量异常文件；再读项目约定与入口。
2. **定范围**：三类 scope 决定抽样方式，见 [`references/workflow.md`](references/workflow.md)（改动 diff / 指定目录 / 全仓）。
3. **按栈加载判据**：按 [`references/stacks.md`](references/stacks.md) 路由到对应栈文件，并复用仓库里已有的 `best-*` 规则 skill，**不重复推导**。
4. **逐维取证**：四个维度分别过一遍（见下表），命中的就地取代码片段或命令输出当证据。
5. **收敛输出**：去重、按 P0~P2 排序、套 [`references/report.md`](references/report.md) 的骨架。

## 四个维度

| 维度 | 要回答的问题 | 判据 |
| --- | --- | --- |
| bug | 边界输入会怎样、出错路径谁兜、并发时谁共享状态、状态何时失效 | [`references/dimensions.md`](references/dimensions.md#a-bug正确性) |
| 性能与内存 | 数据量 ×10 会怎样、热路径上有没有 IO、内存和并发有没有上界 | [同上](references/dimensions.md#b-性能与内存) |
| 架构 | 一处改动会不会多处炸、依赖方向有没有反向、第二份真相在哪 | [同上](references/dimensions.md#c-架构) |
| 规范 | 新人能不能靠目录找到东西、CI 能不能自动挡住 | [同上](references/dimensions.md#d-规范) |

## 交付

- 默认**只报不改**：输出清单，不动代码。用户说「顺手修」时才改，且按仓库 `AGENTS.md` 的提交口径走一次提交、不顺手重排格式。
- 默认在对话里给报告；用户要文件时再落盘，位置让用户定，不擅自往仓库里写。

## 阅读指南

| 文件 | 什么时候读 |
| --- | --- |
| `references/workflow.md` | 开审前：定 scope、抽样预算、取证要求、大仓分片 |
| `references/dimensions.md` | 逐维过的时候：每维的信号清单与「不算问题」 |
| `references/stacks.md` | 勘察出栈之后：路由到栈文件与已有 skill |
| 栈文件（按命中读一份） | [react](references/stacks/react.md) · [swift](references/stacks/swift.md) · [node-ts](references/stacks/node-ts.md) · [java](references/stacks/java.md) · [python](references/stacks/python.md) · [go](references/stacks/go.md) · [generic](references/stacks/generic.md)：该栈的具体高危信号、可跑命令、常见误报 |
| `references/report.md` | 写报告时：严重度、条目模板、骨架、反模式 |
| `scripts/survey.sh` | 勘察阶段，只读，可重复跑 |
