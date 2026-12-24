from unittest.mock import patch

import pytest
from pydantic import ValidationError

from app.schemas.reflection import ReflectionResult, NextAction
from app.agent.reflection import evaluate_research


def test_schema_create():
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=-1,
            is_sufficient=False,
            next_action=NextAction.CONTINUE
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=101,
            is_sufficient=False,
            next_action=NextAction.CONTINUE
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=50,
            is_sufficient=False,
            next_action='fasda',
        )
    result = ReflectionResult(
        score=80,
        is_sufficient=True,
        next_action=NextAction.FINISH
    )
    assert result.missing_information == []
    assert result.issues == []
    assert result.suggestions == []
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=50,
            is_sufficient=False,
            next_action=NextAction.FINISH,
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=50,
            is_sufficient=True,
            next_action=NextAction.FINISH,
        )

    with pytest.raises(ValidationError):
        ReflectionResult(
            score=50,
            is_sufficient=False,
            next_action=NextAction.CONTINUE,
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=50,
            is_sufficient=True,
            next_action=NextAction.CONTINUE,
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=80,
            is_sufficient=True,
            missing_information=['2e1'],
            next_action=NextAction.FINISH,
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=60,
            is_sufficient=True,
            next_action=NextAction.RETRY,
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=80,
            is_sufficient=False,
            next_action=NextAction.RETRY,
        )
    assert ReflectionResult(
        score=60,
        is_sufficient=False,
        next_action=NextAction.RETRY,
    )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=60,
            is_sufficient=True,
            next_action=NextAction.REPLAN,
        )
    with pytest.raises(ValidationError):
        ReflectionResult(
            score=80,
            is_sufficient=False,
            next_action=NextAction.REPLAN,
        )
    assert ReflectionResult(
        score=60,
        is_sufficient=False,
        next_action=NextAction.REPLAN,
    )


def test_agent_reflection():
    with patch("app.agent.reflection.reflection_llm") as MockLLm:
        fake = ReflectionResult(score=60, is_sufficient=False,
                                issues=["覆盖不足"], next_action=NextAction.CONTINUE)
        MockLLm.invoke.return_value = fake
        result = evaluate_research("q", "some answer")
        assert result is fake
        MockLLm.invoke.assert_called_once()
        messages = MockLLm.invoke.call_args.args[0]
        assert messages[0][0] == "system" and messages[1][0] == "human"
        system_text, human_text = messages[0][1], messages[1][1]
        assert "rubric" in system_text or "评分" in system_text
        assert "q" in human_text and "<answer_to_evaluate>" in human_text
        assert "</answer_to_evaluate>" in human_text and "some answer" in human_text
        with pytest.raises(ValueError):
            evaluate_research("", "some answer")
        with pytest.raises(ValueError):
            evaluate_research("q", "")
        with pytest.raises(ValueError):
            evaluate_research("q", "   ")
