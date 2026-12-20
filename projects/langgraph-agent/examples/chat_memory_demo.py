from langchain_core.messages import HumanMessage
from app.agent.graph import build_graph
from langgraph.checkpoint.memory import InMemorySaver


agent = build_graph(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": '1'}}
response = agent.invoke({"messages": [HumanMessage("我是小明")]}, config)
response = agent.invoke({"messages": [HumanMessage("我是谁")]}, config)
print(response)
