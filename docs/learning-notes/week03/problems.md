# 问题、错误和解决方案

## Day 2：容器化

### 1. 构建第一步就失败：拉不到基础镜像

- 现象：`ERROR [internal] load metadata for docker.io/library/python:3.11-slim-trixie`，`auth.docker.io/token dial tcp ... connectex` 超时。
- 原因：网络到 Docker Hub 不通（国内环境常见）。
- 解决：挂 VPN 直连成功。（备选方案：Docker Desktop → Settings → Docker Engine 配 registry-mirrors，地址必须带 https:// 前缀，否则报 `invalid mirror: no scheme specified` 且 dockerd 起不来。）

### 2. dockerd configuration error

- 现象：配置镜像加速器后 Docker Desktop 弹 `daemon.json is invalid ... no scheme specified for "dockerproxy.net"`。
- 原因：registry-mirrors 里写了裸域名，缺 https:// 前缀。
- 解决：每个镜像地址补全 https:// 。教训：改 JSON 配置后报错信息会直接指出错误字段，别点 Reset 全清。

### 3. --env-file 拒绝带空格的变量

- 现象：`docker: --env-file: invalid env file: variable 'DATABASE_URL ' contains whitespaces`。
- 原因：.env 里写成了 `DATABASE_URL = xxx`（= 两边有空格）。python-dotenv 容忍这种写法所以本地没炸，Docker 的解析器更严格。
- 解决：全部改成 `KEY=value`，等号两边无空格、值无尾随空格、无引号。
- 教训：.env 被多个工具消费，各解析器严格度不同，按最严格的写法写。

### 4. .env 值里的引号被原样传入

- 现象：pydantic 收到的 DEEPSEEK_URL 值以单引号字符开头。
- 原因：Docker --env-file 不解析引号，`KEY='value'` 的引号会成为值的一部分；python-dotenv 会剥引号所以本地又没炸。
- 解决：值一律不加引号。

### 5. ModuleNotFoundError: No module named 'openai'

- 原因：uv add 时按记忆列清单，漏了代码里实际使用的 openai SDK（DeepSeek 兼容 OpenAI 协议）。
- 解决：用 ast 脚本扫描 app/ 全部 import 做依赖对账（scripts/check_deps.py），uv add openai。
- 教训：依赖清单不能凭记忆，要扫 import + 推演运行时链路。

### 6. ImportError: SQLAlchemy asyncio requires 'greenlet'

- 原因：`from sqlalchemy.ext.asyncio import ...` 需要 greenlet，它是 sqlalchemy 的 extras 可选依赖，普通安装不包含。
- 解决：`uv add "sqlalchemy[asyncio]"`（方括号是 extras 语法，cmd 里要加双引号）。

### 7. ModuleNotFoundError: No module named 'asyncpg'

- 原因：.env 里 DATABASE_URL 是 postgresql+asyncpg:// 前缀，但装的是 psycopg；URL 方言决定驱动，两者不配对。
- 解决：改 URL 为 postgresql+psycopg:// 对齐已装驱动（零新增依赖），而不是 uv add asyncpg。
- 教训：修这类问题的第一步是侦察（findstr 查 URL 前缀），再决定改配置还是加包。

### 8. ValidationError: DEEPSEEK_API_KEY Field required

- 原因：.env 里根本没有这一行；且宿主机环境变量不会隐式进入容器，配置必须显式传。
- 解决：.env 补上 DEEPSEEK_API_KEY 行。选 .env 而不是 -e 是因为不留在 shell 历史。

### 9. 数据库接口报 Connection refused

- 现象：容器启动日志完全正常，调用查询会话接口才抛 `connection to server at "127.0.0.1", port 5432 failed: Connection refused`，IPv4（127.0.0.1）和 IPv6（::1）都试过。
- 原因：DATABASE_URL 主机名是 localhost。容器里 localhost 指容器自身回环；postgres 在另一个容器（my-postgres）里，处于不同的 Network Namespace。另外 create_async_engine 是惰性的，启动成功不代表连接成功，第一个真实查询才暴露问题。
- 解决（过渡方案）：DATABASE_URL 和 REDIS_URL 的主机都改成 host.docker.internal，流量路径：API 容器 → 宿主机 → 端口映射 → my-postgres 容器。
- 待办（Day 3）：host.docker.internal 是 Docker Desktop 专属，Linux 部署会失效；正解是 Compose 内部网络用服务名 db:5432 通信，不依赖宿主机。

