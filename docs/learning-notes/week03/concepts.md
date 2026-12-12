# 理论知识

## 容器

容器复用宿主机的内核，通过独立的方式运行，但是文件系统、网络都是完全的

## 镜像

镜像是容器的静态版本，本身不会运行。容器只是根据镜像产生的实例，在其上的写入不会带到镜像底层

## Dockerfile

将项目创建流程清单转换为一个固定的文件，用来创建镜像

- 从语言环境的镜像开始
- 在应用复制并安装依赖
- 描述运行方式

构建使用`docker build .`

Docker的构建是增量式的所以我们尽量把不会频繁变动的操作放在前面这样可以大大节省时间

## Compose

compose能够将多个容器放在一个服务中，这样数据库和应用之间的通信只需要依赖内部端口，不需要经过宿主机端口中转，符合最小暴露面原则(只发布真正需要跨容器边界访问的端口，内部服务一律不映射)

但是对于彼此间存在依赖关系的容器，`depend_on`只能保证启动顺序不能保证能用，需要使用`healthcheck`来通过`ping`的方式保证链接可用

`compose watch`能够自动将更改同步到容器避免重新进行停止-构建image-启动容器的循环

同时由于数据默认存储在容器内部，所以当容器被移除时数据也会被清除，命名卷通过将数据存储在主机上解决了这个问题

## pytest

- 测试函数、文件需要以`test_`开头命名，不然无法自动检测到
- 通过断言`assert`检查
- 整个过程使用同步方式
- 通过`@pytest.fixture`装饰器
  - 测试函数中只需要声明同名参数就会自动执行，产生的值会被自动注入测试
  - `scope`控制作用域范围
  - 按照依赖的流程处理
- `conftest.py`负责定义fixture、钩子函数、全局配置、工具函数等共享，不需要文件导入，作用范围是目录级的
- `@pytest.mark.parametrize`能够替代for循环按照不同输入参数执行同一个测试函数
- `monkeypatch`同样是fixture，用于安全地临时修改属性并在结束后自动撤销
  - `monkeypatch.setattr(obj, "name", value)`：替换函数或属性；
  - `monkeypatch.setenv("VAR", "value")` / `delenv`：设置或删除环境变量；
  - `monkeypatch.setitem(dic, "key", value)`：修改字典项；
  - `monkeypatch.chdir(path)`：临时切换工作目录

# ai整理

### 镜像（Image）与容器（Container）

- 官方定义：镜像打包了应用运行所需的一切内容（代码、运行时、库、配置）；容器是根据镜像创建的独立进程（运行实例）。
- 我的类比：镜像 ≈ 安装包，容器 ≈ 安装后的运行结果。补充：启动瞬间多个容器一致，但每个容器有自己的可写层，写入的数据互相独立、随容器删除而消失。
- 镜像可复用：一个镜像可以启动多个容器。
- Docker 与 Conda 的区别：Docker 打包的是整个运行环境本身（含 OS 库），不依赖宿主机环境；Conda 只管理 Python 及其包，跨操作系统时经常出问题。

### docker run 做了什么

先从给定的注册表（registry）、仓库（repository）、镜像 tag 拉取镜像，再根据镜像创建并启动容器。

### 端口映射

- 浏览器永远访问宿主机端口，请求被转发到容器端口。
- `-p X:Y` 中 X 是宿主机端口，Y 是容器内部端口。
- 页面能不能打开，取决于访问的宿主机端口是否在映射里。
- 实验结论：映射一致能打开，不一致打不开。

### Volume（数据卷）

- 容器删掉后可写层数据消失，数据库数据需要持久化。
- Volume 是独立于容器生命周期的存储：删容器不删 Volume。
- 实验：容器 A 往 volume 写文件 → 删容器 → 新容器挂同一 volume → 文件仍在，验证数据与容器脱钩。

### 端口映射进阶：EXPOSE 不等于开放

- `EXPOSE 8000` 只是元数据声明（给人和工具看的），不真正开放端口。
- 真正开放靠运行时 `-p 宿主机端口:容器端口`。
- CMD 必须写 `--host 0.0.0.0`：uvicorn 默认监听 127.0.0.1（容器自己的回环），端口映射的流量进不来。

### CMD 与 ENTRYPOINT 的区别

