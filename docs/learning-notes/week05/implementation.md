# 自己实现的功能和代码

## Day 1-3：基础实验（examples/basic_graph.py）

- [basic_graph.py](../../../projects/langgraph-agent/examples/basic_graph.py)：全部基础实验合在一个脚本里

实验清单：

1. 两节点串行（START→A→B，字符串拼接）
2. 三节点链（验证 State 沿边逐节点传递、每个节点读到上游最新值）
3. count 自增（验证部分更新：节点只返回自己改的字段）
4. logs 裸列表（撞出默认合并 = 后写覆盖，只剩 ['c 执行']）
5. logs + Reducer：`Annotated[list[str], add]`（节点代码不变，结果变追加 ['a 执行','b 执行','c 执行']）

## Day 6：week04 手写 Agent 的 LangGraph 重构（src/langgraph_agent）

- config.py：load_dotenv + ChatOpenAI(DeepSeek)，值全走 os.getenv
- tools.py：@tool calculator + @tool str_count，双工具
- state.py：State(MessagesState) 子类——先判断「暂不需要额外字段」再做决定
- nodes.py：chatbot 节点；bind_tools 放函数内（避免 import 侧效应，代价是每轮重建绑定）
- graph.py：build_graph() 封装；START→chatbot→tools_condition→tools→chatbot 回边
- tests：路由（tools_condition 直测，不烧 API）/ 图结构 / 工具单元测试；集成测试带 integration 标记

手写↔框架对照表：

| week04 手写 | week05 LangGraph |
| --- | --- |
| loop 主循环 | Graph 执行流程 |
| run() 被调用 | invoke() |
| AgentState | MessagesState |
| if/else 判断 | 条件边（tools_condition） |
| Tool 分发器 | ToolNode |
| 结束判断 | END |
| append_message | add_messages Reducer |
| max_steps | recursion_limit（非等价：业务兜底 ≠ 运行时硬停） |
| （无对应物） | compile 构建期校验——框架多出的一层 |

## Day 6 晚：手动实验与考核收尾

- 多轮对话：第二问「我是谁」答对小明——机制是手动把第一轮 `result['messages']` + 新 HumanMessage 整体传入（invoke 无记忆）
- 工具参数异常：语义不匹配请求被模型拒绝（未编造调用），但幻觉了工具语义（见 problems.md #5）
- API 异常：实测死在 pydantic 配置校验层（model=None / api_key=int），未达 401（见 problems.md #4）
- README 十节已补齐（含 mermaid 流程图与 9 行对照表）
