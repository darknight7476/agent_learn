from app.core.config import llm
from app.agent.state import State
from app.agent.tools import tools


def chatbot(state: State):
    llm_with_tools = llm.bind_tools(tools)
    response = llm_with_tools.invoke(state["messages"])

    return {"messages": [response]}
