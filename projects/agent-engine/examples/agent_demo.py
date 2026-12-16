from app.tools.registry import ToolRegistry
from app.tools.executor import ToolExecutor
from app.tools.calculator import add, div
from app.core.llm import LLMClient
from app.agent.agent import Agent

registry = ToolRegistry()
registry.register('add', add, '加法计算器',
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
registry.register(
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
executor = ToolExecutor(registry)
client = LLMClient()
agent = Agent(registry, executor, client)
# print(agent.llm_with_tool({'role': 'user', 'content':'计算 100 + 200'}))
# print(agent.llm_with_tool({'role': 'user', 'content':'介绍一下你自己'}))
print(agent.llm_with_tool({'role': 'user', 'content':'计算 100 / 0'}))