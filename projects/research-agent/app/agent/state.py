from typing import TypedDict
from app.schemas.plan import ResearchPlan
from app.schemas.reflection import ReflectionResult


class ResearchState(TypedDict, total=False):
    question: str
    plan: ResearchPlan | None
    task_results: dict[str, dict]      # task_id -> {"summary": str, "sources": list[str]} 
    sources: dict[str, dict]           # 规范化 URL -> {"title": ..., "summary": ...}
    draft: str                         # synthesizer 产出的草稿
    reflection: ReflectionResult | None
    report: str                        # reporter 产出
    status: str                        # completed / partial / blocked 之类
    retry_count: int                   # 已请求的重试次数，初始 0（首次执行不计）；reflection_node 输出 RETRY 时 +1
    replan_count: int                  # 已请求的重规划次数，初始 0（初始计划不计）；reflection_node 输出 REPLAN 时 +1
    no_progress: bool                  # executor 找不到可执行任务时置 True