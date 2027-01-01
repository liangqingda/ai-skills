# Python

## 识别

`pyproject.toml`、`requirements.txt`、`setup.py`、`Pipfile`，或源码以 `*.py` 为主。区分库（被 import）与服务（FastAPI / Flask / Django / Celery）。

## 先加载

- 通用判据：`best-naming`、`best-dependencies`。
- 项目自己的 `pyproject.toml`（`[tool.ruff]`、`[tool.mypy]`、`[tool.pytest]`）、`AGENTS.md`、CI workflow。
- 无已有 skill 覆盖 Python 细节，本文件就是该栈的判据来源。

## 命令

| 目的 | 命令 |
| --- | --- |
| 语法 | `python -m compileall -q .`（先过了这关才谈逻辑） |
| 静态 | `ruff check .`、`ruff format --check .`、`mypy .`（看项目基线严格度） |
| 测试 | `pytest -q`（先看是否真有断言、是否有 `-p no:randomly` 之类顺序依赖） |
| 依赖面 | `pip-audit`、`pip list --outdated`；有锁文件时核对清单与锁是否一致 |

跑之前先确认用的是仓库自己的虚拟环境（`.venv/`、`uv`、`poetry`），不要往系统环境装包。

## 高危信号

### bug
- 可变默认参数 `def f(x=[])`、可变类属性当实例状态；`dataclass` 字段用 `field(default_factory=...)` 漏写。
- 闭包晚绑定：`for` 循环里建 lambda / 回调用循环变量，最后全指向末值。
- `is` 比较字符串 / 数字（依赖 CPython 驻留，逻辑上不等价）；`== None` 写成 `!=`、`not x` 混淆 `0` 与 `None`。
- 裸 `except:` / `except Exception: pass` 吞掉错误含 `KeyboardInterrupt`；`finally` 里 `return` 盖掉异常。
- 用 `assert` 做输入校验（`-O` 下被剔除）。
- 时间：`datetime.now()` 无时区、`utcnow()` 与本地混用；日期当字符串比较。
- 容器与迭代：遍历 dict / list 时修改；`dict.copy()` 是浅拷贝，嵌套结构共享。
- 进程与状态：模块级可变全局在 gunicorn 多 worker / `multiprocessing` fork 下各一份，限流与缓存失效；`fork` 后已建立的连接、线程、asyncio loop 不可用。
- 资源：`open` / `requests` / DB 连接不在 `with` 里；`subprocess` 没设 `check` 与超时。
- 异步：`async def` 里调用同步阻塞函数；`create_task` 未保存引用被 GC；漏 `await` 导致协程未执行。
- 序列化与外部数据：`json.loads` 直接取深层键；`requests` 无 `timeout`（默认永久等待）。

### 性能与内存
- 循环里 `+=` 拼字符串、反复 `re.compile`、反复 `json.dumps`；应 `join` / 预编译 / 批量。
- 循环里 `in list` 判断存在性（O(n²)）应换 `set` / `dict`。
- 循环里逐条请求远端（N+1 网络）；未复用 `Session`（缺连接池）。
- 数据层：`pandas` 逐行 `iterrows` / `apply(axis=1)`、循环里 `df.append`、链式赋值 `SettingWithCopyWarning`；应向量化。
- 大文件 `f.read()` 全读进内存；应逐块 / 流式。
- 缓存：`lru_cache(maxsize=None)` 无上限；自己写的 dict 缓存无淘汰。
- 解释器层面：CPU 密集仍靠多线程（GIL）；`multiprocessing` 传递大对象触发序列化复制；热路径上大量小对象与异常当控制流。
- import 期做重活（建连接、读大文件、启动线程），拖慢启动与测试。

### 架构
- 单模块过大（>500 行或职责混杂）：取数、业务、输出三件事在一处。
- 脚本与库混写：业务逻辑在 `if __name__ == "__main__"` 里，无法被 import 复用与测试。
- `__init__.py` 里 re-export 把所有内部符号变成公共 API，改名即破坏外部。
- 配置：`os.getenv` 散落全仓；应一处 `pydantic-settings` / `Settings` 校验后注入。
- 循环导入或靠函数内 import 绕开（隐含分层反向）。
- 异常体系：一半抛内置异常、一半返回 `None` / 元组；缺少统一基类与边界转换。
- 可测试性：直接 `datetime.now()`、随机、真实网络与 DB；无依赖注入入口。
- 队列 / 任务：任务未做幂等，重试即成重复写入。

### 规范
- 配置单一出口：`pyproject.toml` 一处，还是 `setup.py` + `setup.cfg` + `requirements.txt` 三份并存且已漂移。
- 格式化与检查：`ruff` / `black` / `isort` 配置存在但 CI 未执行；`flake8` 与 `ruff` 双份规则冲突。
- 类型：注解覆盖率与 `mypy` 严格度（`--strict` 还是只报错）；`Any` 遍地。
- 目录：`src/` 布局还是根目录平铺包；`tests/` 是否镜像包结构；脚本放 `scripts/` 而非混在包内。
- 命名：模块 snake_case、类 PascalCase、常量全大写、私有 `_` 前缀一致。
- 日志：`print` 在生产路径；应用 `logging` / `structlog` 并带请求 ID。
- 依赖：版本钉死还是范围；锁文件（`uv.lock`、`poetry.lock`、`requirements.txt` 由工具生成）是否提交；dev 依赖混进运行依赖。

## 常见误报

- 闭包里用循环变量但在内层立即调用（不逃逸）不是问题。
- `is` 比较 `None` / `True` / `False` 是正确写法。
- 小脚本、一次性数据清洗里 `iterrows` 不报性能问题。
- 未写类型注解的老代码，若 `mypy` 基线本就不检查，不逐函数列。
