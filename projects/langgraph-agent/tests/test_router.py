from langchain_core.messages import AIMessage
from langgraph.prebuilt import tools_condition


def test_tool_router():
    input_message_tool = [AIMessage('',tool_calls=[{'name': 'calculator', 'args': {'a': 600, 'b': 300}, 'id': 'call_00_o97LMPa6iOzQXGTxULOK1683', 'type': 'tool_call'}])]
    input_message = [AIMessage('你好')]
    assert tools_condition(input_message_tool) == 'tools'
    assert tools_condition(input_message) == '__end__'



