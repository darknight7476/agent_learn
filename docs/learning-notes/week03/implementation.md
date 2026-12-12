# 自己实现的功能和代码

### Dockerfile

```dockerfile
FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /usr/local/bin/
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
COPY ./pyproject.toml /app
COPY ./uv.lock /app
RUN uv sync --locked --no-install-project
COPY ./app ./app
RUN uv sync --locked
ENV PATH="/app/.venv/bin:$PATH"
ENTRYPOINT ["uvicorn"]
CMD ["app.main:app", "--host", "0.0.0.0"]
```

关键设计（每条都有对应知识点）：

- 先 COPY 依赖清单再安装、最后 COPY 代码：layer 缓存优化，改代码不触发重装依赖。
- COPY ./app ./app（不是 ./app /app）：WORKDIR /app 已存在，目标写成 ./app 才会新建子目录，main.py 落在 /app/app/main.py，与 app.main:app 模块路径匹配。写错会导致 ModuleNotFoundError。
- ENTRYPOINT + CMD 组合：主程序锁死，参数可被 run 时覆盖。
- --host 0.0.0.0：uvicorn 默认 127.0.0.1 在容器里无法被端口映射访问。

### .dockerignore

```
tests/
.pytest_cache/
.python-version
**/.env
.venv/
__pycache__/
*.pyc
```

要点：**/.env 通配任意层级（app/core/.env 也在内），防止 API Key 进镜像。

### 依赖对账脚本 check_deps.py

用 ast 模块解析 app/ 下全部 import，过滤标准库和自身包后输出第三方依赖清单，与 pyproject.toml 对账。正是这个脚本揪出了漏掉的 openai。

### config.py env_file 锚定修正

```python
BASE_DIR = Path(__file__).resolve().parents[2]   # app/core/config.py 上溯三层 = 项目根
model_config = SettingsConfigDict(
    env_file=BASE_DIR / ".env",
    extra="ignore",
)
```

对比过相对路径写法 env_file=".env"（按 CWD 解析，从不同目录启动会读不到），最终选文件位置锚定：与启动方式解耦，本地和容器都稳定。

### Day 2 最终运行状态

- 镜像 llm-service:v1 构建成功，378MB（对比未优化方案 1GB+）。
- 容器运行：docker run -d --name llm-api -p 8000:8000 --env-file ./.env llm-service:v1
- 启动日志正常，/docs 返回 200，数据库/Redis 经 host.docker.internal 连通。
- 最终 .env 关键配置（密码打码）：
  - DATABASE_URL=postgresql+psycopg://postgres:***@host.docker.internal:5432/agent
  - REDIS_URL=redis://host.docker.internal:6379/0
  - （Day 3 换 Compose 后主机部分将改为 db / redis 服务名）

### compose.yaml 最终结构

- services: api（build: .，端口 ${API_PORT}:8000，env_file + environment 覆盖两个 URL 为服务名形式）/ db（postgres:16，无 container_name，PG_* 变量注入，pg_isready healthcheck）/ redis（redis:7，requirepass，redis-cli --pass healthcheck）。
- depends_on 全部 service_healthy：api 等 db/redis 真正就绪才启动。
- volumes 顶层定义 postgres_data / redis_data，service 内挂载；实际卷名 projects_postgres_data（项目名默认=目录名）。
- 端口全绑 127.0.0.1（.env 里端口变量写成 127.0.0.1:8000 形式），最小暴露面：只有 api 对宿主机可见。
- environment 段实现配置单一来源：DATABASE_URL/REDIS_URL 在 compose.yaml 引用 ${PG_PASSWORD} 等变量拼接，.env 只放叶子值。

### 关键配置决策记录

- PGDATA 子目录方案：评估后放弃（无明确动机，回归官方默认 /var/lib/postgresql/data，少一个变量少一个坑）。
- container_name：删掉手写名，用 Compose 默认命名（全局唯一硬编码妨碍多环境）。
- healthcheck 写死真实值：pg_isready -U agent -d agent_db 是本项目自建的用户/库，硬编码不造成环境漂移，反而少一层插值断点。
- DEEPSEEK_API_KEY：不进 .env，shell set + compose environment 引用（Key 不落盘）。

