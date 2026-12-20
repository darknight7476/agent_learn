import pytest
from langchain_core.utils.uuid import uuid7
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.graph import build_task_graph
from app.agent.state import State
from langgraph.graph import START, StateGraph, END

from app.agent.task_service import TaskService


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
    result_a = graph.invoke({"messages": ['我是小a'], 'user_id': 'a'}, config_a)
    graph.invoke({"messages": ['我是小b'], 'user_id': 'b'}, config_b)
    # get_state(config_a) 的 messages 里有 B 的内容吗？断言隔离
    assert result_a['user_id'] == 'a'
    assert len(result_a['messages']) == 2
    assert all(messages.content != '我是小b' for messages in graph.get_state(config_a).values['messages'])
    # 同一 thread_a 再 invoke 一次（只传新消息），断言历史累积（旧消息还在）
    result_a_2 = graph.invoke({"messages": ['你好']}, config_a)
    assert len(result_a_2['messages']) == 4
    # 断言 user_id 在两次 invoke 间被保留（覆盖合并的行为证据）
    assert graph.get_state(config_a).values['user_id'] == 'a'
    graph.invoke({"messages": ['你好'], 'user_id': 'b'}, config_a)
    assert graph.get_state(config_a).values['user_id'] == 'b'


def test_multi_user_task_service():
    config_a = {"configurable": {"thread_id": '1'}}
    config_b = {"configurable": {"thread_id": '2'}}
    graph = build_task_graph(checkpointer=InMemorySaver())
    taskservice = TaskService(graph)
    taskservice.create_task('1', '写报告', '1')
    taskservice.create_task('2', '写作文', '2')
    result_a = taskservice.get_task('1', '1')
    assert result_a.values['task'] == '写报告'
    result_b = taskservice.get_task('2', '2')
    assert result_b.values['task'] == '写作文'
    with pytest.raises(PermissionError) as exp:
        taskservice.get_task('1', '2')
    assert '非对应用户' in str(exp.value)
    with pytest.raises(PermissionError):
        taskservice.decide('1', '2', True)
    assert graph.get_state(config=config_b).values['approved'] is None
    taskservice.decide('1', '1', True)
    assert graph.get_state(config=config_a).values['task_status'] == 'completed'
    taskservice.decide('2', '2', False)
    assert graph.get_state(config=config_b).values['task_status'] == 'rejected'


def test_checkpoint_resumes_by_thread_id():
    graph = (
        StateGraph(State)
        .add_node('node_a', node_a)
        .add_edge(START, 'node_a')
        .add_edge('node_a', END)
        .compile(checkpointer=InMemorySaver())
    )
    config = {"configurable": {"thread_id": str(uuid7())}}
    graph.invoke({"messages": ['我是小a'], 'user_id': 'a'}, config)
    graph.invoke({"messages": ['你好']}, config)
    assert sum(1 for _ in graph.get_state_history(config)) >= 4