- CMD：容器启动的默认命令；docker run 后面追加的参数会整体替换它。
- ENTRYPOINT：固定的主程序；组合使用时 CMD 作为它的默认参数（可被 run 时覆盖）。
- 经典组合：ENTRYPOINT ["uvicorn"] + CMD ["app.main:app", "--host", "0.0.0.0"]。

### 隐式依赖的四种形态

1. 运行时才 import 的驱动：psycopg（由 URL 的 +psycopg 前缀触发）、uvicorn（启动命令本身）
2. extras 扩展依赖：sqlalchemy[asyncio] → greenlet；uvicorn[standard] → uvloop/watchfiles
3. 工具链引擎：python-dotenv（pydantic-settings 的 .env 解析后端）
4. 由配置字符串决定的驱动选择：DATABASE_URL 里 postgresql+psycopg:// 决定用 psycopg，postgresql+asyncpg:// 决定用 asyncpg——URL 方言与驱动一一对应

### SQLAlchemy 方言与驱动对应表

- postgresql+psycopg:// → psycopg 3（同时支持同步和异步，SQLAlchemy 官方更推荐）
- postgresql+asyncpg:// → asyncpg（纯异步，性能略好）
- postgresql:// → psycopg2
- create_async_engine 从 URL 的 +xxx 动态选择方言和驱动，代码里不写死驱动名

### 惰性连接（重要）

- create_async_engine 只构建引擎对象，不发网络请求；连接池在第一次执行 SQL 时才建立真实连接。
- 所以 Application startup complete ≠ 数据库连接成功。判断数据库是否可达，必须发一次真实查询。
- 亲历证据：服务启动日志一切正常，第一个查询会话的接口才抛 Connection refused。

### 容器网络三层访问路径

1. 容器自己的 localhost / 127.0.0.1 / ::1 = 容器自身回环，只在本容器的 Network Namespace 里，连不到任何其他容器或宿主机。
2. host.docker.internal = 回到宿主机（Docker Desktop Windows/Mac 提供；Linux 默认没有，生产部署会失效，属于过渡方案）。
3. Compose 服务名（如 db:5432）= Compose 内置 DNS 把服务名解析到容器（Day 3 内容，容器互访的正解）。

### 日志里的网络证据

- 访问日志来源 172.17.0.1 是 docker0 网桥网关 IP，即宿主机在容器网络里的身份，不是 127.0.0.1。

### 配置注入规则

- pydantic-settings 优先级：真实环境变量 > .env 文件 > 代码默认值；env_file 找不到文件只是跳过不报错。
- env_file 里的相对路径按进程启动目录（CWD）解析，按文件位置上溯锚定（parents[n]）更稳。
- Docker --env-file 语法比 python-dotenv 严格：= 两边不能有空格，值不能带引号（引号会原样成为值的一部分）。
- 配置必须显式传入容器（--env-file 或 -e），宿主机环境变量不会隐式进入容器。
- 改 .env 不需要重新 build（运行时注入，镜像里没有 .env）；改代码必须 rebuild。

### uv 的 Docker 集成要点

- COPY --from=ghcr.io/astral-sh/uv:版本 /uv /uvx /usr/local/bin/ 把 uv 引入镜像。
- uv sync --locked 按 uv.lock 精确安装；[tool.uv] package = false 时用 --no-install-project 只装依赖。
- UV_COMPILE_BYTECODE=1 预编译字节码加快启动；.venv 必须在 .dockerignore 中。
- pip freeze 不适用于 uv 项目：uv.lock 精确到哈希，优先用 uv add 管理。

### Compose 的声明式重建

- 改了 compose.yaml / .env 后直接 docker compose up -d：Compose 对比声明与现实，自动重建有差异的服务，不用手动删容器。
- 重建容器不碰数据卷；只有 down -v 会删卷。
- 重建方式四选一对照：up -d --build（代码变了）/ up -d（配置变了）/ down + up（容器名/网络变更或端口不生效时）/ down -v + up（连数据一起清空，慎用）。

### Compose 变量插值规则

- 优先级：shell 环境变量 > 项目目录 .env 文件 > 空字符串（带 WARN）。
- compose.yaml 里的 ${VAR} 插值完整支持；但 .env 文件内部的 ${VAR} 嵌套引用不要用——各工具支持参差不齐（python-dotenv 支持、docker run --env-file 完全不插值、compose 对 .env 自身插值有版本差异）。
- .env 只放叶子值（裸值）；跨键引用/单一来源放在 compose.yaml 的 environment 段实现。
- environment 段定义的变量不参与 compose.yaml 文件本身的插值来源。

