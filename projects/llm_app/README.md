# Agent Engineering

一个基于 Python 和大语言模型构建的模块化 Agent 系统，旨在通过工程实践学习 Agent 的核心原理与开发方法。

## 1. 项目简介

本项目从零构建一个 Agent 系统，逐步实现大语言模型调用、工具调用、上下文管理、Memory 和 RAG 等核心能力。

项目采用模块化、分层架构设计，注重代码的可维护性、可扩展性和可测试性。第三周完成了容器化部署（Docker Compose 三容器编排）、自动化测试（pytest 10 用例）与工程规范（统一日志、异常分层、Ruff）。

## 2. 项目功能

- [x] 项目基础结构
- [x] FastAPI 服务
- [x] LLM API 调用（含 SSE 流式输出）
- [x] 全链路异步并发处理（asyncio + 异步客户端）
- [x] PostgreSQL 持久化（用户/会话/消息三表关联）
- [x] 聊天历史记录保存与查询
- [x] Redis 缓存（Cache-Aside + 写入失效 + 故障降级）
- [x] Docker 容器化（Dockerfile + Compose 三服务编排）
- [x] 自动化测试（pytest 10 用例：健康检查 / 聊天 Mock / 缓存 / 级联删除）
- [x] 统一日志系统（分级 + 容器友好输出）
- [x] 异常分层处理（业务异常与 HTTP 翻译分离 + 全局兜底）
- [x] Ruff 代码规范（0 errors）

## 3. 项目架构

```
             Client
               |
               v
          FastAPI API
               |
       +-------+--------+
       |                |
       v                v
   Chat Service    History Service
       |                |
       v                v
   Async LLM        PostgreSQL
   (DeepSeek)       (持久化)
       |                |
       +-------->  Redis Cache
                  (历史消息缓存)
```

代码位于 `projects/` 目录：

```
projects/
├── app/
│   ├── main.py                # FastAPI 入口，lifespan 管理连接，全局异常兜底
│   ├── api/                   # API 层（薄转发，参数校验，异常翻译）
│   │   ├── chat.py            # /chat 相关接口
│   │   ├── conversations.py   # 会话管理接口
│   │   └── users.py
│   ├── core/
│   │   ├── config.py          # pydantic-settings 配置（读取根目录 .env）
│   │   ├── logging.py         # 统一日志（分级 + uvicorn 接管）
│   │   └── exceptions.py      # 业务异常定义（ModelCallError 等）
│   ├── db/
│   │   ├── database.py        # PG 引擎/Session + Redis 客户端 + 依赖注入
│   │   └── pg_model.py        # ORM 模型（User/Conversations/Messages）
│   ├── schemas/               # Pydantic Schema（请求/响应模型）
│   │   ├── chat.py
│   │   └── conversation.py
│   ├── service/               # 业务逻辑层
│   │   ├── chat_service.py    # 聊天链路：校验→存用户消息→调模型→存回复→失效缓存
│   │   ├── cache_service.py   # 通用 CacheService（Cache-Aside + 故障降级）
│   │   └── db_curd.py         # 数据库 CRUD（归属校验、分页、缓存读写）
│   └── utils/
│       └── message.py         # ORM 对象 → JSON-safe dict 转换
├── tests/                     # pytest 套件（10 用例）
│   ├── conftest.py            # fixture 基建（client/cache/db/maker/mock_llm）
│   ├── test_health.py         # 健康检查（2 用例）
│   ├── test_chat.py           # 聊天接口 Mock 测试（3 用例）
│   ├── test_cache.py          # Redis 缓存读写/过期/删除（4 用例）
│   └── test_cascade.py        # 级联删除（1 用例，旁观者 session 验证）
├── Dockerfile                 # uv 方案构建（python:3.11-slim + uv.lock 锁定安装）
├── compose.yaml               # 三服务编排：api / db(postgres:16) / redis(redis:7)
├── pyproject.toml             # 依赖声明 + pytest + ruff 配置
├── uv.lock                    # 依赖锁定（与容器构建同源）
├── .env.example               # 环境变量脱敏模板
├── .dockerignore              # 排除 .env/.venv/__pycache__ 等不入镜像
└── .gitignore
```

