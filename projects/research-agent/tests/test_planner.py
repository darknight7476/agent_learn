import pytest

from app.agent.planner import create_plan
from app.schemas.plan import ResearchPlan


def test_create_plan():
    with pytest.raises(ValueError):
        create_plan('')
    with pytest.raises(ValueError):
        create_plan(' ')


@pytest.mark.integration
def test_llm_create_plan():
    result = create_plan("Agent和RAG如何结合")
    assert isinstance(result, ResearchPlan)
    assert 3 <= len(result.tasks) <= 8
    for t in result.tasks:
        assert t.expected_output.strip()
    simple_result = create_plan("什么是 Agent Memory")
    assert len(simple_result.tasks) <= 3
    hard_result = create_plan("主流Agent技术有哪些，它们分别如何和RAG结合")
    assert len(hard_result.tasks) >= 4