## 经验沉淀

- 报错要读全：类错误的根因可能在中间某行（如 asyncpg 那次根因在 URL，不在最后一行）。
- 预期失败没发生时，要查清为什么没发生（如 localhost 没炸的真实原因是惰性连接，不是网络通了）。
- 改 .env 只需重启容器，改代码才需要 rebuild——配置与镜像分离的直接回报。
- 修错前先侦察（findstr/grep 定位事实），再二选一（改配置 or 加依赖），不要凭感觉。

## Day 3：Compose

### 10. compose config WARN 变量未设

- 现象：12 条 PG_USER/PG_PASSWORD/PG_DB/REDIS_PASSWORD not set 的 WARN，但 config 渲染出的值全是真实值。
- 排查弯路：先怀疑 .env 等号两边空格（第二遍踩同一坑的错觉）、文件位置——都不是。最后直接读 .env 原文才定位。
- 原因：.env 文件内部用了嵌套引用（DATABASE_URL=${PG_USER}:...），Compose 对 .env 自身的插值行为有版本差异，引发 WARN。
- 解决：.env 改为裸值；跨键引用移到 compose.yaml 的 environment 段（插值完整支持）。
- 教训：连续两轮推断与事实不符时，停止推理直接读文件拿证据；.env 只放叶子值。

### 11. 本地 pytest 报 Psycopg cannot use the 'ProactorEventLoop'

- 原因：Windows 默认事件循环是 Proactor，不支持 psycopg 异步模式需要的 add_reader/add_writer；容器内是 Linux 默认 Selector 所以没这问题。
- 解决：conftest.py 顶部加 sys.platform == "win32" 判断后 set_event_loop_policy(WindowsSelectorEventLoopPolicy())，必须在引擎创建之前生效。
- 教训：平台默认值不同的坑，代码要显式声明平台假设。

### 12. .env 值里嵌套 ${VAR} 导致 --env-file 注入字面量

- 现象：容器里拿到的 DATABASE_URL 是 ${PG_USER}:... 原文。
- 原因：docker run --env-file 和 compose env_file: 注入都不做变量展开。
- 解决：与坑 10 同源，.env 全裸值。
- 教训：.env 的消费者有 python-dotenv / docker run --env-file / compose env_file 三类，解析能力不一，按最不宽容的写。

### 13. db 日志持续报 role root does not exist

- 排查链：先误判为 healthcheck（间隔撞车 10s）→ 渲染配置验证 healthcheck 是 agent 不是 root → docker ps -a 排除其他容器 → 容器 healthy 且 pg_isready 实测正常，确认报错另有来源。
- 结论：非故障，是噪音（怀疑 Docker Desktop backend 对已发布端口的周期性探活，未最终定案，端口迁移实验未执行）。
- 处置：接受噪音，记入 README 已知问题。服务功能全量验证正常。
- 教训：规律性报错先查发起者频率与主体健康度；healthy 状态与报错并存时说明报错来自第三方。

## Day 3：数据事故记录

- docker compose down -v 把旧项目数据卷一起删了，agent 库开发数据丢失（第 9 坑遗留的迁移计划对象随之消失）。
- 复盘：带销毁语义的参数（-v/--rm/rm -f）执行前先确认作用对象；数据迁移必须先备份后销毁。

## Day 4：pytest

### 14. SQLAlchemy asyncio 三条铁律

1. **lazy load 禁区**：db.delete(obj) 会遍历关系属性处理级联 → Conversations.messages 是 lazy load → 同步 IO 在 greenlet 外必炸 MissingGreenlet。修：delete 前显式加载（db.get + options=[selectinload(...)]）。
2. **session.get 复活已删对象**：delete+commit 后 session.get(主键) 走身份映射残留的过期/已删状态路径，触发同步 IO 炸 MissingGreenlet。修："删除后验证"用新 session（旁观者视角），不操作者的 session 验自己的操作。
3. **expire_all 是同步习惯**：async 下用显式查询 + 新 session 替代 session 状态操纵。
- 附：count_messages（纯显式查询 select(func.count())）不碰身份映射，所以它一直没事——诊断时对比"哪些查询炸哪些不炸"就是定位关键。