### 服务名通信（容器 DNS）

- Compose 项目建独立网络，自带内嵌 DNS（容器内 /etc/resolv.conf 的 nameserver 127.0.0.11），服务名自动注册为域名。
- API 连数据库用 db:5432（服务名），不是 IP 也不是 localhost。
- 容器互访不需要发布端口到宿主机；最小暴露面原则：只发布真正需要跨容器边界访问的端口（api:8000），db/redis 不发布或绑定 127.0.0.1。
- 绑定语法 127.0.0.1:15432:5432 = 端口只在宿主机回环可达，局域网其他机器访问不到。

### healthcheck 与 depends_on

- depends_on 普通写法只保证启动顺序；condition: service_healthy 配合 healthcheck 才保证"就绪可响应"（启动 ≠ 就绪，呼应惰性连接）。
- healthcheck 里 ${VAR} 在解析阶段就被 Compose 插值，渲染结果可用 docker compose config 验证。
- postgres 探活：pg_isready -U 用户 -d 库；redis 带密码探活：redis-cli --pass 密码 ping（requirepass 之后不带密码会 NOAUTH）。
- 判断健康状态的证据链：docker compose ps 状态列 + docker inspect .Config.Healthcheck（真实注册的探活命令）。

### 日志噪音 vs 故障

- 日志里规律性报错（如每 10 秒 FATAL）≠ 服务故障；先看报错发起者的频率规律、服务主体是否健康（healthy 状态 + 业务接口可用）。
- 与 healthcheck 间隔撞车的报错不一定是 healthcheck 发的——用 docker inspect 的 Healthcheck.Test 数组排除嫌疑后再找别的来源。

### Compose 命名约定

- 卷实际名称 = <项目名>_<卷名>（项目名默认 = 目录名，可在顶层 name: 指定）。
- container_name 不建议手写：全局唯一硬编码，妨碍多环境共存；Compose 默认命名 <项目名>-<服务名>-N 自带隔离，服务互访靠服务名与 container_name 无关。

### API Key 注入方式选型

- 容器拿不到宿主机环境变量；配置必须显式传入。
- Key 不落盘方案：compose environment 段写 DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY}，.env 不放该键，启动前 set 到 shell 会话（shell 变量优先级高于 .env）。
- .env.example 放脱敏示例键（它就是给人看需要哪些配置的）。

## Day 4：pytest

### 测试的三条核心原则

- **隔离**：Mock 掉 LLM（monkeypatch 替换 app.service.chat_service.call_deepseek），测试失败只有一种解释——你的代码错了，与 DeepSeek 服务/网络/额度无关。
- **可重复**：每个测试自己建世界（uuid 用户名 + 新会话），不依赖库里的既有数据；测试数据带随机性比"清理干净"更鲁棒。
- **诚实**：断言目标必须是本测试的行为产物，否则假阳性（绿灯但什么都没验证）比失败更危险。

### TestClient 机制

- 进程内直接调用 ASGI app，无端口无 TCP（和 SQLite 内存库同一个哲学：砍掉跨边界开销）。
- with TestClient(app) 才触发 lifespan → redis pool 初始化；不 with 则依赖 lifespan 的依赖全炸。
- TestClient 退出时若 lifespan 启动失败会重新抛异常——404 响应可能是 lifespan 失败的下游症状，先查生命周期再查路由。

### Mock 的两种方式与选择依据

- 依赖注入写法（Depends）→ app.dependency_overrides[原函数] = 假函数；请求时解析依赖前先查 overrides 字典，clear() 清理。
- 直接 import/模块级绑定（本项目 chat_service 的实际情况）→ monkeypatch.setattr("模块.属性", 假函数)，按模块属性路径替换。
- 假对象形状从消费端倒推：消费端 result.choices[0].message.content → SimpleNamespace 嵌套，顶层是字符串。
- monkeypatch 自动还原（代替手写 try/finally），字符串路径形式有拼写错误时运行时才炸，对象形式 import 时就炸（早失败原则）。

### fixture 体系

