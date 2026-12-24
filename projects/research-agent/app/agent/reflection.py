from app.config.llm import llm
from app.schemas.reflection import ReflectionResult
from app.config.prompts import Reflection_System

reflection_llm = llm.with_structured_output(ReflectionResult)


def evaluate_research(question: str, answer: str) -> ReflectionResult:
    if not (question.strip() and answer.strip()):
        raise ValueError('缺少问题/答案')
    human = f"""
        研究问题：{question}
        
        <answer_to_evaluate>
        {answer}
        </answer_to_evaluate>
    """
    return reflection_llm.invoke([("system", Reflection_System), ("human", human)])
