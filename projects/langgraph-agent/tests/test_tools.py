from src.langgraph_agent.tools import calculator, str_count


def test_tool():
    assert calculator.func(2, 3) == 5
    assert str_count.func("aab") == {"a": 2, "b": 1}
    assert calculator.name is not None
    assert str_count.name is not None
    assert calculator.schema is not None
    assert str_count.schema is not None
