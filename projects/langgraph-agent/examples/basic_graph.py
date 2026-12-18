import operator
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from typing_extensions import Annotated


# 定义 State(TypedDict)，一个 message: str 字段
class State(TypedDict):
    message: str
    count: int
    logs: Annotated[list[str], operator.add]


# 两个节点函数 node_a / node_b
# 签名:接收 state,返回 {"message": ...}
def node_a(state: State):
    return {"message":
                state['message'] + '->node_a',
            'count': state['count'] + 1,
            'logs': ["a 执行"]
            }


def node_b(state: State):
    return {"message":
                state['message'] + '->node_b',
            'count': state['count'] + 1,
            'logs': ["b 执行"]
            }


def node_c(state: State):
    return {"message":
                state['message'] + '->node_c',
            'count': state['count'] + 1,
            'logs': ["c 执行"]
            }


# 创建 StateGraph,注册两个节点
agent_build = StateGraph(State)
# 连边:START -> node_a -> node_b -> END
agent_build.add_node('node_a', node_a)
agent_build.add_node('node_b', node_b)
agent_build.add_node('node_c', node_c)
agent_build.add_edge(START, 'node_a')
agent_build.add_edge('node_a', 'node_b')
agent_build.add_edge('node_b', 'node_c')
agent_build.add_edge('node_c', END)
# compile() 拿到可执行图,invoke({"message": "START"}),print 结果
agent = agent_build.compile()
messages = agent.invoke({"message": "START", 'count': 0})
print(messages)
print(agent.get_graph().draw_mermaid())
