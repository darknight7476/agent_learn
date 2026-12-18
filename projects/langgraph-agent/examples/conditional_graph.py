from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


# State = TypedDict，含 score: int、result: str
class State(TypedDict):
    score: int
    result: str


# check_node —— 不改 score，只透传
def check_node(state: dict):
    return {
        'score': state['score']
    }


# success_node / fail_node —— 各写不同的 result
def success_node(state: dict):
    return {
        'result': '过关',
    }


def fail_node(state: dict):
    return {
        'result': '失败',
    }


# route(state) 返回字符串，mapping 把字符串映射到目标节点
def route(state: dict):
    if state['score'] > 60:
        return 'pass'
    else:
        return 'fail'


agent_builder = StateGraph(State)
agent_builder.add_node('check_node', check_node)
agent_builder.add_node('success_node', success_node)
agent_builder.add_node('fail_node', fail_node)
agent_builder.add_edge(START, 'check_node')
agent_builder.add_conditional_edges('check_node',
                                    route,
                                    {
                                        'pass': 'success_node',
                                        'fail': 'fail_node'
                                    })
agent_builder.add_edge('success_node', END)
agent_builder.add_edge('fail_node', END)
agent = agent_builder.compile()
# invoke 两次：score=85 和 score=40，验证两条分支都通
message = agent.invoke({'score': 40})
print(message)
message = agent.invoke({'score': 85})
print(message)