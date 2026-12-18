# 理论知识

## Day 1：Graph、Node、Edge、State

**LangGraph 的核心动作：把执行流程从藏在控制流里的隐式逻辑，提升为显式的图数据结构**

### 为什么手写 Agent 需要图

week04 的 `AgentLoop.run()`里，流程藏在 for 循环 + `if message.tool_calls` + try/except 里，拓扑固定为 LLM↔工具单向循环。要加分支、重试、路由只能往里塞 if/else，流程和数据搅在一起。

LangGraph：节点管计算、边声明下一步去哪、State 管数据，流程在构建期就声明好——可校验、可视化、可换拓扑不改节点。

### 四概念与 week04 手写实现的对应

| LangGraph | week04 手写对应物 |
| --- | --- |
| Graph | `AgentLoop.run()` 的整体执行流程 |
| Node | `llm.chat(...)` / `executor.execute(...)` 各是一步 |
| 普通边 | 循环体里硬编码的执行顺序 |
| 条件边 | `if message.tool_calls:`（有→工具，没有→结束） |
| State | `AgentState`（messages / 步数 / 工具记录） |
| recursion_limit | max_steps（运行时保护 ≠ 业务层兜底，不是一回事） |

### 三个关键理解

1. **入口是 invoke 的初始 State**：第一份 question 来自 `graph.invoke({...})`，START 只是执行起点标记。
2. **节点只返回部分更新**：对应手写的 `state.append_message(...)` 增量；合并由框架做（默认覆盖）。
3. **compile() 是构建期→执行期的分界**：StateGraph 是图纸（能加节点/边，不能跑），CompiledStateGraph 是竣工建筑（能 invoke，不能改结构）。

口诀：**节点改数据，路由选道路；路由不碰 State，只回一个字。**

## Day 2-3：State 更新机制与 Reducer

### State 是 schema 不是值

State 用 TypedDict 定义字段结构（对照 week04 的 `AgentState` 类），值由 invoke 初始数据填入。框架必须知道 schema：节点返回 `{"logs": [...]}` 时，框架按字段名查这个字段的合并方式，没有 schema 部分更新无处对账。

### 默认合并 = 覆盖（last_value）

logs 实验现场：三个节点各返回一个列表，最终只剩 `['c 执行']`——后写整体覆盖先写。

### channel：合并规则的真正所在

`_add_schema` 把 TypedDict 每个字段变成一个 channel = 存值容器 + 合并规则，默认 last_value（覆盖）。

### Reducer：换掉 channel 的合并规则

```python
from typing import Annotated
from operator import add

class State(TypedDict):
    logs: Annotated[list[str], add]
```

节点代码一行不改，输出从 `['c 执行']` 变成 `['a 执行', 'b 执行', 'c 执行']`。operator.add 对列表就是 `+` 拼接。代价：带 Reducer 的字段**没有覆盖能力**，历史值永不丢弃——日志类字段正合适；误用在 count 上数字会越滚越大。

口诀：**一份 State 传到底，节点只交增量，框架管合并。**

## Day 4：条件边、循环与 ToolNode

### 条件边的本质：节点生产，路由消费

check_node 在玩具例子里可删（路由可直接挂 START），但真实 Agent 里判断依据几乎总是上一个节点生产的数据——tools_condition 读的是 chatbot 生产的 AIMessage。路由函数必须挂在节点后：没有生产，消费无从谈起。

口诀：**节点生产，路由消费；没有生产，消费无从谈起。**

### 循环与两层保险丝

| | max_count / week04 max_steps | recursion_limit |
| --- | --- | --- |
| 所在层 | 业务逻辑 | 图运行时 |
| 到上限结局 | 兜底分支，正常返回 | 抛异常，硬终止 |
| 防什么 | 模型迷失时体面收场 | 死循环吃光资源；不修 bug，只止血 |

recursion_limit 数的是 superstep 不是圈数：Agent 循环每圈 chatbot+tools 两个节点各占一个，默认 25 的预算实际只够约 12 圈。

### ToolNode / tools_condition 分工

模型决定调不调工具（生成 tool_calls），ToolNode 负责执行调用（_tools_by_name 注册、_run_one 执行、结果包成 ToolMessage）。tools_condition 就是自己手写 route 函数的官方版：读最后一条 AIMessage，有 tool_calls 返回 "tools"，否则 "__end__"。

## Day 5：DeepSeek 工具调用与 Agent 循环

### JSON 参数的两层真相

HTTP 传输层是 JSON 字符串；langchain-core 在解析层已转成 dict（args），解析失败进 invalid_tool_calls。week04 Executor 里的 json.loads + 错误信封被框架接管了。

### 实测数据（量化验收）

| 场景 | LLM 次数 | ToolNode 次数 |
| --- | --- | --- |
| 123+456 | 2 | 1 |
| 你好 | 1 | 0 |
| 100×200（模型分解成 9 次加法） | 10 | 9 |
| 先加 100+200 再乘 3 | 4 | 3 |

prompt_tokens 每轮线性上涨（301→2084）：整个 messages 每圈重发，**轮次即成本**。

### 涌现行为与权衡

只注册加法，模型用倍增分解算出 100×200=20000（答对）：Agent 能用有限工具组合出未注册能力，代价是轮次和 token 放大。决策：高频确定性操作注册成工具，长尾操作靠模型组合。

### 消息合并的落点

messages 字段的 Reducer 是 add_messages：按消息 id 追加、同 id 替换——Day 3 学的 Reducer 在真实 Agent 里的位置。

## Day 6：多轮对话的记忆真相

invoke() 本身不跨调用持久化任何状态。第二次 invoke 的「记忆」完全来自手动把第一次的 `result['messages']` 追加新 HumanMessage 后整体传入——实测「我是谁」能答对小明，靠的是 4 条完整消息重新进图。跨调用自动记忆（存哪/存成什么/用什么 key 找回）是 week06 Checkpointer + thread_id 的事。
