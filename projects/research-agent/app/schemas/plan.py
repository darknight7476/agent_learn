from collections import defaultdict, deque
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ResearchTask(BaseModel):
    task_id: str
    description: str
    expected_output: str
    dependencies: list[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING


class ResearchPlan(BaseModel):
    goal: str
    # 空计划是合法但会被路由到 END
    tasks: list[ResearchTask]

    @model_validator(mode="after")
    def validate_plan(self):
        ids = [t.task_id for t in self.tasks]
        if len(ids) != len(set(ids)):
            dup = sorted({i for i in ids if ids.count(i) > 1})
            raise ValueError(f'task_id 重复：{dup}')
        for t in self.tasks:
            for d in t.dependencies:
                if d == t.task_id or d not in ids:
                    raise ValueError(f'任务{t.task_id}依赖非法：{d}')
        return self

    @model_validator(mode="after")
    def validate_acyclic(self):
        task_dependency_num = defaultdict(int)
        for t in self.tasks:
            task_dependency_num[t.task_id] = len(t.dependencies)
        dependency = defaultdict(list)
        for t in self.tasks:
            for dep_id in t.dependencies:
                dependency[dep_id].append(t.task_id)
        queue = deque(
            tid for tid, count in task_dependency_num.items() if count == 0
        )
        removed = 0
        while queue:
            tid = queue.popleft()
            removed += 1
            for next_id in dependency[tid]:
                task_dependency_num[next_id] -= 1
                if task_dependency_num[next_id] == 0:
                    queue.append(next_id)
        if removed < len(self.tasks):
            raise ValueError("该任务计划存在环路")
        return self
