from app.config.llm import llm
from app.config.prompts import Synthesize_System


def synthesize(question: str, task_results: dict, sources: dict) -> str:
    human = f"""
    研究问题:{question}
    
    <task_result>
    {task_results}
    </task_result>
    
    <sources>
    {sources}
    </sources>
    """
    return llm.invoke([("system", Synthesize_System), ("human", human)]).content