### 模块说明

| 模块            | 职责                    |
| --------------- | ----------------------- |
| api             | HTTP 接口、参数校验、依赖注入、业务异常→HTTP 翻译，保持薄转发 |
| service         | 业务逻辑：聊天链路、缓存策略、业务异常抛出（不感知 HTTP） |
| core            | 配置集中管理、统一日志、业务异常定义 |
| db              | 连接管理（lifespan）、ORM 模型、CRUD |
| schemas         | Pydantic 请求/响应模型（与 ORM Model 分离） |
| utils           | 通用工具（对象序列化转换） |
| tests           | pytest 套件（Mock 隔离 LLM，不依赖外部服务） |

### 核心设计

- **并发**：全链路异步（FastAPI + SQLAlchemy psycopg 异步 + redis.asyncio），10 并发聊天实测 2.00s 完成（串行需 15-20s）
- **事务边界**：用户消息先 commit 再调用大模型，模型失败时用户消息保留、可重试
- **Cache-Aside**：读时未命中回源回填（TTL 300s），写后失效；Redis 故障自动降级直查 PG，不拖垮主流程
- **归属校验**：查询/聊天前一条 select 同时校验会话存在与归属，统一返回 404
- **异常分层**：service 抛业务异常（ModelCallError）→ API 层翻译为 HTTP 502 → 全局兜底 handler 接漏网异常（500 不泄堆栈）
- **依赖锁定**：uv.lock 精确锁定版本，本地 `.venv` 与容器内构建同一依赖清单

## 4. 技术栈

- Python 3.11+
- uv（依赖管理与虚拟环境）
- FastAPI
- Pydantic / pydantic-settings
- SQLAlchemy 2.0（psycopg 3 异步驱动）
- Redis（redis.asyncio）
- DeepSeek API
- Docker / Docker Compose（postgres:16 + redis:7 + api 三服务）
- Pytest / pytest-asyncio
- Ruff（代码检查与格式化）

## 5. 环境要求

- Docker Desktop（含 Compose）——推荐部署方式
- uv——本地开发方式
- Git
- DeepSeek API Key

## 6. 安装与配置

### 6.1 克隆项目

```bash
git clone https://github.com/你的用户名/agent-engineering.git
cd agent-engineering/projects
```

### 6.2 配置环境变量

复制脱敏模板并填入真实值：

```bash
cp .env.examples .env    # Windows: copy .env.examples .env
```

编辑 `.env`，必填：

| 变量 | 说明 |
| --- | --- |
| DEEPSEEK_API_KEY | DeepSeek 平台申请的 API Key |
| DATABASE_URL | PostgreSQL 连接串（容器部署时主机填 db） |
| REDIS_URL | Redis 连接串（需带密码） |
| PG_USER / PG_PASSWORD / PG_DB | Compose 首次启动时用于初始化数据库 |
| REDIS_PASSWORD | Redis 容器密码（与 REDIS_URL 中一致） |

请勿将包含真实 API Key 和密码的 `.env` 提交到 Git（.gitignore 已排除）。

### 6.3 Docker 部署（推荐，一条命令起全套）

```bash
docker compose up -d --build
docker compose ps          # 三个服务全部 healthy/running
docker compose logs -f api # 查看 API 日志
```

Compose 会启动三个服务：

- **api**：FastAPI 服务（端口 ${API_PORT} → 8000，默认绑定 127.0.0.1）
- **db**：PostgreSQL 16（数据持久化在命名卷 postgres_data）
- **redis**：Redis 7（带 requirepass，数据持久化在命名卷 redis_data）

api 通过 healthcheck 等 db/redis 真正就绪后才启动；服务间用服务名通信（db:5432 / redis:6379），不依赖宿主机。

启动后访问：

- Swagger 文档：http://127.0.0.1:8000/docs

