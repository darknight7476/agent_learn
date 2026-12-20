from langgraph.graph import START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.nodes import chatbot
from app.agent.state import State
from app.agent.tools import tools


def build_graph(checkpointer=None):
    builder = StateGraph(State)
    builder.add_node('chatbot',chatbot)
    builder.add_node('tools',ToolNode(tools))
    builder.add_edge(START, 'chatbot')
    builder.add_conditional_edges('chatbot',
                                  tools_condition)
    builder.add_edge('tools', 'chatbot')
    return builder.compile(checkpointer=checkpointer)
