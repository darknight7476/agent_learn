# langgraph-agent

基于 LangGraph 的 Agent 工程实践：week05 完成 Tool Calling Agent 的框架化重构；week06 在此基础上加入 **Memory / Checkpoint / Human-in-the-loop**——跨轮会话记忆、SQLite 持久化、中断-审批-恢复与多用户隔离。

## 功能

- week05：工具调用循环 chatbot ↔ ToolNode，tools_condition 条件路由；双工具 calculator（整数加法）/ str_count（字符统计）；多步推理
- week06 Memory / Checkpoint：
  - State + Checkpointer：同一 thread_id 多轮对话，历史消息自动累积（add_messages Reducer）
  - InMemorySaver / SqliteSaver：State 快照持久化；支持进程重启后恢复（SQLite）
  - Human-in-the-loop：`build_task_graph()` 四节点 `plan → approval(interrupt) → execute / rejected`
  - 人工审批：`Command(resume=...)` 恢复执行；`ApprovalDecision` 用 Pydantic `StrictBool` 严格校验
  - 多用户隔离：`TaskService` 按 thread_id → owner(user_id) 校验权限（教学版内存态）
- 测试：11 passed（含 1 个 integration 标记的真实 DeepSeek 调用）

## 技术栈

Python 3.11 / uv（pyproject.toml + uv.lock 唯一真源）/ LangGraph 1.3.4 / langchain-openai（ChatOpenAI 兼容 DeepSeek）/ langgraph-checkpoint-sqlite / Pydantic / pytest 9.2

## 环境配置

项目根目录 `.env`（约定：`=` 两边无空格、值无引号）：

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
# 图基础 / Memory / Checkpoint / Interrupt 演示（从项目根执行）
uv run python -m examples.basic_graph
uv run python -m examples.simple_memory
uv run python -m examples.checkpoint_demo
uv run python -m examples.interrupt_demo

# 真实 DeepSeek 调用示例
uv run python -m examples.deepseek_agent
uv run python -m examples.chat_memory_demo      # 多轮对话：第二轮问「我是谁」

# SQLite 持久化 + 两次独立进程重启恢复（脚本用 ../data/checkpoints.db，需在 examples 目录运行）
cd examples
# PowerShell: $env:PYTHONPATH=".."    cmd: set PYTHONPATH=..
uv run python sqlite_restart_demo_create.py     # 进程 1：创建任务到审批中断后退出
uv run python sqlite_restart_demo_restart.py    # 进程 2：新进程恢复（thread1 拒绝 / thread2 批准）
```

## 项目结构

```text
langgraph-agent/
├── app/
│   ├── main.py
│   ├── agent/
│   │   ├── state.py          # State(MessagesState) + user_id/task/plan/approved/task_status/task_result
│   │   ├── nodes.py          # chatbot / plan_node / approval_node(interrupt) / execute_node / rejected_node
│   │   ├── tools.py          # @tool calculator / str_count
│   │   ├── graph.py          # build_graph() / build_task_graph()
│   │   └── task_service.py   # TaskService：thread_id→owner 权限层（教学版内存 dict）
│   └── core/
│       └── config.py         # load_dotenv + ChatOpenAI(DeepSeek)
├── examples/
│   ├── basic_graph.py        # 图基础与 Reducer 对照实验
│   ├── simple_memory.py      # Python 字典模拟多 thread 对话历史
│   ├── checkpoint_demo.py    # get_state / history / Replay / Fork / 序列化报错
│   ├── interrupt_demo.py     # 中断→批准/拒绝→恢复 演示
│   ├── sqlite_restart_demo_create.py / sqlite_restart_demo_restart.py
│   └── chat_memory_demo.py / deepseek_agent.py / config.py / tool.py
├── tests/
│   ├── test_interrupt.py     # 批准/拒绝/非法输入/错 thread 状态不变/重复提交
│   ├── test_multi_user.py    # 多 thread 隔离/TaskService 权限/帧数断言
│   ├── test_agent.py         # 集成测试（integration 标记，真实 DeepSeek 调用）
│   └── test_graph.py / test_router.py / test_tools.py
├── data/                     # checkpoints.db（运行时生成，已 gitignore）
├── pyproject.toml / uv.lock
├── .env / .env.example
└── README.md
```

## Agent 执行流程图（week05 Tool Calling）

```mermaid
flowchart TD
    S([START]) --> LLM[chatbot：调 DeepSeek，写 AIMessage]
    LLM -- 有 tool_calls --> TOOL[ToolNode：执行工具，写 ToolMessage]
    TOOL --> LLM
    LLM -- 无 tool_calls --> E([END])
```

## 任务审批流程图（week06 Human-in-the-loop）

```mermaid
flowchart TD
    S([START]) --> P[plan：生成任务方案]
    P --> A[approval：interrupt 暂停，等待人工审批]
    A -- approved=True --> X[execute：执行任务]
    A -- approved=False --> R[rejected：人工拒绝]
    X --> E([END])
    R --> E
```

审批流程说明：`invoke` 首次执行停在 `interrupt()`，返回 `__interrupt__`；人工用 `Command(resume={'approved': True/False})` 在同 thread_id 上恢复——节点从头重跑，`interrupt()` 返回经 `StrictBool` 校验后的审批值，再按条件边走 execute 或 rejected。

## 手写 vs 框架对照（week04 agent-engine → week05 LangGraph）

| week04 手写 | week05 LangGraph |
| --- | --- |
| loop 主循环 | Graph 执行流程 |
| Agent 整体 | Graph（构建 + 执行整体） |
| run() 被调用 | invoke() |
| AgentState | MessagesState |
| if/else 判断 | 条件边（tools_condition / route_approval） |
| executor / Tool 分发器 | ToolNode |
| 结束判断 | END |
| append_message | add_messages Reducer |
| max_steps | recursion_limit（非等价：业务兜底 ≠ 运行时硬停） |
| （无对应物） | compile 构建期校验——框架多出的一层 |
| （无对应物） | Checkpointer / interrupt / Command —— week06 新增 |

## 测试

```bash
uv run python -m pytest -v                    # 全部：当前 11 passed
uv run python -m pytest -m "not integration"  # 日常：跳过真实 API 调用
uv run python -m pytest -m integration         # 只跑真实 DeepSeek 集成测试
```