- conftest.py 自动发现，多个测试文件共享，签名里声明即注入。
- yield 三段：setup / 交接 / teardown，断言失败也会执行 teardown。
- fixture 改签名 = 改所有使用者契约——拆成多个独立 fixture 而不是元组。
- async fixture 里 engine 在 fixture 内创建/销毁（同 loop 内），避免跨 loop dispose 炸 Event loop is closed。

### 测试数据库选型

- 决策依据是"测试验证的对象"：纯 CRUD 逻辑 → 侧重真实方言（本项目选了 PG 真库 + 精确清理）；方言敏感特性才上真库专测。
- 真库清理：teardown 按 reversed(sorted_tables) DELETE（外键顺序），不用 drop_all（会删开发库表结构）。
- "删除后验证"用独立新 session（旁观者视角）：操作 session 有身份映射污染（已删对象残留 + 过期状态）。

### pytest-asyncio 配置

- asyncio_mode = "auto"：async 测试免装饰器（忘了标记会静默跳过是 strict 模式的坑）。
- asyncio_default_fixture_loop_scope = "function"：每个测试独立 loop，engine 不跨 loop。

### 环境统一决策

- 本地唯一真源 = 项目 .venv（uv sync 按 uv.lock 安装，与容器内 uv sync --locked 同一依赖清单）。
- .venv 借用 Conda 解释器（pyvenv.cfg home 指向 conda env），包位置不同——两环境同名包版本可不同，跑测试结果可能不同。
- 所有本地命令走 .venv（uv run pytest）；pytest 系列进 [dependency-groups] test 分组。
- pyproject.toml 里 pythonpath = ["."] 解决 tests/ 下 from app... 的导入。

## Day 5：日志、异常、Ruff

### logging 三能力（对比 print）

1. 级别过滤：DEBUG/INFO/WARNING/ERROR/CRITICAL，setLevel 动态取舍——想只看报错就调级别，print 做不到。
2. 自带上下文：时间戳、级别、来源模块名（%(name)s 自动记录），排错时定位"谁在什么时候发的"。
3. 树形传播：logger 按命名空间成树（root → app → app.service.chat_service），子 logger 日志向上冒泡，只在根配一次 handler 全项目生效。

### 日志实战约定

- 用参数占位 logger.debug("x: %s", val)，不用 f-string——级别被过滤时连拼接都不发生。
- logger = get_logger(__name__) 每文件一行，__name__ 自动获得正确树位置。
- 不把 API Key/密码/Authorization 拼进日志。
- uvicorn 的三个 logger（uvicorn/uvicorn.error/uvicorn.access）默认不冒泡到 root（有自己的 handler），统一格式要显式接管：handlers=[] + propagate=True。
- root.setLevel 每次调用都强制设置（幂等），别藏在 if 里——否则重复调用只有第一次生效。
- StreamHandler 输出 stdout，容器收集靠它（docker logs 能看到）。

### 异常分层职责

- service 层：抛业务异常（ModelCallError 等自定义类），不知道 HTTP 的存在——可被 CLI/消息队列复用。
- API 层：捕获业务异常翻译成 HTTPException(502,...)，detail 不泄内部错误细节。
- 全局兜底：@app.exception_handler(Exception) 接漏网的，返回统一 500 + logger.exception 记录堆栈（服务端有据可查，客户端只见干净信息）。
- HTTPException 有专用 handler，优先于 Exception 兜底——业务 404 是正常分支，不打 exception 日志，这是设计而非遗漏。
- raise ... from e 保留异常链：日志里能看到完整因果链。
- 配置分类判据：换部署环境会变的进环境变量（LOG_LEVEL/DATABASE_URL），不变的进代码（DEFAULT_MODEL、THINKING_BODY 业务常量）。

### Ruff 使用规范

- 规则集：E（风格）/ F（潜在错误）/ I（import 排序）；line-length 88、target py311。
- 首扫 43 条实际只有 5 类：F811 重复定义（真 bug）/ F403-F405 星号导入 / E501 行超长 / E712 == True / E402 import 位置。
- 豁免规范：行尾 # noqa: E402 只豁免单条规则 + 注释写为什么——豁免必须可审计。
- ruff format . 自动修一批格式；unsafe fix 的建议要看懂再采纳（如 == True 改真值判断）。
