# Go

## 识别

`go.mod`。先看 `go.mod` 的 `go` 指令版本——语法与语义判据跟版本强相关（见下面「循环变量」）。

## 先加载

- 通用判据：`best-naming`、`best-dependencies`。
- 项目自己的 `AGENTS.md`、`.golangci.yml`、`Makefile`、CI workflow。
- 无已有 skill 覆盖 Go 细节，本文件就是该栈的判据来源。

## 命令

| 目的 | 命令 |
| --- | --- |
| 编译 | `go build ./...` |
| 静态 | `go vet ./...`、`golangci-lint run`（有配置才跑） |
| 竞态 | `go test ./... -race`（当真跑测试才有意义） |
| 依赖 | `go list -m all`、`go mod tidy -diff`（Go 1.23+，看清单是否已脏） |
| 格式 | `gofmt -l .`、`goimports -l .` |

## 高危信号

### bug
- 错误被丢：`_ = doThing()`、`if err != nil { return err }` 漏写、`err` 被下一次赋值覆盖后再判断。
- 错误比较：`err == ErrX` 而不是 `errors.Is` / `errors.As`；包装用 `fmt.Errorf` 未加 `%w` 导致链断。
- nil 陷阱：向 nil map 写入（panic）；空接口里装 typed nil 后 `!= nil` 为真。
- goroutine 泄漏：起的 goroutine 无退出通道、channel 无接收方、`context` 未传；循环里 `time.After` 累积定时器。
- 并发正确性：多 goroutine 写同一 map（panic 或被 race 检测抓到）；`sync.WaitGroup.Add` 写在 goroutine 内；`defer` 里解锁顺序错。
- 循环变量捕获：`go.mod` 声明 `< 1.22` 时 `for` 里取 `&v` 或闭包用 `v` 全是末值；1.22+ 已改为每轮新变量，报错前先确认版本。
- 切片别名：对子切片 `append` 覆盖原底层数组；把切片传出去后调用方继续 append 造成共享。
- `defer` 在循环体内堆积（文件句柄、锁），应包成函数。
- 资源：`http.Response.Body` 未 `Close` 或未读空导致连接无法复用；`rows` 未 `Close`；`sql.DB` 每请求新建。
- `http.Client` 未设 `Timeout`（默认无超时，挂住线程）；服务端未设读写超时（慢连接攻击）。
- 用 `time.Sleep` 当同步手段；`select` 无 `default` 也无超时导致永久阻塞。
- panic 跨 goroutine 会杀掉进程（恢复只在同 goroutine 的 defer 有效）。

### 性能与内存
- 循环里 `s += x` 拼字符串（O(n²)），应 `strings.Builder`；循环里反复 `json.Marshal` / 反复编译正则。
- `[]byte` ↔ `string` 反复转换（每次拷贝）；热路径可用 `unsafe` 或用 `bytes.Buffer` 一次成型。
- 大结构体按值传参、`for _, v := range bigSlice` 复制元素，应走指针或索引。
- 切片未预分配：已知长度仍 `append` 增长；应 `make([]T, 0, n)`。
- 接口装箱与反射：热路径上 `interface{}` / `encoding/json` 反射解码；高频小对象逃逸到堆（用 `-gcflags=-m` 看逃逸）。
- 锁粒度过粗或读多写少仍用 `Mutex`（应 `RWMutex` / 分片）；锁内做 IO。
- 无界并发：每个请求起 goroutine 无信号量限制；channel 无缓冲导致生产端阻塞。
- 运行时：`GOMEMLIMIT` / `GOGC` 与容器 limit 不匹配导致 OOMKill（Go 默认不知道 cgroup 上限）；goroutine 数暴涨（泄漏或每请求一 goroutine 无上限）。
- DB / 下游：循环里查询（N+1）、无 prepared statement、缺索引的全表扫描。

### 架构
- 边界：`internal/` 是否真的挡住了外部引用；`pkg/` 目录滥用（Go 惯例里没有 `pkg` 这一层）。
- 包按类型堆（`models/`、`utils/`、`handlers/`）而不是按领域；`utils` 包里塞了不相干的东西。
- 接口定义在实现方（Go 惯例是定义在使用方，接口小而具体）；为大接口写 mock 掩盖了设计问题。
- `main.go` 里塞业务（读配置、建连接、起服务、注册路由之外的东西应下沉）。
- 全局可变状态（包级 logger、包级 DB 句柄、`init()` 里建连接）导致测试与多实例困难。
- 错误策略不统一：一半 `errors.New` 哨兵、一半自定义类型、一半返回码字符串。
- 配置：`os.Getenv` 散落；缺启动期校验；默认值写死在业务代码里。

### 规范
- 格式：`gofmt` / `goimports` 未在 CI 强制；`.golangci.yml` 存在但 CI 没跑。
- 包名：短、全小写、无下划线、无驼峰；`package foo_test` 用于外部测试。
- 错误字符串：小写开头、无结尾标点、不重复上下文（`failed to failed to ...`）；导出错误变量集中定义。
- 注释：导出符号以名字开头；`TODO` 无 owner。
- 测试：`_test.go` 与源码同包或 `_test` 包；表驱动 + `t.Run`；`t.Parallel` 与共享状态冲突；`testdata/` 使用。
- 依赖：`go.mod` 里 `replace` 指向本地路径（发布前必须清）；`vendor/` 与 `go.mod` 不一致；直接依赖未 `go get` 而是靠传递引入。
- 文档：`doc.go` / 包注释说明用途；README 给出构建与运行命令。

## 常见误报

- `go.mod` 声明 1.22+ 时，`for` 循环里闭包用循环变量是安全的，别当经典坑报。
- 显式忽略错误但注释说明理由（如 `defer f.Close()` 的关闭错误）不报。
- 短小的工具函数用值传递不报性能问题。
- 单文件脚本用 `panic` 处理启动期配置错误属合理取舍。
