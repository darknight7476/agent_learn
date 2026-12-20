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
    with pytest.raises(ValidationError) as exc_info:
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
