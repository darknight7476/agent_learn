import pytest
from langchain_core.messages import HumanMessage

from src.langgraph_agent.graph import build_graph


@pytest.mark.integration
def test_messages():
    agent = build_graph()
    response = agent.invoke({"messages": [HumanMessage("123+456")]})
    print(response)
    assert '579' in response['messages'][-1].content