数据库表在应用首次启动时由 lifespan 自动创建，无需手动初始化。

### 6.4 本地开发方式（uv）

```bash
uv sync                    # 按 uv.lock 创建 .venv 并安装锁定依赖
uv run uvicorn app.main:app --reload
```

本地开发需要宿主机上可访问的 PostgreSQL 和 Redis（可用上面 Compose 的 db/redis，连接串主机用 localhost）。

注意：本地直接跑 pytest 连接的是 `.env` 中的 DATABASE_URL；容器内服务则使用 compose 注入的配置。

## 7. API 使用示例

### POST /conversations —— 创建会话

```json
{
    "user_id": 1,
    "title": "Agent 学习记录"
}
```

### POST /chat/history/chat —— 发送消息（带历史持久化）

请求：

```json
{
    "user_id": 1,
    "conversation_id": 2,
    "messages": "你好，请介绍一下你自己"
}
```

返回示例：

```json
{
    "conversation_id": 2,
    "user_message_id": 51,
    "assistant_message_id": 52,
    "reply": "你好！很高兴见到你 😊 ..."
}
```

模型调用失败时返回 502（业务异常分层翻译），用户消息已保留可重试。

### GET /conversations/{conversation_id}/messages —— 查询历史消息

```text
GET /conversations/2/messages?user_id=1&limit=50&offset=0
```

返回示例：

```json
[
    {"id": 4, "role": "user", "content": "你好", "created_at": "2026-12-06T09:25:02.776114Z"},
    {"id": 5, "role": "assistant", "content": "你好！很高兴见到你 😊", "created_at": "..."}
]
```

首次查询走 PostgreSQL 并回填 Redis 缓存，后续查询直接命中缓存。

## 8. 运行测试

```bash
uv run pytest -v          # 全量 10 用例
uv run pytest tests/test_chat.py -v   # 单文件
```

测试不消耗 DeepSeek API 额度（模型调用通过 monkeypatch 隔离），不依赖外部网络；数据库测试连接 `.env` 指定的 PostgreSQL/Redis，测试数据自动清理。

实测数据：10 并发聊天 2.00s 全部成功；缓存命中后 10 并发查询 0.28s（平均 28ms/请求）；模型调用失败时用户消息 100% 保留。

## 9. 代码规范

```bash
uv run ruff check .       # 检查（当前 0 errors）
uv run ruff check . --fix # 自动修复
uv run ruff format .      # 格式化
```

规则配置在 pyproject.toml（E/F/I，line-length 88）。个别位置使用 `# noqa: E402 — 理由` 显式豁免（如 main.py 的日志初始化必须先于业务模块导入）。

## 10. 已知问题

- Windows 本地运行 pytest 前需确认事件循环策略（conftest.py 已内置 WindowsSelectorEventLoopPolicy，勿删）
- Docker Desktop 环境下 db 容器日志可能出现周期性 `role "root" does not exist` FATAL，来自 Docker 后台组件对已发布端口的探测，无害可忽略

## 11. 开发计划

- [x] 完成基础 LLM Client
- [x] 实现会话管理
- [x] 实现聊天历史持久化
- [x] 实现 Redis 缓存与并发支持
- [x] Docker 容器化与 Compose 编排
- [x] pytest 自动化测试体系
- [x] 统一日志 / 异常分层 / Ruff 工程规范
- 接入认证系统（JWT，替代明文 user_id）
- 会话级消息顺序控制（解决并发回复乱序）
- SSE 流式输出与持久化结合
- Alembic 数据库迁移
- 实现 Agent 执行循环
- 实现工具注册和调用
- 实现 Memory
- 实现 RAG
- 密钥管理升级（Docker secrets）

## 12. 相关文档

- [第三周总结](docs/learning-notes/week03/weekly-summary.md)
- [第三周知识点](docs/learning-notes/week03/concepts.md)
- [踩坑记录](docs/learning-notes/week03/problems.md)
- [第二周总结](docs/learning-notes/week02/weekly-summary.md)

## 13. License

本项目采用 MIT License。
