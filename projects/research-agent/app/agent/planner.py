from pathlib import Path

from app.config.llm import llm
from app.config.prompts import PLANNER_PROMPT
from app.schemas.plan import ResearchPlan

planner_llm = llm.with_structured_output(ResearchPlan)


def create_plan(question: str) -> ResearchPlan:
    if not question.strip():
        raise ValueError("用户未输入问题")
    result = planner_llm.invoke([
        ("system", PLANNER_PROMPT),
        ("human", question),
    ]
    )
    return result


if __name__ == '__main__':
    out = Path(r"D:\note\agent_project\projects\research-agent\outputs")
    out.parent.mkdir(parents=True, exist_ok=True)
    results = {
        "result_1": create_plan("LangGraph 和 LangChain 的区别是什么"),
        "result_2": create_plan("当前主流 Agent Memory 技术有哪些"),
        "result_3": create_plan("RAG 与 Agent Memory 如何结合"),
    }

    for name, r in results.items():
        (out / f"{name}.json").write_text(
            r.model_dump_json(indent=2),
            encoding="utf-8"
        )
