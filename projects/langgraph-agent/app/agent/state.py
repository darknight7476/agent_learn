from langgraph.graph import MessagesState


class State(MessagesState):
    user_id: str
    task: str
    plan: str
    approved: bool | None
    task_status: str
    task_result: str
