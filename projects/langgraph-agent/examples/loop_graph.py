from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    count: int
    max_count: int
    status: bool

def check_node(state:dict):
    return {
        'count': state['count'],
        'status': False
    }

def process_node(state:dict):
    return {
        'count': state['count'] + 1,
        'status': True
    }

def route(state:dict):
    if state['count'] < state['max_count']:
        return 'fail'
    else:
        return 'pass'

agent_builder = StateGraph(State)
agent_builder.add_node('check_node',check_node)
agent_builder.add_node('process_node',process_node)
agent_builder.add_edge(START, 'check_node')
agent_builder.add_edge('check_node', 'process_node')
agent_builder.add_conditional_edges('process_node',
                                    route,
                                    {
                                        'pass': END,
                                        'fail':'check_node',
                                    })

agent_builder.add_edge('process_node', END)
agent = agent_builder.compile()
print(agent.invoke({'count': 0, 'max_count': 3},{"recursion_limit": 50}))