### 15. 测试假阳性

- 现象：test_expire 一直绿，某次真实失败才暴露 set('t:2') 后断言 get('message:2')（key 不一致，get 永远 None，测了个寂寞）。
- 教训：断言的目标必须是本测试的行为产物；"通过了"要先问"它真的验证了吗"。Review 测试代码专抓这类。

### 16. f-string 漏前缀导致唯一约束重复

- 现象：create_user(db, "alice_{uuid4().hex[:8]}", ...) 没有 f 前缀，uuid 不求值，每次都是同一个字面量 → UniqueViolation。
- 教训：和 .env 的 ${PG_USER} 字面量同源——引用写了，插值没发生。改完代码先核对插值是否真的发生。

### 17. fixture 改元组破坏旧使用者

- 现象：db fixture 改成 yield session, maker 后，没改的测试拿到的 db 是元组，.add() 炸 AttributeError。
- 教训：改共享 fixture 的签名 = 改所有使用者的契约。拆成两个独立 fixture（db 操作用 / maker 验证用）比元组拆包干净。

### 旧测试盘点

- test_db.py：教学练习代码（无 assert 全 print）→ 移出 tests/。
- test_agent_db.py：手工冒烟脚本 → 级联删除用例改造成正式测试。
- test_agent_redis.py：手工冒烟 → 改造成 4 个 cache 用例。
- test_concurrent_chat.py：连真服务器+真 LLM → 移出 pytest（并发回归留 Day 6 验收用）。
- test_async.py：week02 练习（import 期 asyncio.run）→ 移出。
- 共同病灶：import 期副作用 / print 替代 assert / 无隔离——改造本质是治这三病。

### 事件循环坑的系统性修复（坑 11 落地）

- conftest.py 顶部 set_event_loop_policy(WindowsSelectorEventLoopPolicy())，必须在 import app.main（连带建 engine）之前。
- 注意：重写 conftest 时把这几行弄丢过一次，导致 cascade 全炸 ProactorEventLoop——共享基建文件是全局依赖，改它要跑全量验证。

## Day 5：日志与 Ruff 阶段

### 18. 日志格式分裂（uvicorn 不冒泡）

- 现象：自己的日志带时间戳，uvicorn 的 INFO: Started server 是默认格式。
- 原因：uvicorn/uvicorn.error/uvicorn.access 自带 handler 且不冒泡到 root。
- 解决：setup_logging 里显式清三个 logger 的 handlers 并 propagate=True。

### 19. DEBUG 级日志泄漏

- 现象：root 级别应为 INFO，却出现 DEBUG asyncio Using proactor。
- 原因：.env 里 LOG_LEVEL=DEBUG（做双向验证后忘改回）。
- 解决：改回 INFO。教训：验证性配置改动用完立刻还原，或用 git diff 检查 .env。

### 20. Ruff 首扫 43 条的技术债

- F811：conversations.py 两个路由函数同名——真 bug，第一个函数名被覆盖，重命名 api_create_user 修复。
- F403/F405：test_cascade 星号导入 → 改显式导入（顺带暴露 Conversations 的隐式依赖链）。
- E712：assert ok == True → assert ok。
- E402：main.py 的 import 后置是故意的（setup_logging 先于业务模块）→ noqa 豁免 + 理由注释；import_find.py 是残留脚本 → 清理。
- 经验：Ruff 抓的不只是格式——F811 是藏了很久的真 bug。

### 21. THINKING 字段的类型错位

- 现象：Settings 里 THINKING: dict，chat_service 函数签名却标 thinking: bool = settings.THINKING。
- 原因：环境变量读 dict 会变字符串，且它不是环境配置（换环境不变）。
- 解决：挪为 chat_service 模块常量 THINKING_BODY，函数签名类型改 dict。
