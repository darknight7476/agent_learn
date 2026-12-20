from langgraph.graph import START, StateGraph,END
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.nodes import chatbot, plan_node, approval_node, rejected_node, execute_node
from app.agent.state import State
from app.agent.tools import tools


def build_graph(checkpointer=None):
    builder = StateGraph(State)
    builder.add_node('chatbot', chatbot)
    builder.add_node('tools', ToolNode(tools))
    builder.add_edge(START, 'chatbot')
    builder.add_conditional_edges('chatbot',
                                  tools_condition)
    builder.add_edge('tools', 'chatbot')
    return builder.compile(checkpointer=checkpointer)


def route_approval(state):
    if state['approved']:
        return 'pass'
    return 'fail'


def build_task_graph(checkpointer=None):
    builder = StateGraph(State)
    builder.add_node('plan',plan_node)
    builder.add_node('approval',approval_node)
    builder.add_node('execute',execute_node)
    builder.add_node('rejected',rejected_node)
    builder.add_edge(START, 'plan')
    builder.add_edge('plan',  'approval')
    builder.add_conditional_edges('approval',
                                  route_approval,
                                  {
                                      "pass":"execute",
                                      "fail":"rejected",
                                  })
    builder.add_edge('execute', END)
    builder.add_edge('rejected', END)
    return builder.compile(checkpointer=checkpointer)
