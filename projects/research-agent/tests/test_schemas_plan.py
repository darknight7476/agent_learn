import pytest
from pydantic import ValidationError

from app.schemas.plan import ResearchPlan, ResearchTask, TaskStatus


def test_status():
    with pytest.raises(ValidationError):
        ResearchTask(
            task_id='1',
            description='hi',
            expected_output='hello',
            dependencies=['0'],
            status='你好'
        )


def test_task_id():
    task_1 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
    )
    task_2 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
    )
    with pytest.raises(ValidationError):
        ResearchPlan(
            goal='结束',
            tasks=[task_1, task_2]
        )


def test_dependencies():
    task_1 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
    )
    task_2 = ResearchTask(
        task_id='2',
        description='hi',
        expected_output='hello',
        dependencies=['99'],
    )
    with pytest.raises(ValidationError):
        ResearchPlan(
            goal='结束',
            tasks=[task_1, task_2]
        )


def test_task_id_dependencies():
    task_1 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
        dependencies=['1'],
    )
    with pytest.raises(ValidationError):
        ResearchPlan(
            goal='结束',
            tasks=[task_1]
        )


def test_dependencies_status():
    task_1 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
    )
    assert task_1.status == TaskStatus.PENDING
    assert task_1.dependencies == []


def test_cycle():
    task_1 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
        dependencies=['2'],
    )
    task_2 = ResearchTask(
        task_id='2',
        description='hi',
        expected_output='hello',
        dependencies=['1'],
    )
    with pytest.raises(ValidationError):
        ResearchPlan(
            goal='结束',
            tasks=[task_1, task_2]
        )


def test_no_cycle():
    task_1 = ResearchTask(
        task_id='1',
        description='hi',
        expected_output='hello',
        dependencies=[],
    )
    task_2 = ResearchTask(
        task_id='2',
        description='hi',
        expected_output='hello',
        dependencies=['1'],
    )
    assert ResearchPlan(
            goal='结束',
            tasks=[task_1, task_2]
        )
