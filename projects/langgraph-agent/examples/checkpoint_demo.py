from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

check_id = str(0)


class State(TypedDict):
    messages: list[str]
    file_obj: object


def node_a(state: State):
    print(">>> node_a 执行了")  # 探针：重跑实验的关键
    return {"messages": state["messages"] + ["A"]}


def node_b(state: State):
    print(">>> node_b 执行了")
    return {"messages": state["messages"] + ["B"]}


def make_handle(state: State):
    return {
        "file_obj": open("README.md", encoding='utf-8'),  # ② 放一个"打开文件"的对象——提示：open("README.md", encoding="utf-8")
        "messages": state["messages"] + ["H"],
    }


builder = StateGraph(State)
builder.add_node("a", node_a)
builder.add_node("b", node_b)
builder.add_node("h", make_handle)
builder.add_edge("a", "h")
builder.add_edge("h", "b")
builder.add_edge(START, "a")
builder.add_edge("b", END)

graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "t1"}}

result = graph.invoke({"messages": ["start"]}, config)

#   get_state —— 打印 values 和 next
#   回答：拿到的等价于 git 里的什么？（最新 commit 还是 working tree？）
print()
print(graph.get_state(config).values)
print(graph.get_state(config).next)
print()

#   get_state_history —— 倒序打印每个快照的 values / next / checkpoint id
#   观察：顺序是不是"倒序时间线"？输入快照（messages 只有 ['start']）在第几帧？
for s in graph.get_state_history(config):
    # print(s)
    print(s.values)
    print(s.next)
    print(s.config['configurable']['checkpoint_id'])
    if s.next == ('b',):
        check_id = s

#   Replay —— 从历史中间某帧（node_a 刚完成那帧）取 checkpoint_id，
#   组 config = {"configurable": {"thread_id": "t1", "checkpoint_id": ...}}
#   然后 graph.invoke(None, config)
#   观察：print 探针谁响了谁没响？和 time-travel 文档说的对上没有？


graph.invoke(None, check_id.config)
#   Fork —— update_state 在同一帧上改 messages，再 invoke(None, config)
#   观察：新的历史分支里旧帧还在吗？
fork_config = graph.update_state(
    check_id.config,
    values={"topic": "chickens"}
)

fork_result = graph.invoke(None, fork_config)

for s in graph.get_state_history(config):
    # print(s)
    print(s.values)
    print(s.next)
    print(s.config['configurable']['checkpoint_id'])
    if s.next == ('b',):
        check_id = s

#   把 State 换成包含 open("README.md") 文件句柄的字段，
#   重新 invoke —— 把报错原文最后一行贴回来，一句话总结根因
