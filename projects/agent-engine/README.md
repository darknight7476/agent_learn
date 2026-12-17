# Simple Agent Engine

不依赖 LangChain/LangGraph,基于 Python + DeepSeek API 手写的最小可用 Agent:Tool Registry / Tool Executor / Agent Loop / 消息状态管理,支持多轮工具调用、最大步数兜底与结构化错误恢复。项目目的是理解 Agent 执行机制的每一层,而非生产框架替代品。

## 核心功能

- Tool Calling:DeepSeek 结构化 tool_calls 解析,支持一次响应多个调用
- Tool Registry:统一注册/查询/导出 Schema(单一事实源)
- Tool Executor:参数解析、异常捕获、错误信封(Observation)回传
- Agent Loop:多轮调用,模型自主决定退出,max_steps 耗尽后强制总结兜底
- AgentState:每次运行独立的过程状态(消息历史/步数/工具调用记录)

## 项目结构

```text
agent-engine/
├── app/
│   ├── agent/
│   ├── core/
│   ├── tools/
├── examples/
├── tests/
├── pyproject.toml
├── README.md
└── uv.lock
```

| 模块         | 核心职责            | 变化理由            |
| ------------ | ------------------- | ------------------- |
| LLMClient    | 模型通信            | 换模型/SDK/重试策略 |
| ToolRegistry | 注册/查询/导出菜单  | 工具增减            |
| ToolExecutor | 执行/异常/错误信封  | 校验/超时策略       |
| AgentLoop    | 循环控制/退出/兜底  | 终止策略            |
| Agent        | 门面,组装与唯一入口 | 接线方式            |

## 环境配置

```bash
uv sync
DEEPSEEK_API_KEY=你的API_KEY
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
```

## 运行方式

### 运行

```bash
uv run python -m examples.agent_demo
```
### 测试
```bash
uv run python -m pytest -v
```

六类典型任务实测，模型自主选择工具、多轮调用、失败后诚实上报

| 用户问题                | 实测行为                                                  |
| ----------------------- | --------------------------------------------------------- |
| 计算 123 × 456          | calculator(op=mul) → 56088                                |
| 查询北京天气            | get_weather → 晴天 8℃ + 出行建议                          |
| 搜索包含 FastAPI 的文件 | search_files → 1 个文件，模型主动说明“未截断，是全部匹配” |
| 你好，介绍自己          | 不调工具，如实介绍三个工具                                |
| 100+200 再乘 3          | 两轮:add(100,200) → mul(300,3) → 900                      |
| 查询广州天气            | 连续失败 → 自主换 4 种写法重试 → 如实上报、拒绝编造数据   |

## 技术栈

- Python 3.11 
- openai SDK(DeepSeek 兼容接口)
- Pydantic 
- pytest 
- uv

## 设计决策
- 为什么收尾调用不传 tools?→ 强制总结模式;max_steps 耗尽时复用同一语义做兜底
- 为什么错误用信封回传而不抛异常?→ 错误也是 Observation,模型可基于错误改写回答
- 为什么搜索根目录不做成参数?→ 信任边界:资源访问范围必须钉死在代码里