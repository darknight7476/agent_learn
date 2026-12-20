from langgraph.types import Command


class TaskService:
    def __init__(self, graph):
        self.graph = graph
        self._owners: dict[str, str] = {}

    def create_task(self, user_id: str, task: str, thread_id: str):
        # 如果 thread 已被别人占用 → 拒绝；登记 owner；invoke 初始状态
        if self._owners.get(thread_id, None):
            raise ValueError(f'{thread_id}已被占用')
        self._owners[thread_id] = user_id
        self.graph.invoke({"task": task, 'user_id': user_id,'approved': None}, {"configurable": {"thread_id": thread_id}})

    def get_task(self, user_id: str, thread_id: str):
        # 校验 owner == user_id，否则 raise PermissionError
        # 返回 graph.get_state(...)
        if self._owners[thread_id] == user_id:
            return self.graph.get_state({"configurable": {"thread_id": thread_id}})
        raise PermissionError("非对应用户")

    def decide(self, user_id: str, thread_id: str, approved: bool):
        # 校验 owner；再 invoke(Command(resume={'approved': approved}))
        if self._owners[thread_id] == user_id:
            return self.graph.invoke(
                Command(
                    resume={
                        'approved': approved
                    },
                ),
                {"configurable": {"thread_id": thread_id}}
            )
        else:
            raise PermissionError
