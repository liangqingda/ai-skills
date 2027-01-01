# Java / JVM（Spring Boot 为主）

## 识别

`pom.xml`、`build.gradle(.kts)`、`*.java`、`*.kt`；有 `spring-boot-starter-*` 时按 Spring 口径加分。

## 先加载

- 通用判据：`best-naming`、`best-dependencies`；持久化层有 SQL / JPA 时叠 `best-postgres-practices`。
- 项目自己的 `AGENTS.md`、`checkstyle.xml`、`spotless` 配置、`application*.yml`、CI workflow。
- 无已有 skill 覆盖 Java 细节，本文件就是该栈的判据来源。

## 命令

| 目的 | 命令 |
| --- | --- |
| 编译 | `mvn -q -DskipTests compile` / `./gradlew compileJava` |
| 测试 | `mvn -q test` / `./gradlew test` |
| 静态 | `mvn -q checkstyle:check`、`./gradlew spotlessCheck`、`./gradlew checkstyleMain` |
| 依赖洁净度 | `mvn dependency:analyze`（看 used-undeclared / unused-declared） |
| 依赖树 | `mvn dependency:tree -Dincludes=<group>` / `./gradlew dependencies` |

## 高危信号

### bug
- `equals` / `hashCode` 只实现一个；用可变对象当 `HashMap` key 后改字段。
- 装箱比较：`Integer` 用 `==`（只保证 -128~127 缓存命中）；`BigDecimal.equals` 比 scale，应 `compareTo`。
- `SimpleDateFormat` / `DateTimeFormatter` 当静态共享（前者线程不安全）；`Date` 与 `java.time` 混用；依赖默认时区。
- 集合边遍历边改（`ConcurrentModificationException`）；`Arrays.asList` 后 `add` 抛 `UnsupportedOperationException`。
- 共享可变状态：Spring 单例 bean 里的实例字段被请求修改；`static` 可变集合。
- 事务边界：同类内部方法调用不走代理导致 `@Transactional` 失效；`private` / `final` 方法上无效；默认只对 `RuntimeException` 回滚；事务里做远程调用或大计算（长事务锁行）。
- 异步：`@Async` 自调用失效；`CompletableFuture` 默认共用 `ForkJoinPool.commonPool()`；异步里丢 `SecurityContext` / MDC。
- 空值：`Optional.get()` 未判断；`Map.get` 直接拆箱 NPE；`Objects.equals` 缺失导致 `equals` NPE。
- 资源：`InputStream` / `Connection` / `ExecutorService` 未 try-with-resources 或未 `shutdown`。
- 线程与并发：`new Thread` 无界、`Executors.newFixedThreadPool` 无界队列、`CountDownLatch` 永久等待无超时。

### 性能与内存
- N+1：JPA 懒加载在循环 / 序列化时触发；`@OneToMany(fetch = EAGER)`；循环里 `repository.findById`。
- 循环内字符串 `+=` / `String.format`；循环里 `stream()` 反复建管道、反复装箱。
- 无界：`static Map` 当缓存、`@Cacheable` 无上限无 TTL、`ThreadLocal` 未 `remove()`（线程池里泄漏类加载器）。
- 全量 `findAll()` 后内存过滤；缺分页；导出接口一次性读全表。
- 集合用错：循环里 `List.contains`（O(n²)），应用 `Set`；`LinkedList` 随机访问。
- 对象图：DTO ↔ Entity 深度转换产生大量临时对象；日志 `log.debug("x" + 大对象)` 拼接在热路径。
- 运行时：`-Xmx` 未设或与容器 limit 不成比例（默认约为物理内存 1/4，超 75% 易被 OOMKill）；监控 / 堆转储参数缺失；HikariCP 池大小与并发线程数不匹配。

### 架构
- 包结构按技术层平铺（`controller/` `service/` `repository/` 全仓各一个大包）还是按特性（`order/`、`user/` 各自含四层）——项目要一致，跨特性调用要走接口。
- 分层反向：domain / service 依赖 web 层 DTO；repository 里写业务判断。
- 实体外泄：Controller 直接返回 Entity（触发懒加载序列化异常 + 字段过度暴露 + 循环引用）；DTO 缺失。
- `@ComponentScan` 基础包过宽，扫描到测试或示例类。
- 配置散落：`@Value` 遍地而不是一处 `@ConfigurationProperties` 校验；多环境 `application-*.yml` 重复且已漂移。
- 错误策略：一部分返回 `ResponseEntity`、一部分抛自定义异常、一部分捕后返回 null；全局异常处理缺失。
- 可测试性：静态工具方法里做 IO；直接 `new` 依赖导致无法注入替身。

### 规范
- 命名：`XxxController` / `XxxService` / `XxxRepository` / `XxxDto` 后缀一致；接口 `I` 前缀是否用；常量全大写；包名全小写。
- 文件与包：一公开类型一文件；`impl` 包是否必要。
- 日志：`System.out` / `printStackTrace`；占位符 `{}` 而非拼接；敏感字段脱敏。
- 格式化：`spotless` / `checkstyle` 有配置但 CI 未跑；`tab` 与空格并存。
- 测试：`src/test/java` 是否与被测同包镜像；Spring 测试是否带 `@SpringBootTest`（该用切片测试的地方全量启动）。
- 依赖：BOM 统一版本还是散落 `<version>`；`SNAPSHOT` 依赖进生产；`dependency:analyze` 报告未处理。

## 常见误报

- 领域对象上带 Spring 注解（`@Entity` / `@Component`）在务实项目里是可接受取舍，只提一句不列 P1。
- `Optional` 作为字段或参数——风格问题，不报。
- 手写 getter / Lombok 的选择不报。
- `ArrayList` vs `LinkedList` 在没有实测数据时不报。
