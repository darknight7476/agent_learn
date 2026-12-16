from app.tools.calculator import add, div
from app.agent.agent import Agent


agent = Agent()
agent.register_tool('add', add, '加法计算器',
                  {
                      "type": "object",
                      "properties":
                          {
                              "a": {"type": "number"},
                              "b": {"type": "number"}
                          },
                      "required": ["a", "b"]
                  }
                )
agent.register_tool(
            'div', div, '除法计算器',
                  {
                      "type": "object",
                      "properties":
                          {
                              "a": {"type": "number"},
                              "b": {"type": "number"}
                          },
                      "required": ["a", "b"]
                  }
)
# print(agent.llm_with_tool({'role': 'user', 'content':'计算 100 + 200'}))
# print(agent.llm_with_tool({'role': 'user', 'content':'介绍一下你自己'}))
# print(agent.llm_with_tool({'role': 'user', 'content':'计算 100 / 0'}))
print(agent.run({'role': 'user', 'content':'先计算 100 + 200,然后将结果乘以 3,告诉我结果'}))