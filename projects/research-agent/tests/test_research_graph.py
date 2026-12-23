from operator import add
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class ResearchState(TypedDict):
    question: str
    plan: list[str]
    result: Annotated[list[str], add]
    plan_id: int


def planner(state: ResearchState):
    return {
        'plan': ['搜索', '总结', '比较'],
        'plan_id': 0
    }


def executor(state: ResearchState):
    return {
        'result': [f"任务{state['plan'][state['plan_id']]}已完成"],
        'plan_id': state['plan_id'] + 1
    }


def route(state: ResearchState) -> str:
    if state['plan_id'] >= len(state['plan']):
        return 'done'
    return 'more'


def route_ex(state: ResearchState) -> str:
    if state['plan']:
        return 'executor'
    return END


def build_test_graph():
    builder = StateGraph(ResearchState)
    builder.add_node("planner", planner)
    builder.add_node("executor", executor)
    builder.add_edge(START, "planner")
    builder.add_conditional_edges('planner', route_ex)
    builder.add_conditional_edges('executor', route, {'more': 'executor', 'done': END})
    return builder.compile()


def test_minimal_graph():
    graph = build_test_graph()
    out = graph.invoke({"question": "hi", "plan": [], "result": []})
    assert len(out['result']) == 3
    assert out['plan'] == ['搜索', '总结', '比较']


def test_no_plan():
    assert route_ex({"question": "hi", "plan": [], "result": [], 'plan_id': 0}) == END
