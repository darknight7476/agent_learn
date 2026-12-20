import pytest
from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import ValidationError

from app.agent.graph import build_task_graph


def test_task_ex():
    agent = build_task_graph(InMemorySaver())
    config = {"configurable": {"thread_id": '3'}}
    agent.invoke(
        {
            "user_id": "user_001",
            "task": "生成项目分析报告",
            "plan": "",
            "approved": None,
            "task_status": "pending",
            "task_result": "",
        },
        config=config,
    )
    result = agent.invoke(
        Command(
            resume={
                'approved': True
            }
        ),
        config
    )
    assert result['task_status'] == 'completed'


def test_task_re():
    agent = build_task_graph(InMemorySaver())
    config = {"configurable": {"thread_id": '4'}}
    agent.invoke(
        {
            "user_id": "user_001",
            "task": "生成项目分析报告",
            "plan": "",
            "approved": None,
            "task_status": "pending",
            "task_result": "",
        },
        config=config,
    )
    result = agent.invoke(
        Command(
            resume={
                'approved': False
            }
        ),
        config
    )
    assert result['task_status'] == 'rejected'


def test_task_input():
    agent = build_task_graph(InMemorySaver())
    config = {"configurable": {"thread_id": '4'}}
    result = agent.invoke(
        {
            "user_id": "user_001",
            "task": "生成项目分析报告",
            "plan": "",
            "approved": None,
            "task_status": "pending",
            "task_result": "",
        },
        config=config,
    )
    assert result['__interrupt__'] is not None
    with pytest.raises(ValidationError):
        agent.invoke(
            Command(
                resume={
                    'approved': 'false'
                }
            ),
            config
        )
    assert agent.get_state(config).values['approved'] is None
    result = agent.invoke(
        Command(
            resume={
                'approved': True
            }
        ),
        config
    )

    assert result['task_status'] == 'completed'
    result = agent.invoke(
        Command(
            resume={
                'approved': False
            }
        ),
        config
    )
    assert result['task_status'] == 'completed'


def test_interrupt_thread():
    agent = build_task_graph(InMemorySaver())
    cfg1 = {"configurable": {"thread_id": '1'}}
    cfg2 = {"configurable": {"thread_id": '2'}}
    result =agent.invoke({
            "user_id": "user_001",
            "task": "生成项目分析报告",
            "plan": "",
            "approved": None,
            "task_status": "pending",
            "task_result": "",
        },
        cfg1)

    # 尝试用不存在的 thread '2' 恢复（可能抛 KeyError，也可能不抛——都行）
    try:
        result = agent.invoke(
            Command(
                resume={
                    'approved': False
                }
            ),
            cfg2
        )
    except Exception:
        pass
    # 断言原 thread 1 状态完全没变：
    assert agent.get_state(cfg1).values['task_status'] == 'waiting_approval'
    assert agent.get_state(cfg1).values['approved'] is None
    assert len(agent.get_state(cfg1).interrupts) == 1

    # 断言 thread 2 没有被恢复成 completed：
    assert agent.get_state(cfg2).values.get('task_status') != 'completed'

    # 最后原 thread 1 仍能正常恢复 —— 证明前面的错操作没有破坏它
    agent.invoke(Command(resume={'approved': True}), cfg1)
    assert agent.get_state(cfg1).values['task_status'] == 'completed'
