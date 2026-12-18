# 源码阅读：LangGraph StateGraph（langgraph 1.3.4）

文件：`.venv/Lib/site-packages/langgraph/graph/state.py`（1996 行）

方法：搜索符号 → 看签名 → 看 docstring → 追关键调用 → 回到自己的实验验证。

## 阅读锚点

| 符号 | 行号 | 说明 |
| --- | --- | --- |
| class StateGraph | L135 | 构建器类 |
| __init__ | L220 | 接收 TypedDict → _add_schema（L272→L347）把每个字段变成 channel |
| add_node | L380-594 是 @overload，实现在 L671 | coerce_to_runnable 包装，重名校验 L807 |
| add_edge | L932 | 校验 + 存入 self.edges |
| compile | L1181 | 产出 CompiledStateGraph |
| class CompiledStateGraph | L1417 | 可执行对象，attach_node/attach_edge 是内部搬运工 |

## 五问

### 1. StateGraph 是什么

构建器。持有 `self.nodes = {}`（L256）、`self.edges = set()`（L257）；`__init__` 把 TypedDict 传给 `_add_schema`（L272→L347），每个字段变成一个 channel（存值容器 + 合并规则，默认 last_value）。

### 2. StateGraph 和 CompiledStateGraph 的区别

**最初的理解反了 ❌**（以为 CompiledStateGraph 也能加节点加边），读源码修正：

- CompiledStateGraph 实现 Runnable 接口（docstring L1195：can be invoked, streamed, batched），能跑不能改结构；
- attach_node（L1457）/ attach_edge（L1568）是 compile() 内部搬运工，把构建期的 nodes/edges 规格搬进可执行对象，不是公开 API；
- 反证：add_edge L949 `if self.compiled: logger.warning(...)` ——框架原话：编译后加边 **will not be reflected in the compiled graph**。

一句话：**StateGraph 是图纸，CompiledStateGraph 是竣工建筑。**

### 3. add_node 做了什么

实现在 L671（前面 380-594 是 @overload 类型标注）；用 coerce_to_runnable 把函数包成 Runnable；重名校验 L807 `if node in self.nodes: raise ValueError("Node already present")`；存入 self.nodes。

### 4. add_edge 做了什么

L932。校验：L957 END 不能作起点、L959 START 不能作终点、L977 节点必须先 add_node；存储 `self.edges.add((start_key, end_key))`——元组的**集合**，天然去重。

### 5. 为什么必须 compile

- 两层校验：构建期即时校验（add_node/add_edge 里的 if）+ 编译期结构校验（attach 阶段 L1664 起还在查节点存在性）；
- 产出实现 Runnable 接口的可执行对象（invoke/stream/batched）；
- checkpointer 等 runtime 能力只在 compile 传参（L1183，第 6 周内容）。

## 数据流一句话

TypedDict → channels（构建期）→ nodes + edges(set) → compile → CompiledStateGraph（执行期）→ invoke 按 channel 合并规则合并节点增量。

## 明确不读的部分

retry_policy / cache_policy / error_handler / timeout（1.3 新增工程特性）、_serde、coerce_to_runnable 内部、Pregel 执行引擎。

---

## 二、ToolNode 与 tools_condition（langgraph-prebuilt 1.1.3）

位置：`.venv/Lib/site-packages/langgraph/prebuilt/tool_node.py`

- __init__：工具以 `_tools_by_name` 字典注册（按名 O(1) 查找）
- _func：解析每条 tool_call（名字/参数），_run_one 执行，结果包成 ToolMessage（带 tool_call_id，与 AIMessage 里的 id 对应）
- tools_condition：读 state 最后一条 AIMessage，有 tool_calls 返回 "tools"，否则 "__end__"——等价于自己手写的 route 函数
- 结论：模型决定调不调，ToolNode 负责执行；分工边界在 tool_calls 生成处
