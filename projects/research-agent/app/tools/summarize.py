from app.config.llm import llm
from app.config.prompts import Summarize_System


def summarize_document(question: str, content: str) -> str:
    Summarize_Human = f"""
        研究问题：{question}

        <source_document>
        {content}
        </source_document>
    """
    response = llm.invoke([("system", Summarize_System), ("human", Summarize_Human)])
    return response.content
