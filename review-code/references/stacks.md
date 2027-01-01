# 栈路由

先看 `scripts/survey.sh` 的「栈识别」段，再按本表落到对应栈文件。多栈仓库（monorepo）**每个栈各套一份**，不混用判据。

| 识别信号 | 栈文件 | 同时加载已有 skill（规则以它为准） | 可跑命令（有则当证据） |
| --- | --- | --- | --- |
| `package.json` + react / vue / svelte / vite / next | [`stacks/react.md`](stacks/react.md) | `best-react-code`（React）；视觉与交互分别走 `frontend-design`、`best-ui-interactions` | `npx tsc --noEmit`、`npx eslint .`、`npm run build` |
| `Package.swift` / `*.xcodeproj` / `*.xcworkspace` | [`stacks/swift.md`](stacks/swift.md) | `best-swift-code`（含 `rules/` 八个前缀） | `swift build`、`swift test`、`swift-format lint -r .`、`swiftlint lint --quiet` |
| `package.json` + 服务端（express / fastify / koa / nest / prisma）+ TS | [`stacks/node-ts.md`](stacks/node-ts.md) | `best-nodejs-code`、`best-postgres-practices`（有 SQL）、`best-dependencies`、`best-naming` | `npx tsc --noEmit`、`node --test`、`npm audit --omit=dev` |
| `pom.xml` / `build.gradle(.kts)` / `*.java` / `*.kt` | [`stacks/java.md`](stacks/java.md) | `best-naming`、`best-dependencies` | `mvn -q -DskipTests compile`、`./gradlew build -x test`、`mvn dependency:analyze` |
| `pyproject.toml` / `requirements.txt` / `setup.py` / `Pipfile` | [`stacks/python.md`](stacks/python.md) | `best-naming`、`best-dependencies` | `ruff check .`、`mypy .`、`pytest -q`、`python -m compileall -q .` |
| `go.mod` | [`stacks/go.md`](stacks/go.md) | `best-naming`、`best-dependencies` | `go vet ./...`、`go build ./...`、`go test ./... -race`、`golangci-lint run` |
| 以上都没命中，或只有脚本 / Rust / C / Ruby / PHP / C# | [`stacks/generic.md`](stacks/generic.md) | `best-docs`（文档规范） | 按语言自带的编译 / 检查命令；没有就只做静态读 |

## 通用叠加项（任何栈都看）

- 文档与规范文档：`best-docs` 的判据（规则先于例子、清单要写来源、同一前提只解释一次）。
- 跨模块共享 / 抽象的边界：`best-reuse-boundaries`。
- 命名与依赖准入：`best-naming`、`best-dependencies`。
- 项目自己的 `AGENTS.md`、`docs/`、`CONTRIBUTING.md`、`README.md`：**永远先读**，冲突时以项目为准。

## 路由纪律

1. 栈文件只补该栈的**具体形态与命令**，不重写四维判据；判据仍以 [`dimensions.md`](dimensions.md) 为准。
2. 已有 `best-*` skill 里写过的规则**不抄进报告当新发现**，只引用它的规则名（如 `bundle-barrel-imports`）并落到具体行号。
3. 栈判断不了（混合脚本、无构建配置的数据仓库）：走 `generic.md`，并在报告「评审配置」里写明判据来源。
4. 命令跑不了（缺工具、缺网络、公司内网依赖）：不要现场装工具链，记录成「未验证」，改用静态读取证。
