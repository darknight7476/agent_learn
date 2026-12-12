# 本周总结

## Day 1：Docker 基础 ✅

- 掌握镜像/容器/Volume/Network 四个核心概念，用自己的话完成概念卡。
- 实验全部通过：hello-world、nginx 端口映射变体（8080:80 / 80:80 / 8080:8080）、Volume 跨容器数据存活验证。
- 结论沉淀：-p X:Y 中 X 是宿主机端口 Y 是容器端口；数据生命周期与容器脱钩靠 Volume。

## Day 2：Dockerfile ✅

- 产出：uv 方案 Dockerfile、.dockerignore、check_deps.py 对账脚本、修正 config.py 的 env_file 锚定。
- 镜像 llm-service:v1 构建 + 运行成功，Swagger 200。
- 排错 9 连：网络拉取 → dockerd 配置 → env 空格 → env 引号 → openai → greenlet → asyncpg → API Key 注入 → localhost 跨容器。全部亲自修复，无抄答案。
- 核心收获：隐式依赖对账方法论、惰性连接、容器网络三层路径。

## 计划偏差记录

- pip freeze → requirements.txt 方案作废（改用 uv + uv.lock，比计划更优）。
- fastapi dev 开发模式确认不能用于容器（热重载无意义），已用 uvicorn 生产命令替代。
- Day 1 的 docker inspect 对比实验跳过（不阻塞主线，回头补）。

## Day 3：Compose ✅

- 产出：compose.yaml（自己写的 46 行，非抄模板）+ .env 重构（叶子值化）+ DEEPSEEK_API_KEY 注入方案。
- 核心概念全过：服务名 DNS（127.0.0.11）、最小暴露面、depends_on 两种写法本质、顶层卷定义/service 挂载、声明式重建。
- 排错 4 连（.env 嵌套引用、字面量注入、ProactorEventLoop、root FATAL 噪音），全程自证 + 我读文件协助定案。
- 功能验收：三容器 healthy、会话创建落库、DeepSeek 聊天全链路（消息 id 4/5）、Redis 缓存读写——全部通过。

## Day 4：pytest ✅

- 产出：tests/ 四文件 + conftest 基建，**10/10 全绿**（~31s）。
- 能力达成：pytest 编写 / TestClient / Mock 隔离 LLM / 数据库 CRUD 测试 / 假阳性识别 / SQLAlchemy asyncio 三铁律。
- 混合测试选型落地：PG 真库 + 精确清理（DELETE 按外键逆序）+ 旁观者 session 验证。
- 旧测试五文件盘点处置完毕（改造 2 / 移出 3）。
- 环境统一：Conda → .venv（uv.lock 唯一真源），pytest 系列进 dependency-groups test。

## Day 5：日志/异常/Ruff ✅

- logging：统一格式（含 uvicorn 接管）、LOG_LEVEL 配置化、get_logger(__name__) 全项目铺开。
- 异常：分层翻译（ModelCallError → API 502）+ 全局兜底，业务 404 与系统异常日志职责分清。
- 配置：LOG_LEVEL 进 Settings；THINKING 判定为业务常量挪出 Settings。
- Ruff：43 → 0 errors，抓到 F811 真 bug；架构检查通过（不拆 repositories）。
- pytest 全量复验通过（异常翻译改造未破坏行为）。
- 遗留：两种 404 日志对照实验跳过（记录在案）。
- [ ] git commit: refactor: logging 体系 + 异常分层 + Ruff 清理（43→0）
