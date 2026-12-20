from langchain_core.utils.uuid import uuid7
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.state import State
from langgraph.graph import START, StateGraph, END


def node_a(state: State):
    return {
        'messages': ['A']
    }

def test_multi_thread_isolation():
    # 自建两节点确定性小图（a: messages + ["A"]），compile(checkpointer=InMemorySaver())
    graph = (
        StateGraph(State)
        .add_node('node_a', node_a)
        .add_edge(START, 'node_a')
        .add_edge('node_a', END)
        .compile(checkpointer=InMemorySaver())
    )

    # thread_a / thread_b 各 invoke 一次（消息里写明身份）
    config_a = {"configurable": {"thread_id": str(uuid7())}}
    config_b = {"configurable": {"thread_id": str(uuid7())}}
    result_a = graph.invoke({"messages": ['我是小a'],'user_id': 'a'}, config_a)
    graph.invoke({"messages": ['我是小b'],'user_id': 'b'}, config_b)
    # get_state(config_a) 的 messages 里有 B 的内容吗？断言隔离
    assert result_a['user_id'] == 'a'
    assert len(result_a['messages']) == 2
    assert all(messages.content != '我是小b' for messages in graph.get_state(config_a).values['messages'])
    # 同一 thread_a 再 invoke 一次（只传新消息），断言历史累积（旧消息还在）
    result_a_2 = graph.invoke({"messages": ['你好']}, config_a)
    assert len(result_a_2['messages']) == 4
    # 断言 user_id 在两次 invoke 间被保留（覆盖合并的行为证据）
    assert graph.get_state(config_a).values['user_id'] == 'a'
    graph.invoke({"messages": ['你好'],'user_id': 'b'}, config_a)
    assert graph.get_state(config_a).values['user_id'] == 'b'

def test_checkpoint_resumes_by_thread_id():
    # thread_c invoke 到一半……本测试先写断言框架，
    # 真正的"暂停恢复"要等 Day 4 的 interrupt——今天只验证：
    # 同一 thread_id 两次 invoke 后，第二帧的输入快照 + 结果帧都存在
    # （用 get_state_history 数帧数，断言 >= 4）
    graph = (
        StateGraph(State)
        .add_node('node_a', node_a)
        .add_edge(START, 'node_a')
        .add_edge('node_a', END)
        .compile(checkpointer=InMemorySaver())
    )

    config_a = {"configurable": {"thread_id": str(uuid7())}}
    graph.invoke({"messages": ['我是小a'],'user_id': 'a'}, config_a)
    graph.invoke({"messages": ['你好']}, config_a)
    count = 0
    for s in graph.get_state_history(config_a):
        count = len(s.values['messages'])
        break
    assert count == 4
    assert sum(1 for _ in graph.get_state_history(config_a)) >= 4