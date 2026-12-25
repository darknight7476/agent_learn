from langchain_openai import ChatOpenAI

from app.config.settings import setting

llm = ChatOpenAI(
    model=setting.DEEPSEEK_MODEL,
    api_key=setting.DEEPSEEK_API_KEY,
    base_url=setting.DEEPSEEK_URL,
    temperature=0,
)

