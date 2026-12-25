from unittest.mock import MagicMock, patch

import app.agent.graph as graph_module
from app.schemas.plan import ResearchPlan, ResearchTask, TaskStatus
from app.schemas.reflection import ReflectionResult, NextAction


def make_plan(goal='回答用户问题', task_id='t1', description='查资料'):
    return ResearchPlan(
        goal=goal,
        tasks=[ResearchTask(task_id=task_id, description=description, expected_output='摘要')],
    )


def test_happy_path():
    plan = make_plan()
    finish = ReflectionResult(score=85, is_sufficient=True, next_action=NextAction.FINISH)

    with (
        patch.object(graph_module, 'create_plan', return_value=plan) as mock_plan,
        patch.object(graph_module, 'search_web',
                     return_value=[{'title': 'A', 'url': 'https://a.test', 'content': 'c'}]) as mock_search,
        patch.object(graph_module, 'extract_webpage', return_value='正文') as mock_extract,
        patch.object(graph_module, 'summarize_document', return_value='摘要') as mock_summarize,
        patch.object(graph_module, 'synthesize', return_value='草稿') as mock_synthesize,
        patch.object(graph_module, 'evaluate_research', return_value=finish) as mock_eval,
    ):
        out = graph_module.build_graph().invoke({'question': '什么是 LangGraph'})

    assert out['status'] == 'completed'
    assert '草稿' in out['report']
    assert out['plan'].tasks[0].status == TaskStatus.COMPLETED
    assert out['task_results']['t1']['summary'] == '摘要'
    assert 'https://a.test' in out['sources']
    mock_search.assert_called_once()
    mock_extract.assert_called_once()
    mock_eval.assert_called_once()
    mock_synthesize.assert_called_once()


def test_retry():
    plan = make_plan()
    finish = ReflectionResult(score=85, is_sufficient=True, next_action=NextAction.FINISH)
    retry = ReflectionResult(score=70, is_sufficient=False, missing_information=['asda'], next_action=NextAction.RETRY)

    with (
        patch.object(graph_module, 'create_plan', return_value=plan),
        patch.object(graph_module, 'search_web',
                     side_effect=[[], [{'title': 'A', 'url': 'https://a.test', 'content': 'c'}]]) as mock_search,
        patch.object(graph_module, 'extract_webpage', return_value='正文'),
        patch.object(graph_module, 'summarize_document', return_value='摘要'),
        patch.object(graph_module, 'synthesize', return_value='草稿'),
        patch.object(graph_module, 'evaluate_research', side_effect=[retry, finish]) as mock_eval,
    ):
        out = graph_module.build_graph().invoke({'question': '什么是 LangGraph'})

    assert out['retry_count'] == 1
    assert mock_search.call_count == 2
    assert out['status'] == 'completed'


def test_replan():
    plan = make_plan()
    new_plan = make_plan(goal='修订后的计划', task_id='t2', description='补充调研')
    finish = ReflectionResult(score=85, is_sufficient=True, next_action=NextAction.FINISH)
    replan = ReflectionResult(score=70, is_sufficient=False, missing_information=['缺少对比'], next_action=NextAction.REPLAN)
    fake_planner_llm = MagicMock()
    fake_planner_llm.invoke.return_value = new_plan

    with (
        patch.object(graph_module, 'create_plan', return_value=plan),
        patch.object(graph_module, 'search_web',
                     return_value=[{'title': 'A', 'url': 'https://a.test', 'content': 'c'}]),
        patch.object(graph_module, 'extract_webpage', return_value='正文'),
        patch.object(graph_module, 'summarize_document', return_value='摘要'),
        patch.object(graph_module, 'synthesize', return_value='草稿'),
        patch.object(graph_module, 'evaluate_research', side_effect=[replan, finish]),
        patch.object(graph_module, 'planner_llm', fake_planner_llm),
    ):
        out = graph_module.build_graph().invoke({'question': '什么是 LangGraph'})

    assert out['replan_count'] == 1
    assert out['status'] == 'completed'
    assert out['plan'].goal == '修订后的计划'
    assert [t.task_id for t in out['plan'].tasks] == ['t2']
    assert fake_planner_llm.invoke.call_count == 1
    assert 't1' not in out['task_results']


def test_empty_plan():
    empty_plan = ResearchPlan(goal='无计划', tasks=[])

    with (
        patch.object(graph_module, 'create_plan', return_value=empty_plan),
        patch.object(graph_module, 'search_web') as mock_search,
        patch.object(graph_module, 'synthesize') as mock_synthesize,
        patch.object(graph_module, 'evaluate_research') as mock_eval,
    ):
        out = graph_module.build_graph().invoke({'question': '空计划测试'})

    assert out['status'] == 'blocked'
    assert '（无草稿）' in out['report']
    mock_search.assert_not_called()
    mock_synthesize.assert_not_called()
    mock_eval.assert_not_called()


def test_retry_limit():
    plan = make_plan()
    retry = ReflectionResult(score=70, is_sufficient=False, issues=['工具失败'], next_action=NextAction.RETRY)

    with (
        patch.object(graph_module, 'create_plan', return_value=plan),
        patch.object(graph_module, 'search_web', return_value=[]) as mock_search,
        patch.object(graph_module, 'extract_webpage', return_value=None),
        patch.object(graph_module, 'summarize_document', return_value='摘要'),
        patch.object(graph_module, 'synthesize', return_value='草稿'),
        patch.object(graph_module, 'evaluate_research', return_value=retry),
    ):
        out = graph_module.build_graph().invoke({'question': '重试上限测试'})

    assert out['retry_count'] == 3
    assert mock_search.call_count == 3
    assert out['status'] == 'partial'


def test_replan_limit():
    plan = make_plan()
    replan = ReflectionResult(score=70, is_sufficient=False, missing_information=['缺少资料'], next_action=NextAction.REPLAN)
    fake_planner_llm = MagicMock()
    fake_planner_llm.invoke.return_value = make_plan()

    with (
        patch.object(graph_module, 'create_plan', return_value=plan),
        patch.object(graph_module, 'search_web',
                     return_value=[{'title': 'A', 'url': 'https://a.test', 'content': 'c'}]),
        patch.object(graph_module, 'extract_webpage', return_value='正文'),
        patch.object(graph_module, 'summarize_document', return_value='摘要'),
        patch.object(graph_module, 'synthesize', return_value='草稿'),
        patch.object(graph_module, 'evaluate_research', return_value=replan),
        patch.object(graph_module, 'planner_llm', fake_planner_llm),
    ):
        out = graph_module.build_graph().invoke({'question': '重规划上限测试'})

    assert out['replan_count'] == 4
    assert fake_planner_llm.invoke.call_count == 3
    assert out['status'] == 'partial'
