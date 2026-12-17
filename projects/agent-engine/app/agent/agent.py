from app.core.llm import LLMClient
from app.tools.registry import ToolRegistry
from app.tools.executor import ToolExecutor
from app.agent.loop import AgentLoop
from app.tools.calculator import calculator
from app.tools.weather import get_weather
from app.tools.file_search import search_files


class Agent:
    def __init__(self, registry: ToolRegistry = ToolRegistry(),llm: LLMClient = LLMClient()):
        self.registry = registry
        self.register_tool('calculator', calculator, '四则计算器',
                            {
                                "type": "object",
                                "properties":
                                    {"operation": {"type": "string", "enum": ['add', 'sub', 'mul', 'div']},
                                     "a": {"type": "number"},
                                     "b": {"type": "number"}
                                     },
                                "required": ["operation", "a", "b"]
                            }
                            )
        self.register_tool('search_files', search_files, '查询包含关键字的文件路径',
                            {
                                "type": "object",
                                "properties":
                                    {
                                        "keyword": {
                                            'type': 'string'
                                        }
                                    },
                                "required": ["keyword"]
                            }
                            )
        self.register_tool('get_weather', get_weather, '天气查询工具',
                            {
                                "type": "object",
                                "properties":
                                    {
                                        "city": {
                                            'type': 'string'
                                        }
                                    },
                                "required": ["city"]
                            }
                            )
        self.loop = AgentLoop(
            llm=llm,
            executor=ToolExecutor(self.registry),
            max_steps=5,
        )

    def run(self, message):
        return self.loop.run(user_input=message, tool_schema=self.registry.get_tool_schemas())

    def register_tool(self, name, func, description, parameters):
        self.registry.register(
            name=name,
            func=func,
            description=description,
            parameters=parameters,
        )


