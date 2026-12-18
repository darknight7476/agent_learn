from src.langgraph_agent.config import llm
from src.langgraph_agent.state import State
from src.langgraph_agent.tools import tools


def chatbot(state: State):
    llm_with_tools = llm.bind_tools(tools)
    response = llm_with_tools.invoke(state["messages"])

    return {"messages": [response]}
