# Swift / iOS / macOS

## 识别

`Package.swift`、`*.xcodeproj`、`*.xcworkspace`，或源码以 `*.swift` 为主。

## 先加载

- 规则判据：`best-swift-code`，八个前缀分工 —— `concurrency-`（并发与隔离）、`state-`（状态与数据流）、`render-`（视图渲染成本）、`api-`（弃用 API 迁移）、`a11y-`（无障碍）、`perf-`（语言与内存热路径）、`code-`（文件与代码形态）、`deps-`（依赖准入）。只读命中的那几条。
- 工程层约定（状态所有权、分层与边界、目录引用方向）在它的 `references/architecture-and-reliability.md`。
- 项目自己的 `AGENTS.md`、`.swift-format`、`.swiftlint.yml`、`docs/` 优先；有些项目有 `bin/check` 之类的本地校验入口，先看有没有。

## 命令

| 目的 | 命令 |
| --- | --- |
| 编译 | `swift build`；有 Xcode 工程用 `xcodebuild -scheme <name> -destination 'generic/platform=iOS' build` |
| 测试 | `swift test` |
| 格式 | `swift-format lint -r Sources`（有配置才有意义） |
| 静态 | `swiftlint lint --quiet` |
| 并发警告 | `swift build -Xswiftc -strict-concurrency=complete`（看工程基线） |

命令跑不了（缺 Xcode 目标、缺模拟器）记「未验证」，改用静态读取证，不现场装工具。

## 高危信号

### bug
- 强解包与强转：`!`、`try!`、`as!`；数组下标、字典取值后直接 `!`。
- 闭包捕获：`self` 被逃逸闭包强引用形成环；`[weak self]` 但内部又 `guard let self else` 后长持有。
- 状态与生命周期：`@State` 在子视图上取初值导致父更新不生效；`onAppear` 里做一次性初始化但视图会复用；`.task` 未随 id 变化取消。
- 并发：主线程外改 UI；`@MainActor` 边界缺失；actor 可重入导致的 check-then-act；`Task` 未存句柄无法取消。
- 错误路径：`try?` 吞掉错误；`catch` 后静默返回默认值；可选链断在半路导致无提示失败。
- 存储：`UserDefaults` 存大对象；文件写入非原子导致中断后损坏；跨进程 / 组共享容器未配置。
- 权限：请求权限后才判断结果，用户拒绝走不下去（无降级路径）。

### 性能与内存
- 视图体里做重计算 / 排序 / 格式化 / 建 DateFormatter；`body` 里读磁盘。
- 列表 `ForEach` 用不稳定 id；`LazyVStack` 里包 `ScrollView` 但内部被 `AnyView` 抹掉类型信息。
- 大图：`UIImage(named:)` 全尺寸解码后展示小图；无缩略图缓存；视频首帧同步生成。
- 主线程做 IO、JSON 解码、图片处理。
- 缓存无上限（内存字典、图片缓存）；`URLCache` 未配大小。
- 每帧创建 `AnyView` / 重建导航路径导致整层重建。

### 架构
- 目录引用方向反向（UI 依赖持久化细节、Core 依赖 App）；模块循环依赖。
- 单一出口缺失：主题、间距、字号散落硬编码；同一业务规则在 View 与 Store 各写一遍。
- 状态所有权不清：同一数据在多个 `@State` / `@Observable` 里各存一份；环境注入到处透传。
- 可测试性：视图直接访问单例、`Date()`、真实网络；业务逻辑与视图绑死。

### 规范
- 一类型一文件、目录按用途而不是按技术层（依 `code-` 规则）。
- 命名：类型 UpperCamelCase、方法与属性 lowerCamelCase、协议表能力、`View` 后缀统一。
- 注释写 why 不写 what；`TODO` 无 owner 无日期。
- 格式化配置存在但 CI 未执行；`.swift-format` 与手写风格冲突。
- 依赖：SPM 依赖是否有必要、版本是否钉住、是否引了带 UIKit 全局副作用的库。

## 常见误报

- `struct` 值语义视图里的闭包捕获 —— 不构成循环引用。
- `@State` 的 `private` 修饰不是规范问题。
- 视图体较长 —— 没有可测的渲染成本时不报。
- `!` 用在 `IBOutlet` 或测试断言里不报。
