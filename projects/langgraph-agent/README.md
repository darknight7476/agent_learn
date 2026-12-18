# langgraph-agent

基于 LangGraph 的 Tool Calling Agent：用图结构组织 LLM 与工具调用循环，接入 DeepSeek。本项目是 week04 手写 Agent（agent-engine）的框架化重构，目的是理解框架组件与底层手写机制的一一对应。

## 功能

- 工具调用循环：chatbot（LLM 节点）↔ ToolNode，tools_condition 条件路由
- 双工具：calculator（整数加法）、str_count（字符统计）
- 多步推理：模型可连续调用工具，直到给出最终答案
- 多轮对话：手动传递完整消息列表（跨调用自动记忆属 week06 Checkpointer 范围）
- 测试：3 个单元测试（不烧 API）+ 1 个集成测试（integration 标记）

## 技术栈

Python 3.11 / uv（pyproject.toml + uv.lock 唯一真源） / LangGraph 1.3.4 / langchain-openai（ChatOpenAI 兼容层） / DeepSeek API / pytest

## 环境配置

项目根目录创建 `.env`（约定：= 两边无空格、值无引号）：

```
DEEPSEEK_API_KEY=sk-xxxx
DEEPSEEK_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

## 安装依赖

```bash
uv sync
```

## 运行方式

```bash
# 图基础实验（Graph/State/Reducer 对照）
uv run python examples/basic_graph.py

# Agent 示例（examples 内自带 config/tool，独立于 src）
uv run python examples/deepseek_agent.py

# 以包方式构建并调用图
uv run python -c "from langgraph_agent.graph import build_graph; from langchain_core.messages import HumanMessage; print(build_graph().invoke({'messages': [HumanMessage('1+1=?')]})['messages'][-1].content)"
```

## 项目结构

```text
langgraph-agent/
├── examples/
│   ├── basic_graph.py        # Day1-3：图基础与 Reducer 对照实验
│   ├── config.py / tool.py / deepseek_agent.py   # Day5 示例（独立于 src）
├── src/langgraph_agent/
│   ├── __init__.py
│   ├── config.py             # load_dotenv + ChatOpenAI(DeepSeek)
│   ├── state.py              # State(MessagesState)
│   ├── tools.py              # @tool calculator / str_count
│   ├── nodes.py              # chatbot 节点（bind_tools 在函数内）
│   └── graph.py              # build_graph()：START→chatbot→条件边→tools→chatbot
├── tests/
│   ├── test_router.py        # tools_condition 直测（不烧 API）
│   ├── test_graph.py         # 图结构断言
│   ├── test_tools.py         # 工具单元测试（invoke + schema）
│   └── test_agent.py         # 集成测试（integration 标记，真实调用）
├── pyproject.toml            # package=false；pytest pythonpath=["src"]
├── .env / .env.example
└── README.md
```

## Agent 执行流程图

```mermaid
flowchart TD
    S([START]) --> LLM[chatbot：调 DeepSeek，写 AIMessage]
    LLM -- 有 tool_calls --> TOOL[ToolNode：执行工具，写 ToolMessage]
    TOOL --> LLM
    LLM -- 无 tool_calls --> E([END])
```

## 手写 vs 框架对照（week04 agent-engine → 本项目）

| week04 手写 | week05 LangGraph |
| --- | --- |
| loop 主循环 | Graph 执行流程 |
| Agent 整体 | Graph（构建 + 执行整体） |
| run() 被调用 | invoke() |
| AgentState | MessagesState |
| if/else 判断 | 条件边（tools_condition） |
| executor / Tool 分发器 | ToolNode |
| 结束判断 | END |
| append_message | add_messages Reducer |
| max_steps | recursion_limit（非等价：业务兜底 ≠ 运行时硬停） |
| （无对应物） | compile 构建期校验——框架多出的一层 |

## 测试示例

```bash
uv run python -m pytest -m "not integration"   # 日常：3 个单元测试，不烧 API
uv run python -m pytest -m integration          # 集成：真实调用一次 DeepSeek
uv run python -m pytest                         # 全部（当前 4 passed）
```

实测场景（记录于 week05 笔记）：`你好` 直接回答不调工具；`123+456` 单次调用；`100×200` 被模型分解成 9 次加法完成（LLM×10、ToolNode×9，prompt_tokens 301→2084）；多步题 `先算100+200再乘3` 得 900。
