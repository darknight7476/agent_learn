from app.agent.agent import Agent
from app.core.logging import setup_logging

setup_logging()

agent = Agent()

# print(agent.llm_with_tool({'role': 'user', 'content':'计算 100 + 200'}))
# print(agent.llm_with_tool({'role': 'user', 'content':'介绍一下你自己'}))
# print(agent.llm_with_tool({'role': 'user', 'content':'计算 100 / 0'}))
# print(agent.run('计算 123 × 456'))
# print(agent.run('查询北京天气'))
# print(agent.run('搜索项目中包含 FastAPI 的文件'))
# print(agent.run('你好，介绍自己'))
# print(agent.run('计算 100+200 再乘 3'))
print(agent.run('查询广州天气'))

