import logging

from langgraph.graph import StateGraph, START, END

from app.agent.planner import create_plan, planner_llm
from app.agent.reflection import evaluate_research
from app.agent.state import ResearchState
from app.agent.synthesizer import synthesize
from app.config.prompts import PLANNER_PROMPT
from app.schemas.plan import TaskStatus
from app.schemas.reflection import NextAction
from app.tools.extract import extract_webpage
from app.tools.search import search_web
from app.tools.summarize import summarize_document
from app.utils.retry import can_retry, can_replan

logger = logging.getLogger(__name__)

def planner_node(state: ResearchState):
    plan = create_plan(state['question'])
    return {
        'plan': plan,
        'replan_count': 0,
        'retry_count': 0,
        'no_progress': False,
        'status': 'doing'
    }


def executor_node(state: ResearchState):
    plan = state['plan'].model_copy(deep=True)  # 不改原对象
    task_results = dict(state.get('task_results') or {})
    sources = dict(state.get('sources') or {})
    is_retry = (
            state.get('reflection') is not None
            and state['reflection'].next_action == NextAction.RETRY
    )

    # 1) 按依赖顺序反复找可执行任务；一次 executor 调用尽量把整条 DAG 跑完
    attempted: set[str] = set()
    while True:
        done_ids = {t.task_id for t in plan.tasks if t.status == TaskStatus.COMPLETED}
        runnable = [
            t for t in plan.tasks
            if t.task_id not in attempted
            and all(d in done_ids for d in t.dependencies)
            and (t.status == TaskStatus.PENDING or (is_retry and t.status == TaskStatus.FAILED))
        ]
        if not runnable:
            break
        for task in runnable:
            attempted.add(task.task_id)
            try:
                task.status = TaskStatus.RUNNING
                results = search_web(task.description, max_results=3)
                urls, summaries = [], []
                for r in results[:3]:
                    url = r.get('url')
                    if not url:
                        continue
                    content = extract_webpage(url)
                    if not content:  # None 或空串
                        continue
                    summary = summarize_document(state['question'], content)
                    urls.append(url)
                    summaries.append(summary)
                    sources[url] = {'title': r.get('title', ''), 'summary': summary}
                if summaries:
                    task.status = TaskStatus.COMPLETED
                    task_results[task.task_id] = {'summary': '\n'.join(summaries), 'sources': urls}
                else:
                    task.status = TaskStatus.FAILED
            except Exception:
                logger.exception('task %s failed', task.task_id)
                task.status = TaskStatus.FAILED

    if not attempted:
        return {'plan': plan, 'task_results': task_results,
                'sources': sources, 'no_progress': True}
    # 2) 返回新对象
    return {'plan': plan, 'task_results': task_results,
            'sources': sources, 'no_progress': False}


def synthesizer_node(state: ResearchState):
    res = synthesize(state['question'], state['task_results'], state['sources'])
    return {
        'draft': res
    }


def reflection_node(state: ResearchState):
    res = evaluate_research(state['question'], state['draft'])
    if res.next_action == NextAction.RETRY:
        return {
            'reflection': res,
            'retry_count': state['retry_count'] + 1
        }
    if res.next_action == NextAction.REPLAN:
        return {
            'reflection': res,
            'replan_count': state['replan_count'] + 1
        }
    return {
        'reflection': res
    }


def replanner_node(state: ResearchState):
    human = (
            f"研究问题：{state['question']}\n\n"+
            f"旧任务：{state['plan'].model_dump_json(indent=2)}\n\n" +
            f"缺失信息：{';'.join(state['reflection'].missing_information)}\n\n" +
            f"存在问题：{';'.join(state['reflection'].issues) }\n\n"+
            f"建议：{';'.join(state['reflection'].suggestions)}\n\n"+
            f"已实现任务{state['task_results']}\n\n"
            "输出修订后的完整 ResearchPlan，新任务status=pending"
    )
    plan = planner_llm.invoke([
        ("system", PLANNER_PROMPT),
        ("human", human),
    ])
    plan = plan.model_copy(deep=True)
    for t in plan.tasks:
        t.status = TaskStatus.PENDING
    return {
        'plan': plan,
        'no_progress': False,
        'task_results': {},
        'sources': {},
    }


def reporter_node(state: ResearchState):
    draft = state.get('draft') or '（无草稿）'
    sources = state.get('sources') or {}
    refl = state.get('reflection')
    score = refl.score if refl else None
    action = refl.next_action.value if refl else 'none'

    if refl is None:
        status, reason = 'blocked', '计划为空或没有经过评估'
    elif refl.next_action == NextAction.FINISH:
        status, reason = 'completed', '达到通过标准'
    elif state.get('no_progress'):
        status, reason = 'partial', '没有可执行任务/无进展'
    else:
        status, reason = 'partial', '达到重试/重规划上限，未达标'

    source_text = '\n'.join(f'- {url}' for url in sources)
    report = (
        f'# 研究报告\n\n## 问题\n{state.get("question", "")}\n\n'
        f'## 总结\n{draft}\n\n## 来源\n{source_text or "（无来源）"}\n\n'
        f'## 评估\nscore={score}, action={action}, status={status}, '
        f'reason={reason}, retry={state.get("retry_count", 0)}, '
        f'replan={state.get("replan_count", 0)}\n'
    )
    return {'report': report, 'status': status}


def route_after_planner(state: ResearchState):
    plan = state.get('plan')
    if not plan or not plan.tasks:
        return 'reporter'
    return 'executor'


def route_after_reflection(state: ResearchState):
    if state['no_progress']:
        return 'reporter'
    if state['reflection'].next_action == NextAction.FINISH:
        return 'reporter'
    if state['reflection'].next_action == NextAction.CONTINUE:
        if not any(t.status == TaskStatus.PENDING for t in state['plan'].tasks):
            return 'reporter'
        return 'executor'
    if state['reflection'].next_action == NextAction.RETRY:
        if can_retry(state['retry_count']):
            return 'executor'
        return 'reporter'

    if state['reflection'].next_action == NextAction.REPLAN:
        if can_replan(state['replan_count']):
            return 'replanner'
        return 'reporter'
    return 'reporter'


def build_graph():
    graph = (
        StateGraph(ResearchState)
        .add_node('planner', planner_node)
        .add_node('executor', executor_node)
        .add_node('synthesizer', synthesizer_node)
        .add_node('reflection', reflection_node)
        .add_node('replanner', replanner_node)
        .add_node('reporter', reporter_node)
        .add_edge(START, 'planner')
        .add_conditional_edges('planner', route_after_planner)
        .add_edge('executor', 'synthesizer')
        .add_edge('synthesizer', 'reflection')
        .add_conditional_edges('reflection', route_after_reflection)
        .add_edge('replanner', 'executor')
        .add_edge('reporter', END)
        .compile()
    )
    return graph
