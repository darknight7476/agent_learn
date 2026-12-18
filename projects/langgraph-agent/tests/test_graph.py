from src.langgraph_agent.graph import build_graph


def test_graph():
    agent = build_graph()
    assert agent.invoke is not None
    result = agent.get_graph().nodes
    assert result.get('__start__') is not None
    assert result.get('__end__') is not None
    assert result.get('chatbot') is not None
    assert result.get('tools') is not None
