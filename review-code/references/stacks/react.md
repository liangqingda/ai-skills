# React / Vue SPA

## 识别

`package.json` 里有 react / vue / svelte，且构建走 vite / webpack / next / nuxt（纯前端或 SPA）。服务端 Node 部分另套 `node-ts.md`。

## 先加载

- 规则判据：`best-react-code`（React）——按前缀挑，不要整目录通读：`bundle-`（体积）、`rerender-`（重渲染）、`rendering-`（渲染）、`js-`（语言层）、`advanced-`（模式）。
- 视觉与交互问题：`frontend-design`、`best-ui-interactions`（只在用户问「好不好用 / 视觉」时才展开）。
- 项目自己的 `eslint.config.js`、`tsconfig.json`、`vite.config.ts` 是硬约束，先读。

## 命令

| 目的 | 命令 |
| --- | --- |
| 类型 | `npx tsc --noEmit`（`strict` 关了要单独报一条） |
| 静态检查 | `npx eslint .`（配置存在但 CI 未跑也报） |
| 体积 | `npm run build` 后看产物各 chunk 大小，找单个 >300KB 的 chunk |
| 死代码 / 未用依赖 | `npx knip` 或 `npx depcheck`（装了才跑） |

## 高危信号

### bug
- `useEffect` 依赖数组漏项 / 多项目（对象、内联函数每次新建）；cleanup 缺失（订阅、定时器、请求）。
- 竞态：effect 里异步请求无取消或无序返回，后发先至覆盖新状态；`AbortController` 未用。
- 闭包旧值：`setState` 里读旧 state；`useRef` 当 state 用但界面不更新；`useCallback` 依赖漏项。
- 列表 `key` 用数组下标，伴随增删/排序时组件状态错位。
- `dangerouslySetInnerHTML` / `v-html` 直接塞用户输入（XSS）；外链 `target="_blank"` 缺 `rel`。
- 表单：受控 / 非受控混用；提交时未做二次校验；错误态只在 toast 上不留字段级提示。
- 路由与权限：守卫只在前端隐藏按钮，接口无校验；刷新后鉴权态丢失。
- 全局副作用：模块顶层读 `window` / `localStorage`（SSR 或测试环境崩）；`localStorage` 写入无 quota 兜底。

### 性能与内存
- 体积：整个组件库 / 图标库 / 工具库默认导入（`import _ from 'lodash'`），路由无按需加载。
- 重渲染：context 值每次渲染新建对象导致整树更新；父组件重渲染带崩长列表；无 `memo` 的高频列表项。
- 渲染期副作用：render 里创建 `new Worker`、`new Date` 循环、大数组排序。
- 定时器 / 监听 / `IntersectionObserver` 未清理，组件卸载后仍在跑。
- 图片：无固定宽高导致 CLS；大图无 `srcset` / 懒加载。
- 内存：缓存到模块级 Map 无上限；订阅 store 未取消。

### 架构
- 状态归属混乱：同一数据在 store、context、组件 state 各存一份；服务端数据当客户端状态缓存（该走查询库）。
- 取数层缺失：组件里直接 `fetch` + URL 拼接，接口定义散落；错误与加载态各写一遍。
- 目录按类型堆（`components/` `hooks/` `utils/` 占满）而没有特性边界；一个「通用组件」被 20 处传不同 props 变形。
- 表单 / 表格逻辑 copy 三份；校验规则前后端各一套且不一致。
- 可测试性：组件直接依赖全局单例与真实网络，无法单测。

### 规范
- `tsconfig` 未开 `strict` / `noUncheckedIndexedAccess`；`any` 遍地；类型定义与运行时数据脱节。
- 路径别名与相对路径混用（`../../../`）；同一模块两种导入风格。
- 命名：组件文件 PascalCase、hook 必须 `use*`、事件 prop `onXxx`、布尔 `is/has`。
- 样式：全局样式与 CSS Modules / 原子类混用；魔法数值散落；主题色硬编码。
- 测试：跑 `npm test` 看是否真有断言；只测渲染不测行为。

## 常见误报

- 函数组件每次渲染新建 handler —— 未进 memo 组件依赖时不构成问题。
- 「应该用 `useMemo`」—— 没有可测的重复计算或引用相等需求，不报。
- `index` 作为 key 在**纯静态列表**里不构成问题。
- `useEffect` 只跑一次的 `[]` 依赖不是漏项。
