# 源码阅读：LangGraph 最小图与 State / Channel（langgraph 1.3.6）

文件：`.venv/Lib/site-packages/langgraph/` 下的 `graph/state.py`、`types.py`、`channels/last_value.py`、`errors.py`。

方法：先搜符号 → 看签名 → 看 docstring → 在本地安装的包里读（版本 1.3.6，不看 GitHub 最新版）；再用最小图实验对照行为。

## 阅读锚点

| 符号 | 位置 | 说明 |
| --- | --- | --- |
| `StateGraph.add_node` | `graph/state.py` L671 | 注册节点；参数含 `defer`、`cache_policy`、`retry_policy`、`error_handler`、`timeout` 等 |
| `StateGraph.add_edge` | `graph/state.py` L932 | 固定边（本图用 `START → planner`） |
| `StateGraph.add_conditional_edges` | `graph/state.py` L986 | 条件路由，接 `route` / `route_ex` 路由函数 |
| `StateGraph.compile` | `graph/state.py` L1181 | 编译图；`cache=` 接受 `BaseCache` 实例（不是 `cache_policy`） |
| `Command` | `types.py` L905 | 节点内返回的控制指令：`graph` / `update` / `resume` / `goto` / `PARENT` |
| `Overwrite` | `types.py` L1124 | 显式覆盖某 channel 值的包装类型（绕过 reducer） |
| `InvalidUpdateError` | `errors.py` L92 | 通道并发冲突时抛出的异常 |
| `LastValue` 冲突抛错 | `channels/last_value.py` L62 | 同一 channel 在一个 super-step 内被写多次且无 reducer 时抛 `InvalidUpdateError` |

## 最小图实验（对应 `tests/test_research_graph.py`）

- 状态：`question: str`、`plan: list[str]`、`result: Annotated[list[str], add]`、`plan_id: int`；
- 节点：`planner` 返回固定计划并重置 `plan_id=0`；`executor` 每次追加一条 `result` 并 `plan_id += 1`；
- 路由：`planner` 后 `route_ex` 判断 plan 为空直接 `END`；`executor` 后 `route` 判断 `plan_id >= len(plan)` 走 `done → END`，否则 `more → executor` 自循环；
- 结果：`test_minimal_graph` 中 `result` 长度 3、`plan` 保持 `['搜索','总结','比较']`；`test_no_plan` 断言 `route_ex(plan=[]) == END`。

## 关键结论（符号 → 行为）

1. **未声明的 key 会被静默丢弃**：只有 State（或节点 `input_schema`）里声明的字段会被保留；节点间私有状态要用节点的 `input_schema` / `output_schema`（私有通道），不是往返回 dict 里硬塞。
2. **并行写同一 channel 必须配 reducer**：`LastValue`（`last_value.py` L62）在无 reducer 时发现多次写入就抛 `InvalidUpdateError`；`result` 用 `Annotated[list[str], add]` 才能累加。
3. **`compile(cache=...)` 不是 `cache_policy`**：缓存策略挂在 `add_node(..., cache_policy=...)`，compile 的 `cache` 要传 `BaseCache` 实例。
4. **`Command(goto=...)` 和静态边会同时生效**：返回 `Command` 跳转的同时，如果节点上也连着静态边，会并发触发两个方向；控制流不要既写静态边又用 `Command` 跳同一处。
5. **`add_node` 的可选参数**：除函数外还有 `defer`、`cache_policy`、`retry_policy`、`error_handler`、`timeout`；`add_edge` 没有这些参数。

## 数据流一句话

`graph.invoke(输入)` → super-step 内节点返回局部更新 dict → reducer 合并进 State channel → 条件边路由到下一个节点 → 到达 `END` 返回最终 State。

## Day 6 对照（落地 `app/agent/graph.py`）

- `StateGraph(ResearchState)` + `add_node(...)` 注册 6 个节点；`START → planner`；`add_conditional_edges('planner', route_after_planner)` 返回 `'reporter'` / `'executor'`；`add_conditional_edges('reflection', route_after_reflection)` 返回 `'executor'` / `'replanner'` / `'reporter'`。
- 节点返回局部 dict（如 `{'draft': res}`）由 LangGraph 合并进 State；`ResearchState(TypedDict, total=False)` 的 key 必须在 State 中声明，return dict 中拼错的 key（曾出现 `task_result` / `source`）不会更新对应字段，且没有编译错误提醒。
- 最后必须 `.compile()` 才得到可 `invoke` 的 `CompiledStateGraph`；实际运行 `build_graph().invoke({'question': ...})` 返回最终 State，`status` / `plan` / `sources` / `report` 都在里面。