### Day 3 验证结果

- docker compose up -d 后三容器全 healthy（projects-api-1 / projects-db-1 / projects-redis-1）。
- 创建会话接口：返回 user_id=1 会话 id=3（API 容器写入 db 容器成功，UTC 时间戳 +00:00，注意后续展示时区差 8 小时）。
- 聊天接口：user_message_id=4 / assistant_message_id=5 落库 + DeepSeek 真实回复 → PostgreSQL 写、消息持久化、API Key 注入、容器网络 DNS 四条链路一次验证通过。
- Redis 缓存读写验证通过。
- 遗留：root FATAL 日志噪音（无害，未做端口迁移实验）；测试连接耗时未量化（感觉是网络延迟，待用脚本测）。

## Day 4：pytest

### tests/ 最终结构

- conftest.py：事件循环策略（最顶部，先于 import app）+ client fixture（with TestClient 触发 lifespan + teardown 清 overrides）+ cache fixture（scan_iter 清 t:* + aclose）+ db fixture（create_all 幂等建表 + teardown 按外键逆序 DELETE 清数据）+ maker fixture（验证用 sessionmaker）+ mock_llm fixture（monkeypatch call_deepseek）。
- test_health.py：test_root / test_docs（基建验证）。
- test_chat.py：test_chat_success（Mock + 自建数据 + reply 内容断言）/ test_chat_missing_field（422）/ test_chat_model_down（OpenAIError → 502 异常翻译层验证）。
- test_cache.py：set/get、查不存在、过期（expire=2+sleep3）、删除，4 用例，key 统一 t: 前缀。
- test_cascade.py：级联删除（selectinload 显式加载 + 新 session 旁观验证 + uuid 用户名）。

### 测试策略要点

- Mock 切入点选 call_deepseek（模块属性替换）：隔离面大，chat_with_history 的落库/缓存逻辑真实执行。
- 聊天测试自建 user+conversation（uuid 用户名），不依赖库内既有数据——404 假象的教训。
- 级联删除验证用 maker 新开 session：避开已删对象的身份映射污染。

### 跑法

```cmd
uv run pytest -v          # 全量 10 passed in ~31s
uv run pytest tests/test_chat.py -v    # 单文件
```

### 排错轨迹

3挂2错 → conftest 事件循环丢失 + with 丢失 → 6过2错4挂 → 404 真因（数据依赖 + cascade 全表清理连带）→ f-string 漏前缀 → cascade 逻辑残缺 → MissingGreenlet（lazy load + get 复活）→ fixture 元组契约破坏 → test_expire 假阳性暴露（key 不一致）。每步都靠"读文件拿证据"定位。

## Day 5：日志/异常/Ruff 落地

### app/core/logging.py

- setup_logging(level)：StreamHandler + 统一 formatter + root.setLevel（幂等）+ 接管 uvicorn 三 logger。
- get_logger(name)：全项目 logger 统一入口，各文件 get_logger(__name__)。
- main.py：setup_logging(settings.LOG_LEVEL) 在所有 app.* import 之前（noqa: E402 豁免 + 理由）。

### app/core/exceptions.py

- ModelCallError(message, cause)：service 层业务异常，保留原始异常链。
- 翻译链：chat_service 捕 OpenAIError/TimeoutError → logger.error → raise ModelCallError from e；chat.py 捕 ModelCallError → HTTPException(502, 干净 detail)。
- main.py 全局兜底 handler：Unhandled → logger.exception + 500 不泄堆栈。

### 配置收尾

- LOG_LEVEL 进 Settings（环境变量，换环境会变）。
- THINKING 挪为 chat_service.THINKING_BODY 业务常量（换环境不变），函数签名类型修正 dict。

### Ruff 接入

- pyproject.toml：[tool.ruff] line-length 88 / py311，lint select E/F/I。
- 首扫 43 条 → 分类处置（F811 真 bug 重命名 / 星号导入显式化 / E712 修 / E402 noqa 豁免）→ ruff check 0 errors。
- 架构检查：不拆 repositories（同层同职责、规模未到、单人项目）。
