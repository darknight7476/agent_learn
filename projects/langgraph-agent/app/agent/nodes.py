from langgraph.types import interrupt

from app.core.config import llm
from app.agent.state import State
from app.agent.tools import tools
from pydantic import BaseModel, StrictBool


class ApprovalDecision(BaseModel):
    approved: StrictBool


def chatbot(state: State):
    llm_with_tools = llm.bind_tools(tools)
    response = llm_with_tools.invoke(state["messages"])

    return {"messages": [response]}


def plan_node(state):
    # 生成 plan + task_status="waiting_approval"
    return {
        'plan': f"准备执行任务：{state['task']}",
        'task_status': 'waiting_approval',
    }


def approval_node(state):
    decision = interrupt(
        {
            "type": "approval",
            "task": state['task'],
            'plan': state['plan'],
            'message': '是否批准执行该任务',
        },
        response_schema=ApprovalDecision,
    )
    return {
        "approved": decision.approved
    }


def execute_node(state):
    # 模拟执行（打印代替真实副作用）
    print('执行任务')
    return {
        'task_status': 'completed',
        'task_result': f"成功执行{state['task']}"
    }


def rejected_node(state):
    return {
        "task_status": "rejected",
        "task_result": "人工拒绝了本次任务",
    }
